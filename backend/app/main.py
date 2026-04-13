from dotenv import load_dotenv
load_dotenv()  # populate os.environ from .env before any SDK reads it

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    anthropic_api_key: str = ""
    allowed_origins: str = "http://localhost:5173"

    class Config:
        env_file = ".env"


settings = Settings()

app = FastAPI(
    title="Traveldo API",
    description="AI-powered travel itinerary generator",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins.split(","),
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type", "Accept"],
)

from app.api.routes import router  # noqa: E402

app.include_router(router, prefix="/api")
