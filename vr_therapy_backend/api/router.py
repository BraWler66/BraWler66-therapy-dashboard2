"""The website's API. Each file beside this one adds its own part."""

from fastapi import APIRouter

# All paths start with /dashboard/api/v1/dashboard
dashboard_router = APIRouter(
    prefix="/api/v1/dashboard",
    tags=["Dashboard"],
    responses={
        500: {"description": "Internal server error"},
        503: {"description": "Service unavailable"}
    }
)
