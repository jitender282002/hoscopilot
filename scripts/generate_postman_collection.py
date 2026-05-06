import json
import os
from datetime import datetime
from typing import Dict, Any

# Test scripts to be included in the collection
TEST_SCRIPTS = {
    "auth_tests": """
    // Test for successful login
    pm.test("Status code is 200", function() {
        pm.response.to.have.status(200);
    });
    
    pm.test("Response has access token", function() {
        const jsonData = pm.response.json();
        pm.expect(jsonData).to.have.property('access_token');
        pm.expect(jsonData.access_token).to.be.a('string');
        pm.expect(jsonData.access_token).to.not.be.empty;
        
        // Store the access token in the environment
        pm.environment.set("access_token", jsonData.access_token);
    });
    
    // Only run these tests if we got a refresh token
    const jsonData = pm.response.json();
    if (jsonData.refresh_token) {
        pm.test("Response has refresh token", function() {
            pm.expect(jsonData).to.have.property('refresh_token');
            pm.expect(jsonData.refresh_token).to.be.a('string');
            pm.expect(jsonData.refresh_token).to.not.be.empty;
            
            // Store the refresh token in the environment
            pm.environment.set("refresh_token", jsonData.refresh_token);
        });
    }
    """,
    "refresh_token_tests": """
    pm.test("Status code is 200", function() {
        pm.response.to.have.status(200);
    });
    
    pm.test("Response has new access token", function() {
        const jsonData = pm.response.json();
        pm.expect(jsonData).to.have.property('access_token');
        pm.expect(jsonData.access_token).to.be.a('string');
        pm.expect(jsonData.access_token).to.not.be.empty;
        
        // Update the access token in the environment
        pm.environment.set("access_token", jsonData.access_token);
    });
    """,
    "list_paginated_tests": """
    pm.test("Status code is 200", function() {
        pm.response.to.have.status(200);
    });
    
    pm.test("Response has pagination data", function() {
        const jsonData = pm.response.json();
        pm.expect(jsonData).to.have.property('pagination');
        pm.expect(jsonData.pagination).to.have.property('total');
        pm.expect(jsonData).to.have.property('items');
        pm.expect(jsonData.items).to.be.an('array');
    });
    """,
    "list_meta_tests": """
    pm.test("Status code is 200", function() {
        pm.response.to.have.status(200);
    });

    pm.test("Response has pagination data", function() {
        const jsonData = pm.response.json();
        pm.expect(jsonData).to.have.property('meta');
        pm.expect(jsonData.meta).to.have.property('total');
        pm.expect(jsonData).to.have.property('items');
        pm.expect(jsonData.items).to.be.an('array');
    });
    """,
    "list_array_tests": """
    pm.test("Status code is 200", function() {
        pm.response.to.have.status(200);
    });

    pm.test("Response is an array", function() {
        const jsonData = pm.response.json();
        pm.expect(jsonData).to.be.an('array');
    });
    """,
    "list_audit_tests": """
    pm.test("Status code is 200", function() {
        pm.response.to.have.status(200);
    });

    pm.test("Response has pagination data", function() {
        const jsonData = pm.response.json();
        pm.expect(jsonData).to.have.property('total');
        pm.expect(jsonData).to.have.property('logs');
        pm.expect(jsonData.logs).to.be.an('array');
    });
    """,
    "create_tests": """
    pm.test("Status code is 201", function() {
        pm.response.to.have.status(201);
    });
    
    pm.test("Response has created resource", function() {
        const jsonData = pm.response.json();
        pm.expect(jsonData).to.have.property('id');
    });
    """,
    "create_admin_tests": """
    pm.test("Status code is 201", function() {
        pm.response.to.have.status(201);
    });

    pm.test("Response has created resource", function() {
        const jsonData = pm.response.json();
        pm.expect(jsonData).to.have.property('id');
        pm.environment.set("created_admin_id", jsonData.id);
    });
    """,
    "create_org_tests": """
    pm.test("Status code is 201", function() {
        pm.response.to.have.status(201);
    });
    
    pm.test("Response has created resource", function() {
        const jsonData = pm.response.json();
        pm.expect(jsonData).to.have.property('id');
        pm.environment.set("organization_id", jsonData.id);
    });
    """,
    "get_tests": """
    pm.test("Status code is 200", function() {
        pm.response.to.have.status(200);
    });
    
    pm.test("Response has expected fields", function() {
        const jsonData = pm.response.json();
        pm.expect(jsonData).to.be.an('object');
    });
    """,
    "update_tests": """
    pm.test("Status code is 200", function() {
        pm.response.to.have.status(200);
    });
    """,
    "legacy_tests": """
    pm.test("Status code is 200", function() {
        pm.response.to.have.status(200);
    });
    
    pm.test("Legacy Success Response Structure", function() {
        var jsonData = pm.response.json();
        pm.expect(jsonData).to.have.property("success");
        pm.expect(jsonData.success).to.be.true;
        pm.expect(jsonData).to.have.property("message");
        pm.expect(jsonData).to.have.property("data");
    });
    """,
    "legacy_auth_tests": """
    pm.test("Status code is 200", function() {
        pm.response.to.have.status(200);
    });

    pm.test("Legacy Login Success", function() {
        var jsonData = pm.response.json();
        pm.expect(jsonData.success).to.be.true;
        pm.expect(jsonData.data).to.have.property("access_token");
        
        // Store token for subsequent legacy requests
        if(jsonData.data.access_token) {
            pm.environment.set("legacy_access_token", jsonData.data.access_token);
        }
    });
    """,
    "delete_tests": """
    pm.test("Status code is 204", function() {
        pm.response.to.have.status(204);
    });
    """,
}


