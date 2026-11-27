# Stringlord AI Chat API

FastAPI backend with Gemini chat, email/password authentication, and account-scoped saved conversations.

## Environment

Copy `.env.example` to `.env`. Set `DATABASE_URL` to the Neon pooled connection URL in asyncpg form (`postgresql+asyncpg://...`); SSL is required by the engine. Set `GEMINI_API_KEY` and a unique random `JWT_SECRET_KEY` (at least 32 random bytes). `ACCESS_TOKEN_EXPIRE_MINUTES` defaults to 30. Set `FRONTEND_ORIGINS` to comma-separated local and deployed frontend origins.

## Run

Install `requirements.txt` in a virtual environment, then run `uvicorn app.main:app --reload`.

The API creates the initial user, conversation, and message tables on startup. Authentication endpoints are under `/api/auth`; saved conversations are under `/api/conversations` and require a Bearer access token. The existing unauthenticated `/api/chat` endpoint remains available for compatibility.
