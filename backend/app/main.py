from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.admin import router as admin_router
from app.api.auth import router as auth_router
from app.api.public import router as public_router
from app.api.webapp import router as webapp_router
from app.config import settings

app = FastAPI(
    title="TICKET HUNTER API",
    version="0.1.0",
    description="Backend API для Telegram-бота мониторинга билетов TICKET HUNTER",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(public_router)
app.include_router(auth_router)
app.include_router(admin_router)
app.include_router(webapp_router)
