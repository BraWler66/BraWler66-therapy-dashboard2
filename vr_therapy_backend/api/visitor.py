"""Signing in as a person, and that person's progress."""

import logging

from fastapi import HTTPException, Depends, status

from api.dashboard_schemas import UserLoginRequest, UserLoginResponse, VisitorEnterRequest
from api.router import dashboard_router
from common.auth import generate_user_credentials, create_user_token, get_current_user
from config import settings
from session import pipeline
from storage.database import db_manager

logger = logging.getLogger(__name__)


@dashboard_router.post(
    "/user/login",
    response_model=UserLoginResponse,
    summary="User Login",
    description="""
    **Dashboard user logs in with credentials**
    
    User enters username and password (provided by admin) to receive JWT token.
    
    **Process:**
    1. User enters username and password
    2. System verifies credentials against database
    3. Checks if user is active
    4. Updates last_login timestamp
    5. Returns JWT token for API access
    
    **Token Usage:**
    - Include in Authorization header: `Bearer <token>`
    - Required for all user endpoints (sessions, chat, reports)
    """,
    responses={
        200: {
            "description": "Login successful, JWT token returned",
            "content": {
                "application/json": {
                    "example": {
                        "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
                        "user_id": "USER_A3F9C2B1",
                        "name": "John Doe",
                        "username": "john_doe_a3f9",
                        "message": "Login successful"
                    }
                }
            }
        },
        401: {"description": "Invalid username or password"}
    }
)
async def user_login(request: UserLoginRequest):
    """
    Dashboard user logs in with credentials to receive JWT token.
    """
    try:
        logger.info(f" User login attempt: {request.username}")
        
        # Verify dashboard user credentials
        user = await db_manager.verify_dashboard_user(request.username, request.password)
        
        if not user:
            logger.warning(f" Invalid user credentials: {request.username}")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid username or password"
            )
        
        # Generate JWT token with user_id and username
        access_token = create_user_token(user["user_id"], user["username"])
        
        logger.info(f" User logged in successfully: {request.username}")
        
        return UserLoginResponse(
            access_token=access_token,
            user_id=user["user_id"],
            name=user["name"],
            username=user["username"],
            message="Login successful"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f" User login failed: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


@dashboard_router.post("/user/enter", response_model=UserLoginResponse, summary="Enter with only a name")
async def enter_with_name(request: VisitorEnterRequest):
    """
    Always makes a new visitor. Names are not unique, so a name must never open
    the conversations of someone who is already here.
    """
    if not settings.WEB_NAME_ENTRY:
        raise HTTPException(status_code=403, detail="Please sign in with your username and password")
    made = generate_user_credentials(request.name)
    user = await db_manager.create_dashboard_user(
        name=request.name, username=made["username"], password=made["password"],
        notes="Entered with a name on the website", visitor=True,
    )
    return UserLoginResponse(
        access_token=create_user_token(user["user_id"], user["username"], settings.VISITOR_DAYS),
        user_id=user["user_id"], name=user["name"], username=user["username"], message="Welcome",
    )


@dashboard_router.get("/my-progress", summary="Improvement History")
async def get_my_progress(current_user: dict = Depends(get_current_user)):
    """Scores across all of the user's sessions, oldest first"""
    sessions = await db_manager.get_user_sessions(current_user["sub"], limit=1000)
    return pipeline.build_progress(current_user["sub"], sessions)
