from datetime import datetime, timezone
import logging

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_current_user
from app.core.database import get_db
from app.models import Conversation, Message, User
from app.schemas.conversations import ConversationCreate, ConversationDetail, ConversationResponse, MessageCreate
from app.services.ai_service import ai_service

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/conversations", tags=["conversations"])


@router.get("", response_model=list[ConversationResponse])
async def list_conversations(user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    result = await db.scalars(select(Conversation).where(Conversation.user_id == user.id).order_by(Conversation.updated_at.desc()))
    return result.all()


@router.post("", response_model=ConversationResponse, status_code=status.HTTP_201_CREATED)
async def create_conversation(payload: ConversationCreate, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    conversation = Conversation(user_id=user.id, title=payload.title.strip() or "New chat")
    db.add(conversation)
    await db.commit()
    await db.refresh(conversation)
    return conversation


@router.get("/{conversation_id}", response_model=ConversationDetail)
async def get_conversation(conversation_id: int, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Conversation).options(selectinload(Conversation.messages)).where(Conversation.id == conversation_id, Conversation.user_id == user.id))
    conversation = result.scalar_one_or_none()
    if conversation is None:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    return conversation


@router.delete("/{conversation_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_conversation(conversation_id: int, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    conversation = await db.scalar(select(Conversation).options(selectinload(Conversation.messages)).where(Conversation.id == conversation_id, Conversation.user_id == user.id))
    if conversation is None:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    await db.delete(conversation)
    await db.commit()


@router.post("/{conversation_id}/messages", response_model=ConversationDetail)
async def send_message(conversation_id: int, payload: MessageCreate, user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    conversation = await db.scalar(select(Conversation).options(selectinload(Conversation.messages)).where(Conversation.id == conversation_id, Conversation.user_id == user.id))
    if conversation is None:
        raise HTTPException(status_code=404, detail="Conversation not found.")
    history_rows = (await db.scalars(select(Message).where(Message.conversation_id == conversation.id).order_by(Message.id))).all()
    history = [(row.role, row.content) for row in history_rows[-40:]]
    try:
        answer = await ai_service.generate(history=history, current=payload.content)
    except Exception:
        logger.exception("Gemini GenerateContent request failed")
        raise HTTPException(status_code=502, detail="The assistant could not reply. Please try again.") from None
    if not history_rows:
        conversation.title = payload.content.strip().splitlines()[0][:120] or "New chat"
    conversation.updated_at = datetime.now(timezone.utc)
    conversation.messages.extend([
        Message(role="user", content=payload.content),
        Message(role="assistant", content=answer),
    ])
    await db.commit()
    result = await db.execute(select(Conversation).options(selectinload(Conversation.messages)).where(Conversation.id == conversation.id))
    return result.scalar_one()