def create_legacy_api_section() -> Dict[str, Any]:
    """Create Legacy API section covering all 24 endpoints."""
    return {
        "name": "Legacy API (v1 Compatibility)",
        "item": [
            {
                "name": "Auth",
                "item": [
                    {
                        "name": "Legacy Login",
                        "event": [
                            {
                                "listen": "test",
                                "script": {
                                    "exec": [TEST_SCRIPTS["legacy_auth_tests"]],
                                    "type": "text/javascript",
                                },
                            }
                        ],
                        "request": {
                            "method": "POST",
                            "header": [
                                {"key": "Content-Type", "value": "application/json"}
                            ],
                            "body": {
                                "mode": "raw",
                                "raw": json.dumps(
                                    {
                                        "username": "{{admin_email}}",
                                        "password": "{{admin_password}}",
                                    },
                                    indent=4,
                                ),
                            },
                            "url": {
                                "raw": "{{base_url}}/api/v1/admin/auth/login",
                                "host": ["{{base_url}}"],
                                "path": ["api", "v1", "admin", "auth", "login"],
                            },
                        },
                    },
                    {
                        "name": "Legacy Create Admin",
                        "event": [
                            {
                                "listen": "test",
                                "script": {
                                    "exec": [TEST_SCRIPTS["legacy_tests"]],
                                    "type": "text/javascript",
                                },
                            }
                        ],
                        "request": {
                            "method": "POST",
                            "header": [
                                {"key": "Content-Type", "value": "application/json"},
                                {
                                    "key": "Authorization",
                                    "value": "Bearer {{legacy_access_token}}",
                                },
                            ],
                            "body": {
                                "mode": "raw",
                                "raw": json.dumps(
                                    {
                                        "username": "legacy_new_admin",
                                        "email": "legacy_new@example.com",
                                        "password": "SecurePass123!",
                                    },
                                    indent=4,
                                ),
                            },
                            "url": {
                                "raw": "{{base_url}}/api/v1/admin/auth/create",
                                "host": ["{{base_url}}"],
                                "path": ["api", "v1", "admin", "auth", "create"],
                            },
                        },
                    },
                    {
                        "name": "Legacy Me",
                        "event": [
                            {
                                "listen": "test",
                                "script": {
                                    "exec": [TEST_SCRIPTS["legacy_tests"]],
                                    "type": "text/javascript",
                                },
                            }
                        ],
                        "request": {
                            "method": "GET",
                            "header": [
                                {
                                    "key": "Authorization",
                                    "value": "Bearer {{legacy_access_token}}",
                                }
                            ],
                            "url": {
                                "raw": "{{base_url}}/api/v1/admin/auth/me",
                                "host": ["{{base_url}}"],
                                "path": ["api", "v1", "admin", "auth", "me"],
                            },
                        },
                    },
                ],
            },
            {
                "name": "Organizations",
                "item": [
                    {
                        "name": "Legacy List Orgs",
                        "event": [
                            {
                                "listen": "test",
                                "script": {
                                    "exec": [TEST_SCRIPTS["legacy_tests"]],
                                    "type": "text/javascript",
                                },
                            }
                        ],
                        "request": {
                            "method": "GET",
                            "header": [
                                {
                                    "key": "Authorization",
                                    "value": "Bearer {{legacy_access_token}}",
                                }
                            ],
                            "url": {
                                "raw": "{{base_url}}/api/v1/admin/organizations/",
                                "host": ["{{base_url}}"],
                                "path": ["api", "v1", "admin", "organizations", ""],
                            },
                        },
                    },
                    {
                        "name": "Legacy Create Org",
                        "event": [
                            {
                                "listen": "test",
                                "script": {
                                    "exec": [TEST_SCRIPTS["legacy_tests"]],
                                    "type": "text/javascript",
                                },
                            }
                        ],
                        "request": {
                            "method": "POST",
                            "header": [
                                {"key": "Content-Type", "value": "application/json"},
                                {
                                    "key": "Authorization",
                                    "value": "Bearer {{legacy_access_token}}",
                                },
                            ],
                            "body": {
                                "mode": "raw",
                                "raw": json.dumps(
                                    {
                                        "name": "Legacy Created Org",
                                        "email": "legacy_org@test.com",
                                    },
                                    indent=4,
                                ),
                            },
                            "url": {
                                "raw": "{{base_url}}/api/v1/admin/organizations/",
                                "host": ["{{base_url}}"],
                                "path": ["api", "v1", "admin", "organizations", ""],
                            },
                        },
                    },
                ],
            },
            {
                "name": "Org Users",
                "item": [
                    {
                        "name": "Legacy List users",
                        "event": [
                            {
                                "listen": "test",
                                "script": {
                                    "exec": [TEST_SCRIPTS["legacy_tests"]],
                                    "type": "text/javascript",
                                },
                            }
                        ],
                        "request": {
                            "method": "GET",
                            "header": [
                                {
                                    "key": "Authorization",
                                    "value": "Bearer {{legacy_access_token}}",
                                }
                            ],
                            "url": {
                                "raw": "{{base_url}}/api/v1/admin/organizations/users",
                                "host": ["{{base_url}}"],
                                "path": [
                                    "api",
                                    "v1",
                                    "admin",
                                    "organizations",
                                    "users",
                                ],
                            },
                        },
                    }
                ],
            },
        ],
    }


