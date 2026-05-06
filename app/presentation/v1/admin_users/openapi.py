from fastapi import status

# Common response schemas
COMMON_RESPONSES = {
    "400": {"description": "Bad request - Invalid input data"},
    "401": {"description": "Unauthorized - Authentication required"},
    "403": {"description": "Forbidden - Insufficient permissions"},
    "404": {"description": "Not found - Resource not found"},
    "422": {"description": "Validation error - Invalid request format"},
    "500": {"description": "Internal server error"}
}

# Admin User Management
CREATE_ADMIN_USER = {
    "summary": "Create new admin user",
    "description": "Registers a new administrator inside the platform. Requires superadmin privileges.",
    "responses": {
        status.HTTP_201_CREATED: {
            "description": "Admin user created successfully",
            "content": {
                "application/json": {
                    "example": {
                        "id": 1,
                        "username": "newadmin",
                        "email": "admin@example.com",
                        "role": "admin",
                        "is_active": True,
                        "created_at": "2025-01-01T00:00:00Z"
                    }
                }
            }
        },
        **COMMON_RESPONSES
    }
}

LIST_ADMIN_USERS = {
    "summary": "List admin users (paginated)",
    "description": "Returns paginated list of admin users with filtering and sorting capabilities.",
    "parameters": [
        {
            "name": "page",
            "in": "query",
            "description": "Page number",
            "required": False,
            "schema": {"type": "integer", "default": 1, "minimum": 1}
        },
        {
            "name": "limit",
            "in": "query",
            "description": "Items per page (max 100)",
            "required": False,
            "schema": {"type": "integer", "default": 20, "minimum": 1, "maximum": 100}
        },
        {
            "name": "search",
            "in": "query",
            "description": "Search term (searches in name, email, username)",
            "required": False,
            "schema": {"type": "string"}
        },
        {
            "name": "role",
            "in": "query",
            "description": "Filter by role (admin, superadmin)",
            "required": False,
            "schema": {"type": "string", "enum": ["admin", "superadmin"]}
        },
        {
            "name": "is_active",
            "in": "query",
            "description": "Filter by active status",
            "required": False,
            "schema": {"type": "boolean"}
        }
    ],
    "responses": {
        status.HTTP_200_OK: {
            "description": "List of admin users retrieved successfully",
            "content": {
                "application/json": {
                    "example": {
                        "items": [
                            {
                                "id": 1,
                                "username": "admin1",
                                "email": "admin1@example.com",
                                "role": "superadmin",
                                "is_active": True,
                                "created_at": "2025-01-01T00:00:00Z"
                            }
                        ],
                        "total": 1,
                        "page": 1,
                        "pages": 1,
                        "size": 20
                    }
                }
            }
        },
        **{k: v for k, v in COMMON_RESPONSES.items() if k != "404"}
    }
}

GET_ADMIN_BY_ID = {
    "summary": "Get admin user by ID",
    "description": "Retrieves detailed information about a specific admin user.",
    "responses": {
        status.HTTP_200_OK: {
            "description": "Admin user details retrieved successfully",
            "content": {
                "application/json": {
                    "example": {
                        "id": 1,
                        "username": "admin1",
                        "email": "admin1@example.com",
                        "role": "superadmin",
                        "is_active": True,
                        "created_at": "2025-01-01T00:00:00Z",
                        "last_login": "2025-01-01T12:00:00Z"
                    }
                }
            }
        },
        **COMMON_RESPONSES
    }
}

UPDATE_ADMIN_USER = {
    "summary": "Update admin user",
    "description": "Modify user profile fields such as name, email, username.",
    "responses": {
        status.HTTP_200_OK: {
            "description": "Admin user updated successfully",
            "content": {
                "application/json": {
                    "example": {
                        "id": 1,
                        "username": "updated_admin",
                        "email": "updated@example.com",
                        "role": "admin",
                        "is_active": True
                    }
                }
            }
        },
        **COMMON_RESPONSES
    }
}

DELETE_ADMIN_USER = {
    "summary": "Delete admin user",
    "description": "Soft deletes an admin user. Requires superadmin privileges.",
    "responses": {
        status.HTTP_204_NO_CONTENT: {
            "description": "Admin user deleted successfully"
        },
        **COMMON_RESPONSES
    }
}

# Authentication
LOGIN = {
    "summary": "Admin Login",
    "description": "Authenticates admin and returns JWT access and refresh tokens.",
    "requestBody": {
        "required": True,
        "content": {
            "application/json": {
                "example": {
                    "username": "admin",
                    "password": "securepassword123"
                }
            }
        }
    },
    "responses": {
        status.HTTP_200_OK: {
            "description": "Login successful",
            "content": {
                "application/json": {
                    "example": {
                        "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
                        "token_type": "bearer",
                        "expires_in": 3600,
                        "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
                    }
                }
            }
        },
        status.HTTP_400_BAD_REQUEST: {
            "description": "Invalid username or password"
        },
        status.HTTP_401_UNAUTHORIZED: {
            "description": "Incorrect username or password"
        }
    }
}

