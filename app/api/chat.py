from pypdf import PdfReader
from fastapi import APIRouter, UploadFile, File, Query
from app.schemas.chat import ChatRequest, ChatResponse
from app.services.ai_service import ai_service

import io


router = APIRouter(
    prefix="/api/chat",
    tags=["chat"],
)


@router.post("", response_model=ChatResponse)
async def chat(payload: ChatRequest):
    response = await ai_service.generate(
        history=payload.history,
        current=payload.content,
    )

    return ChatResponse(
        content=response,
    )


@router.post("/postpdf")
async def post_pdf(sentFile: UploadFile = File(...)):

    content = await sentFile.read()

    if sentFile.filename.endswith(".txt"):
        text = content.decode("utf-8")

    elif sentFile.filename.endswith(".pdf"):
        reader = PdfReader(io.BytesIO(content))

        text = []

        for page in reader.pages:
            page_text = page.extract_text()

            if page_text:
                text.append(page_text)

        text = "\n".join(text)

    else:
        return {
            "error": "Only PDF and TXT files are supported."
        }

    return {
        "filename": sentFile.filename,
        "content": text
    }

@router.post("/summarize-pdf")
async def summarize_pdf(
    file: UploadFile = File(...),
    max_words: int = 200
):
    content = await file.read()

    if file.filename.endswith(".txt"):
        document_text = content.decode("utf-8")

    elif file.filename.endswith(".pdf"):
        reader = PdfReader(io.BytesIO(content))

        text = []

        for page in reader.pages:
            page_text = page.extract_text()

            if page_text:
                text.append(page_text)

        document_text = "\n".join(text)

    else:
        return {
            "error": "Only PDF and TXT files are supported."
        }

    prompt = f"""
Summarize the following document.

The user wants approximately {max_words} words.

Rules:
- Focus on the most important information.
- Explain the main ideas clearly.
- Do not add information that is not in the document.
- Keep the summary around {max_words} words.

DOCUMENT:

{document_text}
"""

    # SEND THE PROMPT TO YOUR AI SERVICE
    response = await ai_service.generate(
        history=[],
        current=prompt,
    )

    return {
        "filename": file.filename,
        "summary": response
    }