def create_auth_section() -> Dict[str, Any]:
    """Create authentication section with login and token refresh endpoints."""
    return {
        "name": "Authentication",
        "item": [
            {
                "name": "Login",
                "event": [
                    {
                        "listen": "test",
                        "script": {
                            "exec": [TEST_SCRIPTS["auth_tests"]],
                            "type": "text/javascript",
                        },
                    }
                ],
                "request": {
                    "method": "POST",
                    "header": [{"key": "Content-Type", "value": "application/json"}],
                    "body": {
                        "mode": "raw",
                        "raw": json.dumps(
                            {
                                "identifier": "{{admin_email}}",
                                "password": "{{admin_password}}",
                            },
                            indent=4,
                        ),
                    },
                    "url": {
                        "raw": "{{base_url}}/api/v1/admin-users/auth/login",
                        "host": ["{{base_url}}"],
                        "path": ["api", "v1", "admin-users", "auth", "login"],
                    },
                },
            },
            {
                "name": "Refresh Token",
                "event": [
                    {
                        "listen": "test",
                        "script": {
                            "exec": [TEST_SCRIPTS["refresh_token_tests"]],
                            "type": "text/javascript",
                        },
                    }
                ],
                "request": {
                    "method": "POST",
                    "header": [{"key": "Content-Type", "value": "application/json"}],
                    "body": {
                        "mode": "raw",
                        "raw": json.dumps(
                            {"refresh_token": "{{refresh_token}}"}, indent=4
                        ),
                    },
                    "url": {
                        "raw": "{{base_url}}/api/v1/admin-users/auth/refresh",
                        "host": ["{{base_url}}"],
                        "path": ["api", "v1", "admin-users", "auth", "refresh"],
                    },
                },
            },
            {
                "name": "Logout",
                "event": [
                    {
                        "listen": "test",
                        "script": {
                            "exec": [
                                'pm.test("Status code is 200", function() {',
                                "    pm.response.to.have.status(200);",
                                "});",
                            ],
                            "type": "text/javascript",
                        },
                    }
                ],
                "request": {
                    "method": "POST",
                    "header": [
                        {"key": "Content-Type", "value": "application/json"},
                        {"key": "Authorization", "value": "Bearer {{access_token}}"},
                    ],
                    "url": {
                        "raw": "{{base_url}}/api/v1/admin-users/auth/logout",
                        "host": ["{{base_url}}"],
                        "path": ["api", "v1", "admin-users", "auth", "logout"],
                    },
                },
            },
        ],
    }