# Password Management
CHANGE_PASSWORD = {
    "summary": "Change admin user password",
    "description": "Updates password with secure hashing and audit logging.",
    "requestBody": {
        "required": True,
        "content": {
            "application/json": {
                "example": {
                    "current_password": "oldpassword123",
                    "new_password": "newsecurepassword456",
                    "confirm_password": "newsecurepassword456"
                }
            }
        }
    },
    "responses": {
        status.HTTP_200_OK: {
            "description": "Password changed successfully",
            "content": {
                "application/json": {
                    "example": {
                        "message": "Password updated successfully"
                    }
                }
            }
        },
        **{k: v for k, v in COMMON_RESPONSES.items() if k != "404"}
    }
}

# User Status Management
DEACTIVATE_USER = {
    "summary": "Deactivate admin user",
    "description": "Deactivates an admin user account. Requires superadmin privileges.",
    "responses": {
        status.HTTP_200_OK: {
            "description": "User deactivated successfully",
            "content": {
                "application/json": {
                    "example": {
                        "id": 1,
                        "username": "deactivated_user",
                        "email": "user@example.com",
                        "is_active": False
                    }
                }
            }
        },
        **COMMON_RESPONSES
    }
}

ACTIVATE_USER = {
    "summary": "Activate admin user",
    "description": "Reactivates a deactivated admin user account. Requires superadmin privileges.",
    "responses": {
        status.HTTP_200_OK: {
            "description": "User activated successfully",
            "content": {
                "application/json": {
                    "example": {
                        "id": 1,
                        "username": "reactivated_user",
                        "email": "user@example.com",
                        "is_active": True
                    }
                }
            }
        },
        **COMMON_RESPONSES
    }
}

# Role Management
CHANGE_ROLE = {
    "summary": "Change admin role",
    "description": "Updates the role of an admin user. Requires superadmin privileges.",
    "requestBody": {
        "required": True,
        "content": {
            "application/json": {
                "example": {
                    "role": "admin",
                    "reason": "Role change due to position update"
                }
            }
        }
    },
    "responses": {
        status.HTTP_200_OK: {
            "description": "Role updated successfully",
            "content": {
                "application/json": {
                    "example": {
                        "id": 1,
                        "username": "user1",
                        "role": "admin",
                        "previous_role": "staff"
                    }
                }
            }
        },
        **COMMON_RESPONSES
    }
}

# Session Management
REVOKE_SESSIONS = {
    "summary": "Revoke all active sessions",
    "description": "Invalidates all active sessions for a user, forcing them to log in again. Requires admin privileges.",
    "responses": {
        status.HTTP_200_OK: {
            "description": "All sessions revoked successfully",
            "content": {
                "application/json": {
                    "example": {
                        "message": "All active sessions have been revoked",
                        "revoked_sessions": 3
                    }
                }
            }
        },
        **COMMON_RESPONSES
    }
}

# Bulk Operations
BULK_CREATE_USERS = {
    "summary": "Bulk create admin users",
    "description": "Create multiple admin users in a single operation. Requires superadmin privileges.",
    "requestBody": {
        "required": True,
        "content": {
            "application/json": {
                "example": {
                    "users": [
                        {
                            "username": "user1",
                            "email": "user1@example.com",
                            "password": "Password123!",
                            "role": "admin"
                        },
                        {
                            "username": "user2",
                            "email": "user2@example.com",
                            "password": "Password123!",
                            "role": "staff"
                        }
                    ]
                }
            }
        }
    },
    "responses": {
        status.HTTP_201_CREATED: {
            "description": "Bulk user creation completed",
            "content": {
                "application/json": {
                    "example": {
                        "total": 2,
                        "successful": 2,
                        "failed": 0,
                        "results": [
                            {
                                "username": "user1",
                                "status": "created",
                                "id": 101
                            },
                            {
                                "username": "user2",
                                "status": "created",
                                "id": 102
                            }
                        ]
                    }
                }
            }
        },
        **{k: v for k, v in COMMON_RESPONSES.items() if k != "404"}
    }
}

# Export all documentation constants
__all__ = [
    'CREATE_ADMIN_USER',
    'LIST_ADMIN_USERS',
    'GET_ADMIN_BY_ID',
    'UPDATE_ADMIN_USER',
    'DELETE_ADMIN_USER',
    'LOGIN',
    'CHANGE_PASSWORD',
    'DEACTIVATE_USER',
    'ACTIVATE_USER',
    'CHANGE_ROLE',
    'REVOKE_SESSIONS',
    'BULK_CREATE_USERS'
]
