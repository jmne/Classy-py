from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.database import engine, Base
from app.routers import images, stats


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    # Shutdown: Dispose engine
    await engine.dispose()


app = FastAPI(
    title="Classy Backend",
    version="0.1.0",
    lifespan=lifespan
)

app.include_router(images.router)
app.include_router(stats.router)


@app.get("/")
def read_root():
    return {"message": "Welcome to Classy Backend API"}