def create_admin_users_section() -> Dict[str, Any]:
    """Create admin users section with all CRUD operations."""
    return {
        "name": "Admin Users",
        "item": [
            {
                "name": "List Admin Users",
                "event": [
                    {
                        "listen": "test",
                        "script": {
                            "exec": [TEST_SCRIPTS["list_paginated_tests"]],
                            "type": "text/javascript",
                        },
                    }
                ],
                "request": {
                    "method": "GET",
                    "header": [
                        {"key": "Authorization", "value": "Bearer {{access_token}}"}
                    ],
                    "url": {
                        "raw": "{{base_url}}/api/v1/admin-users?limit=10&offset=0",
                        "host": ["{{base_url}}"],
                        "path": ["api", "v1", "admin-users"],
                        "query": [
                            {"key": "limit", "value": "10"},
                            {"key": "offset", "value": "0"},
                        ],
                    },
                },
            },
            {
                "name": "Create Admin User",
                "event": [
                    {
                        "listen": "test",
                        "script": {
                            "exec": [TEST_SCRIPTS["create_admin_tests"]],
                            "type": "text/javascript",
                        },
                    }
                ],
                "request": {
                    "method": "POST",
                    "header": [
                        {"key": "Content-Type", "value": "application/json"},
                        {"key": "Authorization", "value": "Bearer {{access_token}}"},
                    ],
                    "body": {
                        "mode": "raw",
                        "raw": json.dumps(
                            {
                                "email": "test.admin.{{$timestamp}}@example.com",
                                "password": "Test@12345",
                                "first_name": "Test",
                                "last_name": "Admin",
                                "role": "ADMIN",
                            },
                            indent=4,
                        ),
                    },
                    "url": {
                        "raw": "{{base_url}}/api/v1/admin-users",
                        "host": ["{{base_url}}"],
                        "path": ["api", "v1", "admin-users"],
                    },
                },
            },
            {
                "name": "Get Admin User by ID",
                "event": [
                    {
                        "listen": "test",
                        "script": {
                            "exec": [TEST_SCRIPTS["get_tests"]],
                            "type": "text/javascript",
                        },
                    }
                ],
                "request": {
                    "method": "GET",
                    "header": [
                        {"key": "Authorization", "value": "Bearer {{access_token}}"}
                    ],
                    "url": {
                        "raw": "{{base_url}}/api/v1/admin-users/{{created_admin_id}}",
                        "host": ["{{base_url}}"],
                        "path": ["api", "v1", "admin-users", "{{created_admin_id}}"],
                    },
                },
            },
            {
                "name": "Update Admin User",
                "event": [
                    {
                        "listen": "test",
                        "script": {
                            "exec": [TEST_SCRIPTS["update_tests"]],
                            "type": "text/javascript",
                        },
                    }
                ],
                "request": {
                    "method": "PUT",
                    "header": [
                        {"key": "Content-Type", "value": "application/json"},
                        {"key": "Authorization", "value": "Bearer {{access_token}}"},
                    ],
                    "body": {
                        "mode": "raw",
                        "raw": json.dumps(
                            {
                                "first_name": "Updated",
                                "last_name": "Name",
                                "role": "ADMIN",
                            },
                            indent=4,
                        ),
                    },
                    "url": {
                        "raw": "{{base_url}}/api/v1/admin-users/{{created_admin_id}}",
                        "host": ["{{base_url}}"],
                        "path": ["api", "v1", "admin-users", "{{created_admin_id}}"],
                    },
                },
            },
            {
                "name": "Delete Admin User",
                "event": [
                    {
                        "listen": "test",
                        "script": {
                            "exec": [TEST_SCRIPTS["delete_tests"]],
                            "type": "text/javascript",
                        },
                    }
                ],
                "request": {
                    "method": "DELETE",
                    "header": [
                        {"key": "Authorization", "value": "Bearer {{access_token}}"}
                    ],
                    "url": {
                        "raw": "{{base_url}}/api/v1/admin-users/{{created_admin_id}}",
                        "host": ["{{base_url}}"],
                        "path": ["api", "v1", "admin-users", "{{created_admin_id}}"],
                    },
                },
            },
        ],
    }


