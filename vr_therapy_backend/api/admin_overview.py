"""What an admin sees: totals, activity, sessions and safety alerts."""

import logging
from typing import Optional, List

from fastapi import HTTPException, Query, Depends, status

from api.dashboard_schemas import (
    AdminDashboardStats, UserActivityLog, SessionListItem, UserSessionHistory
)
from api.router import dashboard_router
from common.auth import get_current_admin, get_current_admin_or_user, ensure_can_access_user
from session import pipeline
from storage.database import db_manager

logger = logging.getLogger(__name__)


@dashboard_router.get(
    "/admin/stats",
    response_model=AdminDashboardStats,
    summary="Get Dashboard Statistics",
    description="""
    **Get comprehensive statistics for admin dashboard**
    
    Returns unified statistics for ALL sessions (VR + Web combined).
    
    **Statistics Include:**
    - Total users (dashboard users only)
    - Active/Inactive user counts
    - Total sessions (all types)
    - Active/Completed session counts
    - Reports generated
    - Downloads tracked
    - Time-based metrics (today, week, month)
    - Average session duration
    """,
    dependencies=[Depends(get_current_admin)],
    responses={
        200: {
            "description": "Dashboard statistics",
            "content": {
                "application/json": {
                    "example": {
                        "total_users": 50,
                        "active_users": 45,
                        "inactive_users": 5,
                        "total_sessions": 200,
                        "active_sessions": 10,
                        "completed_sessions": 190,
                        "total_reports_generated": 180,
                        "total_downloads": 150,
                        "sessions_today": 5,
                        "sessions_this_week": 25,
                        "sessions_this_month": 85,
                        "average_session_duration": 22.5
                    }
                }
            }
        },
        401: {"description": "Admin authentication required"}
    }
)
async def get_admin_statistics(admin: dict = Depends(get_current_admin)):
    """
    Get comprehensive statistics for admin dashboard.
    Already fetches unified data (VR + Web combined).
    """
    try:
        logger.info(" Fetching admin dashboard statistics")
        
        # This method already returns unified stats (VR + Web combined)
        stats = await db_manager.get_dashboard_statistics()
        
        return AdminDashboardStats(**stats)
        
    except Exception as e:
        logger.error(f" Failed to get statistics: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


@dashboard_router.get(
    "/admin/activity",
    response_model=List[UserActivityLog],
    summary="Get Recent Activity",
    description="""
    **Get recent user activity for monitoring**
    
    Returns list of recent user activities (session creations).
    Shows BOTH VR and Web sessions.
    """,
    dependencies=[Depends(get_current_admin)],
    responses={
        200: {
            "description": "List of recent activities",
            "content": {
                "application/json": {
                    "example": [
                        {
                            "user_id": "USER_A3F9C2B1",
                            "user_name": "John Doe",
                            "action": "session_created",
                            "timestamp": "2024-01-15T10:30:00",
                            "details": {
                                "session_id": "SESSION_A3F9C2B1D5E6",
                                "session_type": "web"
                            }
                        }
                    ]
                }
            }
        },
        401: {"description": "Admin authentication required"}
    }
)
async def get_recent_activity(
    limit: int = 50,
    admin: dict = Depends(get_current_admin)
):
    """
    Get recent user activity for monitoring.
    Shows both VR and Web sessions.
    """
    try:
        logger.info(" Fetching recent activity")
        
        # Gets all sessions (VR + Web)
        activities = await db_manager.get_recent_activity(limit=limit)
        
        return [UserActivityLog(**activity) for activity in activities]
        
    except Exception as e:
        logger.error(f" Failed to get activity: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


@dashboard_router.get(
    "/admin/sessions",
    response_model=List[SessionListItem],
    summary="Get All Sessions",
    description="""
    **Admin views all sessions across all users**
    
    Returns ALL sessions (BOTH VR and Web).
    Frontend can differentiate by checking session_type field.
    
    **No session_type filter** - fetches everything.
    Admin sees complete picture of system usage.
    """,
    dependencies=[Depends(get_current_admin)],
    responses={
        200: {
            "description": "List of all sessions",
            "content": {
                "application/json": {
                    "example": [
                        {
                            "session_id": "SESSION_A3F9C2B1D5E6",
                            "user_id": "USER_A3F9C2B1",
                            "user_name": "John Doe",
                            "session_type": "web",
                            "start_time": "2024-01-15T10:30:00",
                            "end_time": "2024-01-15T11:00:00",
                            "status": "completed",
                            "message_count": 12,
                            "has_report": True
                        }
                    ]
                }
            }
        },
        401: {"description": "Admin authentication required"}
    }
)
async def get_all_sessions_admin(
    skip: int = 0,
    limit: int = 100,
    session_status: Optional[str] = Query(None, alias="status"),
    admin: dict = Depends(get_current_admin)
):
    """
    Admin views all sessions across all users (BOTH VR and Web).
    No session_type filter - frontend differentiates by session_type field.
    """
    try:
        logger.info(f" Admin fetching all sessions (skip={skip}, limit={limit})")
        
        # NO session_type filter - gets both VR and Web sessions
        sessions = await db_manager.get_all_sessions(
            skip=skip,
            limit=limit,
            status=session_status
            # NO session_type filter - gets ALL sessions
        )
        
        session_list = []
        for session in sessions:
            session_list.append(SessionListItem(
                session_id=session["session_id"],
                user_id=session["user_id"],
                user_name=session["user_name"],
                session_type=session.get("session_type", "unknown"),  # VR or Web
                start_time=session["start_time"],
                end_time=session.get("end_time"),
                status=session.get("status", "active"),
                message_count=len(session.get("conversation", [])),
                has_report=session.get("has_report", False)
            ))
        
        logger.info(f"Fetched {len(session_list)} sessions")
        return session_list
        
    except Exception as e:
        logger.error(f" Failed to fetch sessions: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


@dashboard_router.get(
    "/admin/users/{user_id}/history",
    response_model=UserSessionHistory,
    summary="Get User History",
    description="""
    **Admin views specific user's complete history**
    
    Returns user's ALL sessions (BOTH VR and Web) and downloads.
    Frontend can differentiate by checking session_type field.
    """,
    dependencies=[Depends(get_current_admin)],
    responses={
        200: {
            "description": "User's complete history",
            "content": {
                "application/json": {
                    "example": {
                        "user_id": "USER_A3F9C2B1",
                        "user_name": "John Doe",
                        "sessions": [],
                        "total_sessions": 5,
                        "total_downloads": 3,
                        "last_activity": "2024-01-15T10:30:00"
                    }
                }
            }
        },
        401: {"description": "Admin authentication required"},
        404: {"description": "User not found"}
    }
)
async def get_user_history(
    user_id: str,
    admin: dict = Depends(get_current_admin)
):
    """
    Admin views specific user's complete history (BOTH VR and Web sessions).
    No session_type filter - frontend can differentiate by session_type field.
    """
    try:
        logger.info(f" Admin fetching history for user: {user_id}")
        
        # ✅ STEP 1: Get user details
        user = await db_manager.get_user(user_id)
        
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        
        # ✅ STEP 2: Get ALL user sessions (VR + Web)
        # NO session_type filter - gets both VR and Web
        sessions = await db_manager.get_user_sessions(
            user_id=user_id,
            limit=1000
            # NO session_type filter - gets ALL sessions
        )
        
        # ✅ STEP 3: Get user downloads
        downloads = await db_manager.get_user_downloads(user_id, limit=1000)
        
        # Convert to response model
        session_list = []
        for session in sessions:
            session_list.append(SessionListItem(
                session_id=session["session_id"],
                user_id=session["user_id"],
                user_name=session["user_name"],
                session_type=session.get("session_type", "unknown"),  # VR or Web
                start_time=session["start_time"],
                end_time=session.get("end_time"),
                status=session.get("status", "active"),
                message_count=len(session.get("conversation", [])),
                has_report=session.get("has_report", False)
            ))
        
        last_activity = sessions[0]["start_time"] if sessions else None
        
        return UserSessionHistory(
            user_id=user_id,
            user_name=user["name"],
            sessions=session_list,
            total_sessions=len(sessions),
            total_downloads=len(downloads),
            last_activity=last_activity
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f" Failed to fetch user history: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


@dashboard_router.get("/sessions/{session_id}", summary="Get One Session With Its Messages")
async def get_session_detail(
    session_id: str,
    current: dict = Depends(get_current_admin_or_user)
):
    """Lets a user reopen a past conversation. Admins can open any session."""
    session = await pipeline.require_session(session_id)
    ensure_can_access_user(current, session["user_id"])
    return {
        "session_id": session_id,
        "session_type": session.get("session_type"),
        "status": session.get("status"),
        "start_time": session["start_time"],
        "end_time": session.get("end_time"),
        "messages": session.get("conversation") or [],
        "analysis": session.get("analysis"),
        "has_report": session.get("has_report", False),
        "safety": session.get("safety")
    }


@dashboard_router.get("/admin/alerts", summary="Sessions With Safety Concerns")
async def get_safety_alerts(limit: int = 50, admin: dict = Depends(get_current_admin)):
    """Sessions where high-risk language was detected, newest first"""
    return await db_manager.get_flagged_sessions(limit)
