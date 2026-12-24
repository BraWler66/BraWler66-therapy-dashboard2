"""Admin sign-in, and managing people."""

from datetime import datetime
import logging
from typing import Optional, List

from fastapi import HTTPException, Depends, status

from api.dashboard_schemas import (
    AdminCodeVerifyRequest, AdminCredentialsResponse, AdminLoginRequest, AdminLoginResponse,
    CreateUserRequest, CreateUserResponse, UpdateUserRequest, UserDetailsResponse
)
from api.router import dashboard_router
from common.auth import (
    verify_admin_access_code, generate_admin_credentials, generate_user_credentials,
    create_admin_token, get_current_admin
)
from storage.database import db_manager

logger = logging.getLogger(__name__)


@dashboard_router.post(
    "/admin/verify-code",
    response_model=AdminCredentialsResponse,
    summary="Verify Admin Access Code",
    description="""
    **Step 1 of Admin Authentication**
    
    Verifies the hardcoded admin access code and generates unique admin credentials.
    
    **Process:**
    1. Admin enters the alphanumeric access code
    2. System validates against hardcoded code in auth_utils.py
    3. If valid, generates unique username and password
    4. Stores admin account in database
    5. Returns credentials with 24-hour expiration
    
    **Security:**
    - Access code is hardcoded in auth_utils.py
    - Credentials are randomly generated (secure)
    - Credentials expire after 24 hours
    - Admin must save credentials securely
    """,
    responses={
        200: {
            "description": "Admin credentials generated successfully",
            "content": {
                "application/json": {
                    "example": {
                        "username": "admin_8a3f9c",
                        "password": "secure_random_password_here",
                        "message": "Admin credentials generated successfully. Please save these credentials securely.",
                        "expires_at": "2024-01-15T10:30:00"
                    }
                }
            }
        },
        401: {"description": "Invalid access code"}
    }
)
async def verify_admin_code(request: AdminCodeVerifyRequest):
    """
    Verify admin access code and generate admin credentials.
    This is the first step in admin authentication.
    """
    try:
        logger.info(" Admin code verification attempt")
        
        # Verify access code against hardcoded value
        if not verify_admin_access_code(request.access_code):
            logger.warning(" Invalid admin access code provided")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid access code"
            )
        
        # Generate random admin credentials
        credentials = generate_admin_credentials()
        
        # Store admin account in database
        admin = await db_manager.create_admin(
            username=credentials["username"],
            password=credentials["password"]
        )
        
        logger.info(f" Admin credentials generated: {credentials['username']}")
        
        # Calculate expiration (24 hours from now)
        expires_at = admin["expires_at"]
        
        return AdminCredentialsResponse(
            username=credentials["username"],
            password=credentials["password"],
            message="Admin credentials generated successfully. Please save these credentials securely.",
            expires_at=expires_at
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f" Admin code verification failed: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


@dashboard_router.post(
    "/admin/login",
    response_model=AdminLoginResponse,
    summary="Admin Login",
    description="""
    **Step 2 of Admin Authentication**
    
    Admin logs in using the generated credentials to receive a JWT token.
    
    **Process:**
    1. Admin enters username and password (from step 1)
    2. System verifies credentials against database
    3. If valid, generates JWT access token
    4. Updates last_login timestamp
    5. Returns token for subsequent API calls
    
    **Token Usage:**
    - Include token in Authorization header: `Bearer <token>`
    - Token contains admin_id and username
    - Required for all admin-only endpoints
    """,
    responses={
        200: {
            "description": "Login successful, JWT token returned",
            "content": {
                "application/json": {
                    "example": {
                        "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
                        "admin_id": "ADMIN_8A3F9C",
                        "username": "admin_8a3f9c",
                        "message": "Admin login successful"
                    }
                }
            }
        },
        401: {"description": "Invalid username or password"}
    }
)
async def admin_login(request: AdminLoginRequest):
    """
    Admin login with generated credentials to receive JWT token.
    This is the second step in admin authentication.
    """
    try:
        logger.info(f" Admin login attempt: {request.username}")
        
        # Verify credentials against database
        admin = await db_manager.verify_admin(request.username, request.password)
        
        if not admin:
            logger.warning(f" Invalid admin credentials: {request.username}")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid username or password"
            )
        
        # Generate JWT token with admin_id and username
        access_token = create_admin_token(admin["admin_id"], admin["username"])
        
        logger.info(f"✓ Admin logged in successfully: {request.username}")
        
        return AdminLoginResponse(
            access_token=access_token,
            admin_id=admin["admin_id"],
            username=admin["username"],
            message="Admin login successful"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f" Admin login failed: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


@dashboard_router.post(
    "/admin/users/create",
    response_model=CreateUserResponse,
    summary="Create Dashboard User",
    description="""
    **Admin creates a new dashboard user account**
    
    Only admins can create user accounts. The system automatically generates
    secure username and password credentials.
    
    **Process:**
    1. Admin provides: name, email, phone (optional), notes (optional)
    2. System generates: unique username, secure password, user_id
    3. System creates: dashboard user account in database
    4. Returns: all credentials for admin to share with user
    
    **Credentials:**
    - Username format: firstname_lastname_random (e.g., john_doe_a3f9)
    - Password: Randomly generated secure password
    - User_id: AUTO-generated (e.g., USER_A3F9C2B1)
    """,
    dependencies=[Depends(get_current_admin)],
    responses={
        200: {
            "description": "User created successfully",
            "content": {
                "application/json": {
                    "example": {
                        "user_id": "USER_A3F9C2B1",
                        "name": "John Doe",
                        "username": "john_doe_a3f9",
                        "password": "SecurePass123!",
                        "email": "john@example.com",
                        "created_at": "2024-01-15T10:30:00",
                        "message": "User account created successfully. Please share these credentials with the user securely."
                    }
                }
            }
        },
        401: {"description": "Admin authentication required"},
        500: {"description": "User creation failed"}
    }
)
async def create_user_account(
    request: CreateUserRequest,
    admin: dict = Depends(get_current_admin)
):
    """
    Admin creates a new dashboard user account.
    Automatically generates username and password.
    """
    try:
        logger.info(f"👤 Admin {admin['username']} creating user: {request.name}")
        
        # Generate user credentials (username + password)
        credentials = generate_user_credentials(request.name)
        
        # Create user in database
        user = await db_manager.create_dashboard_user(
            name=request.name,
            username=credentials["username"],
            password=credentials["password"],
            email=request.email,
            phone=request.phone,
            notes=request.notes
        )
        
        logger.info(f" User created: {request.name} (ID: {user['user_id']})")
        
        return CreateUserResponse(
            user_id=user["user_id"],
            name=user["name"],
            username=credentials["username"],
            password=credentials["password"],  # Return plain password for admin
            email=user.get("email"),
            created_at=user["created_at"],
            message="User account created successfully. Please share these credentials with the user securely."
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f" User creation failed: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


@dashboard_router.get(
    "/admin/users",
    response_model=List[UserDetailsResponse],
    summary="Get All Dashboard Users",
    description="""
    **Admin retrieves list of all dashboard users**
    
    Returns paginated list of dashboard users with their details.
    Does NOT return VR users (user_type='vr').
    
    **Filters:**
    - skip: Number of users to skip (for pagination)
    - limit: Maximum users to return (default 100)
    - include_inactive: Include deactivated users (default False)
    """,
    dependencies=[Depends(get_current_admin)],
    responses={
        200: {
            "description": "List of dashboard users",
            "content": {
                "application/json": {
                    "example": [
                        {
                            "user_id": "USER_A3F9C2B1",
                            "name": "John Doe",
                            "username": "john_doe_a3f9",
                            "email": "john@example.com",
                            "phone": "+1234567890",
                            "notes": "Regular user",
                            "is_active": True,
                            "created_at": "2024-01-15T10:30:00",
                            "last_login": "2024-01-16T09:15:00",
                            "total_sessions": 5,
                            "total_downloads": 3
                        }
                    ]
                }
            }
        },
        401: {"description": "Admin authentication required"}
    }
)
async def get_all_users(
    skip: int = 0,
    limit: int = 100,
    include_inactive: bool = False,
    admin: dict = Depends(get_current_admin)
):
    """
    Admin retrieves list of all dashboard users.
    Supports pagination and filtering.
    """
    try:
        logger.info(f" Admin fetching users (skip={skip}, limit={limit})")
        
        # Get dashboard users only (NOT VR users)
        users = await db_manager.get_all_users(
            skip=skip,
            limit=limit,
            include_inactive=include_inactive,
            user_type="dashboard"  # Only dashboard users
        )
        
        # Convert to response model
        user_responses = []
        for user in users:
            user_responses.append(UserDetailsResponse(
                user_id=user["user_id"],
                name=user["name"],
                username=user.get("username"),
                email=user.get("email"),
                phone=user.get("phone"),
                notes=user.get("notes"),
                is_active=user.get("is_active", True),
                created_at=user["created_at"],
                last_login=user.get("last_login"),
                total_sessions=user.get("total_sessions", 0),
                total_downloads=user.get("total_downloads", 0)
            ))
        
        logger.info(f"Fetched {len(user_responses)} users")
        return user_responses
        
    except Exception as e:
        logger.error(f" Failed to fetch users: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


@dashboard_router.get(
    "/admin/users/{user_id}",
    response_model=UserDetailsResponse,
    summary="Get User Details (VR or Dashboard)",
    description="""
    **Admin retrieves detailed information about ANY user (VR or Dashboard)**
    
    Returns complete user profile including statistics.
    Works for both VR users and Dashboard users.
    
    **User Types:**
    - VR users: Have user_id but NO username/password
    - Dashboard users: Have user_id AND username/password
    """,
    dependencies=[Depends(get_current_admin)],
    responses={
        200: {
            "description": "User details retrieved",
            "content": {
                "application/json": {
                    "examples": {
                        "vr_user": {
                            "summary": "VR User Example",
                            "value": {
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
                            }
                        },
                        "dashboard_user": {
                            "summary": "Dashboard User Example",
                            "value": {
                                "user_id": "USER_A3F9C2B1",
                                "name": "Jane Dashboard User",
                                "username": "jane_doe_a3f9",
                                "email": "jane@dashboard.com",
                                "phone": "+1234567890",
                                "notes": "Regular dashboard user",
                                "is_active": True,
                                "created_at": "2024-01-15T10:30:00",
                                "last_login": "2024-01-16T09:15:00",
                                "total_sessions": 8,
                                "total_downloads": 5,
                                "user_type": "dashboard"
                            }
                        }
                    }
                }
            }
        },
        404: {"description": "User not found"},
        401: {"description": "Admin authentication required"}
    }
)
async def get_user_details(
    user_id: str,
    admin: dict = Depends(get_current_admin)
):
    """
    Admin retrieves detailed information about ANY user (VR or Dashboard).
    """
    try:
        logger.info(f" Admin fetching user details: {user_id}")
        
        # Get user from database (works for both VR and Dashboard users)
        user = await db_manager.get_user(user_id)
        
        if not user:
            logger.warning(f" User not found: {user_id}")
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"User not found: {user_id}"
            )
        
        # Identify user type for logging
        user_type = user.get("user_type", "unknown")
        logger.info(f"Found {user_type} user: {user['name']}")
        
        return UserDetailsResponse(
            user_id=user["user_id"],
            name=user["name"],
            username=user.get("username"),  # None for VR users
            email=user.get("email"),
            phone=user.get("phone"),
            notes=user.get("notes"),
            is_active=user.get("is_active", True),
            created_at=user["created_at"],
            last_login=user.get("last_login"),
            total_sessions=user.get("total_sessions", 0),
            total_downloads=user.get("total_downloads", 0),
            user_type=user_type  # Include user type in response
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f" Failed to fetch user details: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


@dashboard_router.put(
    "/admin/users/{user_id}",
    summary="Update User Information (VR or Dashboard)",
    description="""
    **Admin updates user information for ANY user type**
    
    Works for both VR and Dashboard users.
    
    **Updatable Fields:**
    - name (both VR and Dashboard)
    - email (both VR and Dashboard)
    - phone (Dashboard users only)
    - notes (Dashboard users only)
    - is_active (both VR and Dashboard)
    
    **Note:** Cannot update username/password (security reasons)
    
    **User Type Handling:**
    - VR users: Can update name, email, is_active
    - Dashboard users: Can update all fields
    """,
    dependencies=[Depends(get_current_admin)],
    responses={
        200: {
            "description": "User updated successfully",
            "content": {
                "application/json": {
                    "example": {
                        "message": "User updated successfully",
                        "user_id": "USER_A3F9C2B1",
                        "updated_fields": ["name", "email"],
                        "user_type": "dashboard"
                    }
                }
            }
        },
        404: {"description": "User not found"},
        400: {"description": "No update data provided or invalid fields for user type"},
        401: {"description": "Admin authentication required"}
    }
)
async def update_user(
    user_id: str,
    request: UpdateUserRequest,
    admin: dict = Depends(get_current_admin)
):
    """
    Admin updates user information for ANY user (VR or Dashboard).
    Validates fields based on user type.
    """
    try:
        logger.info(f" Admin updating user: {user_id}")
        
        # First, get user to check type
        user = await db_manager.get_user(user_id)
        
        if not user:
            logger.warning(f" User not found for update: {user_id}")
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"User not found: {user_id}"
            )
        
        user_type = user.get("user_type", "unknown")
        logger.info(f" Updating {user_type} user: {user['name']}")
        
        # Build update dictionary from provided fields
        update_data = {}
        updated_fields = []
        
        # Fields allowed for ALL user types
        if request.name is not None:
            update_data["name"] = request.name
            updated_fields.append("name")
        
        if request.email is not None:
            update_data["email"] = request.email
            updated_fields.append("email")
        
        if request.is_active is not None:
            update_data["is_active"] = request.is_active
            updated_fields.append("is_active")
        
        # Fields ONLY for Dashboard users
        if user_type == "dashboard":
            if request.phone is not None:
                update_data["phone"] = request.phone
                updated_fields.append("phone")
            
            if request.notes is not None:
                update_data["notes"] = request.notes
                updated_fields.append("notes")
        else:
            # VR users - warn if trying to update dashboard-only fields
            if request.phone is not None or request.notes is not None:
                logger.warning(f" Ignoring phone/notes update for VR user: {user_id}")
        
        if not update_data:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No valid update data provided"
            )
        
        # Update user in database
        success = await db_manager.update_user(user_id, update_data)
        
        if not success:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found or no changes made"
            )
        
        logger.info(f" User updated successfully: {user_id} | Fields: {', '.join(updated_fields)}")
        
        return {
            "message": "User updated successfully",
            "user_id": user_id,
            "updated_fields": updated_fields,
            "user_type": user_type
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f" User update failed: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


@dashboard_router.delete(
    "/admin/users/{user_id}",
    summary="Deactivate User (VR or Dashboard)",
    description="""
    **Admin deactivates ANY user account (soft delete)**
    
    Works for both VR and Dashboard users.
    
    **What Happens:**
    - Sets user's is_active flag to False
    - User cannot login anymore
    - All data is preserved (soft delete)
    - Sessions and reports remain accessible
    
    **User Type Handling:**
    - VR users: Cannot login via VR anymore
    - Dashboard users: Cannot login via web dashboard
    
    **Note:** This is a soft delete - data remains in database.
    To permanently delete, contact database admin.
    """,
    dependencies=[Depends(get_current_admin)],
    responses={
        200: {
            "description": "User deactivated successfully",
            "content": {
                "application/json": {
                    "example": {
                        "message": "User deactivated successfully",
                        "user_id": "USER_A3F9C2B1",
                        "user_name": "John Doe",
                        "user_type": "dashboard",
                        "deactivated_at": "2024-01-15T10:30:00"
                    }
                }
            }
        },
        404: {"description": "User not found"},
        400: {"description": "User already deactivated"},
        401: {"description": "Admin authentication required"}
    }
)
async def deactivate_user_endpoint(
    user_id: str,
    admin: dict = Depends(get_current_admin)
):
    """
    Admin deactivates ANY user account (soft delete).
    User cannot login but data is preserved.
    """
    try:
        logger.info(f" Admin deactivating user: {user_id}")
        
        # First, get user to check current status and type
        user = await db_manager.get_user(user_id)
        
        if not user:
            logger.warning(f" User not found for deactivation: {user_id}")
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"User not found: {user_id}"
            )
        
        # Check if already deactivated
        if not user.get("is_active", True):
            logger.warning(f" User already deactivated: {user_id}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"User is already deactivated: {user['name']}"
            )
        
        user_type = user.get("user_type", "unknown")
        user_name = user.get("name", "Unknown")
        
        logger.info(f" Deactivating {user_type} user: {user_name}")
        
        # Deactivate user in database
        success = await db_manager.deactivate_user(user_id)
        
        if not success:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Deactivation failed - user not found"
            )
        
        deactivated_at = datetime.utcnow().isoformat()
        
        logger.info(f" User deactivated successfully: {user_id} ({user_name})")
        
        return {
            "message": "User deactivated successfully",
            "user_id": user_id,
            "user_name": user_name,
            "user_type": user_type,
            "deactivated_at": deactivated_at,
            "note": "User cannot login but data is preserved. To reactivate, update is_active to True."
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f" User deactivation failed: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


@dashboard_router.post(
    "/admin/users/{user_id}/reactivate",
    summary="Reactivate User (VR or Dashboard)",
    description="""
    **Admin reactivates a deactivated user account**
    
    Works for both VR and Dashboard users.
    Sets is_active flag back to True.
    """,
    dependencies=[Depends(get_current_admin)],
    responses={
        200: {"description": "User reactivated successfully"},
        404: {"description": "User not found"},
        400: {"description": "User already active"},
        401: {"description": "Admin authentication required"}
    }
)
async def reactivate_user_endpoint(
    user_id: str,
    admin: dict = Depends(get_current_admin)
):
    """
    Admin reactivates a deactivated user.
    """
    try:
        logger.info(f" Admin reactivating user: {user_id}")
        
        # Get user to check status
        user = await db_manager.get_user(user_id)
        
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"User not found: {user_id}"
            )
        
        # Check if already active
        if user.get("is_active", True):
            logger.warning(f" User already active: {user_id}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"User is already active: {user['name']}"
            )
        
        user_type = user.get("user_type", "unknown")
        user_name = user.get("name", "Unknown")
        
        logger.info(f" Reactivating {user_type} user: {user_name}")
        
        # Reactivate user
        success = await db_manager.activate_user(user_id)
        
        if not success:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Reactivation failed - user not found"
            )
        
        reactivated_at = datetime.utcnow().isoformat()
        
        logger.info(f" User reactivated successfully: {user_id} ({user_name})")
        
        return {
            "message": "User reactivated successfully",
            "user_id": user_id,
            "user_name": user_name,
            "user_type": user_type,
            "reactivated_at": reactivated_at,
            "note": "User can now login again."
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f" User reactivation failed: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )


@dashboard_router.get(
    "/admin/all-users",
    response_model=List[UserDetailsResponse],
    summary="Get All Users (VR + Dashboard with Filter)",
    description="""
    **Admin retrieves ALL users with optional type filtering**
    
    Returns paginated list of users with optional filtering by user type.
    
    **Query Parameters:**
    - skip: Pagination offset (default: 0)
    - limit: Maximum users to return (default: 100)
    - user_type: Filter by type ('vr', 'dashboard', or None for all)
    - include_inactive: Include deactivated users (default: False)
    
    **Examples:**
    - `/admin/all-users` → Returns all users (VR + Dashboard)
    - `/admin/all-users?user_type=vr` → Returns only VR users
    - `/admin/all-users?user_type=dashboard` → Returns only Dashboard users
    - `/admin/all-users?include_inactive=true` → Includes deactivated users
    """,
    dependencies=[Depends(get_current_admin)],
    responses={
        200: {"description": "List of users (filtered by type if specified)"},
        401: {"description": "Admin authentication required"}
    }
)
async def get_all_users_unified(
    skip: int = 0,
    limit: int = 100,
    user_type: Optional[str] = None,  # 'vr', 'dashboard', or None
    include_inactive: bool = False,
    admin: dict = Depends(get_current_admin)
):
    """
    Admin retrieves all users with optional type filtering.
    """
    try:
        filter_desc = f"type={user_type}" if user_type else "all types"
        logger.info(f" Admin fetching users (skip={skip}, limit={limit}, {filter_desc})")
        
        # Validate user_type if provided
        if user_type and user_type not in ["vr", "dashboard"]:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="user_type must be 'vr', 'dashboard', or omitted for all users"
            )
        
        # Get users from database
        users = await db_manager.get_all_users(
            skip=skip,
            limit=limit,
            include_inactive=include_inactive,
            user_type=user_type  # None = all users, 'vr' = VR only, 'dashboard' = Dashboard only
        )
        
        # Convert to response model
        user_responses = []
        vr_count = 0
        dashboard_count = 0
        
        for user in users:
            user_type_val = user.get("user_type", "unknown")
            if user_type_val == "vr":
                vr_count += 1
            elif user_type_val == "dashboard":
                dashboard_count += 1
            
            user_responses.append(UserDetailsResponse(
                user_id=user["user_id"],
                name=user["name"],
                username=user.get("username"),  # None for VR users
                email=user.get("email"),
                phone=user.get("phone"),
                notes=user.get("notes"),
                is_active=user.get("is_active", True),
                created_at=user["created_at"],
                last_login=user.get("last_login"),
                total_sessions=user.get("total_sessions", 0),
                total_downloads=user.get("total_downloads", 0),
                user_type=user_type_val
            ))
        
        logger.info(
            f" Fetched {len(user_responses)} users "
            f"(VR: {vr_count}, Dashboard: {dashboard_count})"
        )
        
        return user_responses
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f" Failed to fetch users: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )
