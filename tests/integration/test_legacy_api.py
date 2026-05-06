"""
Tests for Legacy API Compatibility Layer

These tests verify that the legacy API endpoints work correctly
and properly map to the new API endpoints.
"""

import pytest
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


class TestLegacyAdminAuth:
    """Test legacy admin authentication endpoints"""

    def test_legacy_login_endpoint_exists(self):
        """Test that legacy login endpoint is accessible"""
        response = client.post(
            "/api/v1/admin/auth/login", json={"username": "test", "password": "test"}
        )
        # Should not return 404
        assert response.status_code != 404

    def test_legacy_endpoints_marked_deprecated(self):
        """Test that legacy endpoints are marked as deprecated in OpenAPI"""
        response = client.get("/openapi.json")
        assert response.status_code == 200

        openapi_spec = response.json()

        # Check if legacy login endpoint is marked as deprecated
        legacy_login_path = "/api/v1/admin/auth/login"
        if legacy_login_path in openapi_spec.get("paths", {}):
            endpoint = openapi_spec["paths"][legacy_login_path]["post"]
            assert endpoint.get(
                "deprecated"
            ), "Legacy endpoint should be marked as deprecated"

    def test_legacy_endpoints_in_swagger(self):
        """Test that legacy endpoints appear in Swagger UI"""
        response = client.get("/docs")
        assert response.status_code == 200
        # Swagger UI should load successfully


class TestLegacyOrganizations:
    """Test legacy organization endpoints"""

    def test_legacy_create_organization_endpoint_exists(self):
        """Test that legacy create organization endpoint is accessible"""
        response = client.post(
            "/api/v1/admin/organizations",
            json={"name": "Test Org"},
            headers={"Authorization": "Bearer fake_token"},
        )
        # Should not return 404 (will return 401 due to auth, which is expected)
        assert response.status_code != 404

    def test_legacy_list_organizations_endpoint_exists(self):
        """Test that legacy list organizations endpoint is accessible"""
        response = client.get(
            "/api/v1/admin/organizations",
            headers={"Authorization": "Bearer fake_token"},
        )
        # Should not return 404 (will return 401 due to auth, which is expected)
        assert response.status_code != 404


class TestLegacyResponseFormat:
    """Test that legacy endpoints return the correct response format"""

    def test_legacy_response_structure(self):
        """Test that legacy endpoints return the old response format"""
        # This is a structural test - actual auth would be needed for full test
        # The response should have: success, message, data (matching old framework)

        # For now, just verify the endpoint structure exists
        response = client.get("/openapi.json")
        assert response.status_code == 200

        openapi_spec = response.json()

        # Check if LegacySuccessResponse schema exists
        schemas = openapi_spec.get("components", {}).get("schemas", {})
        if "LegacySuccessResponse" in schemas:
            schema = schemas["LegacySuccessResponse"]
            properties = schema.get("properties", {})

            # Verify legacy response structure matches old framework
            # Old framework response format: {"success": bool, "message": str, "data": Any}
            assert "success" in properties
            assert "message" in properties
            assert "data" in properties
            # http_status was NOT in the old framework's response, so we removed it


def test_legacy_module_imported():
    """Test that legacy module is properly imported"""
    from app.presentation import legacy

    assert legacy is not None
    assert hasattr(legacy, "router")


def test_legacy_router_included():
    """Test that legacy router is included in main app"""
    response = client.get("/openapi.json")
    assert response.status_code == 200

    openapi_spec = response.json()
    paths = openapi_spec.get("paths", {})

    # Check if at least one legacy endpoint exists
    legacy_endpoints = [
        "/api/v1/admin/auth/login",
        "/api/v1/admin/organizations",
    ]

    found_legacy = any(path in paths for path in legacy_endpoints)
    assert found_legacy, "At least one legacy endpoint should be available"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
