"""
Dashboard Authentication & Admin Models
Extends the existing models.py with admin and user authentication
"""

from pydantic import BaseModel, Field, field_validator, validator
from typing import List, Literal, Optional
from datetime import datetime


# ========================= ADMIN AUTHENTICATION =========================

class AdminCodeVerifyRequest(BaseModel):
    """Request to verify admin access code and get credentials"""
    access_code: str = Field(..., description="Alphanumeric access code for admin authentication")


class AdminCredentialsResponse(BaseModel):
    """Response with generated admin credentials"""
    username: str
    password: str
    message: str
    expires_at: Optional[str] = None


class AdminLoginRequest(BaseModel):
    """Admin login with username and password"""
    username: str
    password: str


class AdminLoginResponse(BaseModel):
    """Admin login response with token"""
    access_token: str
    token_type: str = "bearer"
    admin_id: str
    username: str
    role: str = "admin"
    message: str


# ========================= USER MANAGEMENT (BY ADMIN) =========================

class CreateUserRequest(BaseModel):
    """Admin creates a new user account"""
    name: str = Field(..., min_length=2, max_length=100)
    email: Optional[str] = None
    phone: Optional[str] = None
    notes: Optional[str] = None
    
    @validator('name')
    def validate_name(cls, v):
        if not v.strip():
            raise ValueError('Name cannot be empty')
        return v.strip()


class CreateUserResponse(BaseModel):
    """Response after creating user with generated credentials"""
    user_id: str
    name: str
    username: str
    password: str
    email: Optional[str]
    created_at: str
    message: str


class UserLoginRequest(BaseModel):
    """User login with credentials provided by admin"""
    username: str
    password: str


class VisitorEnterRequest(BaseModel):
    """A new visitor, who gives only a name"""
    name: str = Field(..., max_length=60)

    @field_validator("name")
    @classmethod
    def has_letters(cls, value: str) -> str:
        value = " ".join(value.split())
        if not any(c.isalpha() for c in value):
            raise ValueError("Please enter a name")
        return value


class UserLoginResponse(BaseModel):
    """User login response with token"""
    access_token: str
    token_type: str = "bearer"
    user_id: str
    name: str
    username: str
    role: str = "user"
    message: str


class UpdateUserRequest(BaseModel):
    """
    Request model for updating user information
    All fields are optional - only provided fields will be updated
    
    Note: phone and notes are ignored for VR users
    """
    name: Optional[str] = Field(None, description="User's full name (VR + Dashboard)")
    email: Optional[str] = Field(None, description="Email address (VR + Dashboard)")
    phone: Optional[str] = Field(None, description="Phone number (Dashboard only)")
    notes: Optional[str] = Field(None, description="Admin notes (Dashboard only)")
    is_active: Optional[bool] = Field(None, description="Active status (VR + Dashboard)")
    
    class Config:
        json_schema_extra = {
            "example": {
                "name": "John Smith",
                "email": "john.smith@example.com",
                "phone": "+1987654321",
                "notes": "Updated user information",
                "is_active": True
            }
        }


class UserDetailsResponse(BaseModel):
    """
    Complete user details response
    Works for both VR and Dashboard users
    """
    user_id: str = Field(..., description="Unique user identifier")
    name: str = Field(..., description="User's full name")
    username: Optional[str] = Field(None, description="Username (Dashboard users only)")
    email: Optional[str] = Field(None, description="User's email address")
    phone: Optional[str] = Field(None, description="Phone number (Dashboard users only)")
    notes: Optional[str] = Field(None, description="Admin notes (Dashboard users only)")
    is_active: bool = Field(True, description="Whether user account is active")
    created_at: str = Field(..., description="Account creation timestamp (ISO format)")
    last_login: Optional[str] = Field(None, description="Last login timestamp (ISO format)")
    total_sessions: int = Field(0, description="Total number of sessions")
    total_downloads: int = Field(0, description="Total number of report downloads")
    user_type: Optional[str] = Field(None, description="User type: 'vr' or 'dashboard'")
    
    class Config:
        json_schema_extra = {
            "examples": [
                {
                    "user_id": "VR_USER_123",
                    "name": "John VR User",
                    "username": None,
                    "email": "john@vr.com",
                    "phone": None,
                    "notes": None,
                    "is_active": True,
                    "created_at": "2024-01-15T10:30:00",
                    "last_login": "2024-01-16T09:15:00",
                    "total_sessions": 5,
                    "total_downloads": 3,
                    "user_type": "vr"
                },
                {
                    "user_id": "USER_A3F9C2B1",
                    "name": "Jane Dashboard User",
                    "username": "jane_doe_a3f9",
                    "email": "jane@dashboard.com",
                    "phone": "+1234567890",
                    "notes": "Regular user",
                    "is_active": True,
                    "created_at": "2024-01-15T10:30:00",
                    "last_login": "2024-01-16T09:15:00",
                    "total_sessions": 8,
                    "total_downloads": 5,
                    "user_type": "dashboard"
                }
            ]
        }
        