def create_org_users_section() -> Dict[str, Any]:
    """Create organization users section with all CRUD operations."""
    return {
        "name": "Organization Users",
        "item": [
            {
                "name": "Create Organization User",
                "event": [
                    {
                        "listen": "test",
                        "script": {
                            "exec": [TEST_SCRIPTS["create_tests"]],
                            "type": "text/javascript",
                        },
                    }
                ],
                "request": {
                    "method": "POST",
                    "header": [
                        {"key": "Content-Type", "value": "application/json"},
                        {"key": "Authorization", "value": "Bearer {{access_token}}"},
                    ],
                    "body": {
                        "mode": "raw",
                        "raw": json.dumps(
                            {
                                "email": "user@org.com",
                                "role": "user",
                                "message": "Welcome to the team!",
                                "permissions": [],
                            },
                            indent=4,
                        ),
                    },
                    "url": {
                        "raw": "{{base_url}}/api/v1/org-users/invite?organization_id={{organization_id}}",
                        "host": ["{{base_url}}"],
                        "path": ["api", "v1", "org-users", "invite"],
                        "query": [
                            {"key": "organization_id", "value": "{{organization_id}}"}
                        ],
                    },
                },
            },
            {
                "name": "List Organization Users",
                "event": [
                    {
                        "listen": "test",
                        "script": {
                            "exec": [TEST_SCRIPTS["list_meta_tests"]],
                            "type": "text/javascript",
                        },
                    }
                ],
                "request": {
                    "method": "GET",
                    "header": [
                        {"key": "Authorization", "value": "Bearer {{access_token}}"}
                    ],
                    "url": {
                        "raw": "{{base_url}}/api/v1/org-users?organization_id={{organization_id}}&limit=10&offset=0",
                        "host": ["{{base_url}}"],
                        "path": ["api", "v1", "org-users"],
                        "query": [
                            {"key": "organization_id", "value": "{{organization_id}}"},
                            {"key": "limit", "value": "10"},
                            {"key": "offset", "value": "0"},
                        ],
                    },
                },
            },
        ],
    }


def create_organizations_section() -> Dict[str, Any]:
    """Create organizations section with all CRUD operations."""
    return {
        "name": "Organizations",
        "item": [
            {
                "name": "List Organizations",
                "event": [
                    {
                        "listen": "test",
                        "script": {
                            "exec": [TEST_SCRIPTS["list_array_tests"]],
                            "type": "text/javascript",
                        },
                    }
                ],
                "request": {
                    "method": "GET",
                    "header": [
                        {"key": "Authorization", "value": "Bearer {{access_token}}"}
                    ],
                    "url": {
                        "raw": "{{base_url}}/api/v1/organizations",
                        "host": ["{{base_url}}"],
                        "path": ["api", "v1", "organizations"],
                    },
                },
            },
            {
                "name": "Create Organization",
                "event": [
                    {
                        "listen": "test",
                        "script": {
                            "exec": [TEST_SCRIPTS["create_org_tests"]],
                            "type": "text/javascript",
                        },
                    }
                ],
                "request": {
                    "method": "POST",
                    "header": [
                        {"key": "Content-Type", "value": "application/json"},
                        {"key": "Authorization", "value": "Bearer {{access_token}}"},
                    ],
                    "body": {
                        "mode": "raw",
                        "raw": json.dumps(
                            {
                                "name": "Test Org {{$timestamp}}",
                                "description": "Auto-generated organization",
                                "is_active": True,
                            },
                            indent=4,
                        ),
                    },
                    "url": {
                        "raw": "{{base_url}}/api/v1/organizations",
                        "host": ["{{base_url}}"],
                        "path": ["api", "v1", "organizations"],
                    },
                },
            },
        ],
    }


def create_audit_logs_section() -> Dict[str, Any]:
    """Create audit logs section with list endpoint."""
    return {
        "name": "Audit Logs",
        "item": [
            {
                "name": "Get Audit Logs",
                "event": [
                    {
                        "listen": "test",
                        "script": {
                            "exec": [TEST_SCRIPTS["list_audit_tests"]],
                            "type": "text/javascript",
                        },
                    }
                ],
                "request": {
                    "method": "GET",
                    "header": [
                        {"key": "Authorization", "value": "Bearer {{access_token}}"}
                    ],
                    "url": {
                        "raw": "{{base_url}}/api/v1/audit-logs?limit=10&offset=0",
                        "host": ["{{base_url}}"],
                        "path": ["api", "v1", "audit-logs"],
                        "query": [
                            {"key": "limit", "value": "10"},
                            {"key": "offset", "value": "0"},
                        ],
                    },
                },
            }
        ],
    }


