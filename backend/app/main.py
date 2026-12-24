from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.api.auth import router as auth_router
from app.api.restaurants import router as restaurant_router
from app.api.cart import router as cart_router
from app.api.orders import router as order_router
from app.api.agent import router as agent_router

from app.models import (
    Restaurant,
    Dish,
    User,
    Cart,
    CartItem,
    Order,
    OrderConfirmation,
)


app = FastAPI(
    title="Twiggy Genie API",
    description=(
        "AI-powered food ordering platform with "
        "personalized recommendations, secure ordering "
        "and Gemini-powered MCP integration."
    ),
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)


allowed_origins = [
    origin.strip()
    for origin in settings.FRONTEND_ORIGINS.split(",")
    if origin.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


app.include_router(auth_router)
app.include_router(restaurant_router)
app.include_router(cart_router)
app.include_router(order_router)
app.include_router(agent_router)


@app.get("/", tags=["System"])
def root():
    return {
        "name": "Twiggy Genie",
        "message": "Your AI food ordering assistant is running!",
        "version": "1.0.0",
        "documentation": "/docs",
    }


@app.get("/health", tags=["System"])
def health_check():
    return {
        "status": "healthy",
        "service": "Twiggy Genie",
    }
