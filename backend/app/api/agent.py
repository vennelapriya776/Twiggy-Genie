import logging

from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from app.api.auth import get_current_user
from app.models import User
from app.schemas.agent import AgentChatRequest, AgentChatResponse
from app.services.agent_service import run_agent_turn


router = APIRouter(
    prefix="/api/agent",
    tags=["AI Agent"],
)

bearer_scheme = HTTPBearer()


@router.post(
    "/chat",
    response_model=AgentChatResponse,
)
async def chat_with_agent(
    request: AgentChatRequest,
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    current_user: User = Depends(get_current_user),
):
    try:
        result = await run_agent_turn(
            message=request.message,
            history=[
                turn.model_dump()
                for turn in request.history
            ],
            access_token=credentials.credentials,
        )

        return result

    except Exception as exc:
        logging.exception("AI agent request failed")
        raise HTTPException(
            status_code=502,
            detail=f"AI agent request failed: {str(exc)}",
        ) from exc