def create_system_section() -> Dict[str, Any]:
    """Create system section with health check endpoint."""
    return {
        "name": "System",
        "item": [
            {
                "name": "Health Check",
                "event": [
                    {
                        "listen": "test",
                        "script": {
                            "exec": [
                                'pm.test("Status code is 200", function() {',
                                "    pm.response.to.have.status(200);",
                                "});",
                                "",
                                'pm.test("Response has status", function() {',
                                "    const jsonData = pm.response.json();",
                                "    pm.expect(jsonData).to.have.property('status');",
                                "    pm.expect(jsonData.status).to.equal('ok');",
                                "});",
                            ],
                            "type": "text/javascript",
                        },
                    }
                ],
                "request": {
                    "method": "GET",
                    "url": {
                        "raw": "{{base_url}}/api/v1/system/health",
                        "host": ["{{base_url}}"],
                        "path": ["api", "v1", "system", "health"],
                    },
                },
            },
            {
                "name": "System Info",
                "event": [
                    {
                        "listen": "test",
                        "script": {
                            "exec": [
                                'pm.test("Status code is 200", function() {',
                                "    pm.response.to.have.status(200);",
                                "});",
                                "",
                                'pm.test("Response has version info", function() {',
                                "    const jsonData = pm.response.json();",
                                "    pm.expect(jsonData).to.have.property('version');",
                                "    pm.expect(jsonData).to.have.property('environment');",
                                "});",
                            ],
                            "type": "text/javascript",
                        },
                    }
                ],
                "request": {
                    "method": "GET",
                    "header": [
                        {"key": "Authorization", "value": "Bearer {{access_token}}"}
                    ],
                    "url": {
                        "raw": "{{base_url}}/api/v1/system/info",
                        "host": ["{{base_url}}"],
                        "path": ["api", "v1", "system", "info"],
                    },
                },
            },
        ],
    }


def generate_postman_collection() -> None:
    """Generate a comprehensive Postman collection with automated tests."""
    collection = {
        "info": {
            "name": "AcuroN Backend API - Automated Tests",
            "description": "Complete Postman collection for AcuroN Backend API with automated tests",
            "schema": "https://schema.getpostman.com/json/collection/v2.1.0/collection.json",
            "_postman_id": "acuron-backend-api-automated-tests",
        },
        "item": [
            create_legacy_api_section(),
            create_auth_section(),
            create_admin_users_section(),
            create_organizations_section(),
            create_org_users_section(),
            create_audit_logs_section(),
            create_system_section(),
        ],
        "event": [
            {
                "listen": "prerequest",
                "script": {
                    "type": "text/javascript",
                    "exec": ["// Pre-request scripts can be added here"],
                },
            },
            {
                "listen": "test",
                "script": {
                    "type": "text/javascript",
                    "exec": ["// Global test scripts can be added here"],
                },
            },
        ],
        "variable": [
            {"key": "base_url", "value": "http://localhost:8000", "type": "string"},
            {"key": "admin_email", "value": "admin@example.com", "type": "string"},
            {"key": "admin_password", "value": "your_admin_password", "type": "string"},
            {"key": "access_token", "value": "", "type": "string"},
            {"key": "refresh_token", "value": "", "type": "string"},
        ],
    }

    # Create the collections directory if it doesn't exist
    os.makedirs("postman/collections", exist_ok=True)

    # Save the collection to a file
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"postman/collections/acuron_automated_tests_{timestamp}.postman_collection.json"

    with open(filename, "w") as f:
        json.dump(collection, f, indent=2)

    print(f"Automated test collection generated: {filename}")

    # Generate environment file
    generate_environment_file()


def generate_environment_file() -> None:
    """Generate a Postman environment file with default values."""
    environment = {
        "id": "acuron-backend-env",
        "name": "AcuroN Backend",
        "values": [
            {"key": "base_url", "value": "http://localhost:8000", "enabled": True},
            {"key": "admin_email", "value": "admin@example.com", "enabled": True},
            {"key": "admin_password", "value": "your_admin_password", "enabled": True},
            {"key": "access_token", "value": "", "enabled": True},
            {"key": "refresh_token", "value": "", "enabled": True},
        ],
        "_postman_variable_scope": "environment",
    }

    # Create the environments directory if it doesn't exist
    os.makedirs("postman/environments", exist_ok=True)

    # Save the environment to a file
    env_filename = "postman/environments/acuron_backend_environment.json"

    with open(env_filename, "w") as f:
        json.dump(environment, f, indent=2)

    print(f"Postman environment file generated: {env_filename}")


if __name__ == "__main__":
    generate_postman_collection()
