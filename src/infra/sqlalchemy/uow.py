from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from src.app.uow import UnitOfWork


class NoDBSessionFound(RuntimeError):
    def __init__(self) -> None:
        super().__init__("No database session found")


class SQLAlchemyUOW(UnitOfWork):
    def __init__(
        self,
        session_factory: async_sessionmaker[AsyncSession],
    ) -> None:
        super().__init__()
        self.session_factory = session_factory
        self.session: AsyncSession | None = None

    async def begin(self) -> None:
        self.session = self.session_factory()
        await self.session.begin()

    async def commit(self) -> None:
        if self.session is None:
            raise NoDBSessionFound()
        await self.session.commit()

    async def rollback(self) -> None:
        if self.session is None:
            raise NoDBSessionFound()
        await self.session.rollback()

    async def close(
        self,
    ) -> None:
        if self.session is not None:
            await self.session.close()
            self.session = None