class UserUpdateResponse(BaseModel):
    """Response for user update operations"""
    message: str
    user_id: str
    updated_fields: List[str]
    user_type: str
    
    class Config:
        json_schema_extra = {
            "example": {
                "message": "User updated successfully",
                "user_id": "USER_A3F9C2B1",
                "updated_fields": ["name", "email"],
                "user_type": "dashboard"
            }
        }


class UserDeactivateResponse(BaseModel):
    """Response for user deactivation"""
    message: str
    user_id: str
    user_name: str
    user_type: str
    deactivated_at: str
    note: str
    
    class Config:
        json_schema_extra = {
            "example": {
                "message": "User deactivated successfully",
                "user_id": "USER_A3F9C2B1",
                "user_name": "John Doe",
                "user_type": "dashboard",
                "deactivated_at": "2024-01-15T10:30:00",
                "note": "User cannot login but data is preserved. To reactivate, update is_active to True."
            }
        }


class UserReactivateResponse(BaseModel):
    """Response for user reactivation"""
    message: str
    user_id: str
    user_name: str
    user_type: str
    reactivated_at: str
    note: str
    
    class Config:
        json_schema_extra = {
            "example": {
                "message": "User reactivated successfully",
                "user_id": "USER_A3F9C2B1",
                "user_name": "John Doe",
                "user_type": "dashboard",
                "reactivated_at": "2024-01-15T10:30:00",
                "note": "User can now login again."
            }
        }

# ========================= WEB SESSION MANAGEMENT =========================

class WebSessionCreateRequest(BaseModel):
    """User creates a new web-based therapy session"""
    session_type: Literal["web", "vr"] = Field("web", description="'vr' for the immersive shore")


class WebSessionCreateResponse(BaseModel):
    """Response with new web session details"""
    session_id: str
    user_id: str
    user_name: str
    session_type: str
    start_time: str
    message: str


class WebMessageRequest(BaseModel):
    """Send a text message in web session"""
    session_id: str
    message: str = Field(..., min_length=1, max_length=5000)
    input_type: str = Field("text", description="'text' or 'audio'")


class WebMessageResponse(BaseModel):
    """Response from therapy bot"""
    session_id: str
    user_message: str
    bot_response: str
    timestamp: str
    conversation_count: int
    crisis: bool = False
    safe_mode: bool = False


class WebAudioRequest(BaseModel):
    """Metadata for audio message (file uploaded separately)"""
    session_id: str


class WebAudioResponse(BaseModel):
    """Response after processing audio"""
    session_id: str
    transcription: str
    bot_response: str
    timestamp: str
    conversation_count: int
    crisis: bool = False
    safe_mode: bool = False


class WebSessionAnalysisResponse(BaseModel):
    """Analysis results for web session"""
    session_id: str
    underlying_cause: str
    conversation_summary: str
    aggregated_therapy_tags: List[str]
    analysis_timestamp: str
    ready_for_download: bool
    message: str


class WebReportGenerateRequest(BaseModel):
    """Request to generate report for web session"""
    include_conversation: bool = True  # Remove session_id from here
    
    class Config:
        extra = "ignore"  # Add this line


class WebReportResponse(BaseModel):
    """Web session report (simplified - no VR simulation)"""
    report_id: str
    session_id: str
    user_id: str
    user_name: str
    generated_at: str
    conversation_summary: str
    underlying_cause: str
    therapy_tags: List[str]
    message_count: int
    session_duration_minutes: float
    report_url: str


# ========================= ADMIN DASHBOARD ANALYTICS =========================

class AdminDashboardStats(BaseModel):
    """Overall system statistics for admin dashboard"""
    total_users: int
    active_users: int
    inactive_users: int
    total_sessions: int
    active_sessions: int
    completed_sessions: int
    total_reports_generated: int
    total_downloads: int
    sessions_today: int
    sessions_this_week: int
    sessions_this_month: int
    average_session_duration: float
    new_users_this_week: int = 0
    most_active_users: List[dict] = []


class UserActivityLog(BaseModel):
    """Individual user activity entry"""
    activity_id: str
    activity_type: str
    description: str
    user_id: str
    user_name: str
    action: str
    timestamp: str
    details: Optional[dict] = None


class SessionListItem(BaseModel):
    """Session item for list view"""
    session_id: str
    user_id: str
    user_name: str
    session_type: str
    start_time: str
    end_time: Optional[str]
    status: str
    message_count: int
    has_report: bool


# ========================= TRACKING & MONITORING =========================

class DownloadTrackingRequest(BaseModel):
    """Track when user downloads a report"""
    session_id: str
    report_id: str
    download_type: str = "pdf"


class DownloadTrackingResponse(BaseModel):
    """Confirmation of download tracking"""
    download_id: str
    user_id: str
    session_id: str
    report_id: str
    timestamp: str
    message: str


class UserSessionHistory(BaseModel):
    """User's session history"""
    user_id: str
    user_name: str
    sessions: List[SessionListItem]
    total_sessions: int
    total_downloads: int
    last_activity: Optional[str]
