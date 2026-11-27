from collections.abc import AsyncGenerator
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.config import get_settings

settings = get_settings()


def async_database_url(url: str) -> str:
    """Use asyncpg for PostgreSQL URLs, including Neon/libpq-style URLs."""
    parsed = make_url(url)
    if parsed.drivername in {"postgres", "postgresql", "postgresql+psycopg2"}:
        query = {key: value for key, value in parsed.query.items() if key.lower() not in {"sslmode", "channel_binding"}}
        parsed = parsed.set(drivername="postgresql+asyncpg", query=query)
    return parsed.render_as_string(hide_password=False)


engine = create_async_engine(
    async_database_url(settings.database_url),
    echo=False,
    pool_pre_ping=True,
    connect_args={"ssl": "require"},
)
AsyncSessionLocal = async_sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with AsyncSessionLocal() as session:
        yield session

