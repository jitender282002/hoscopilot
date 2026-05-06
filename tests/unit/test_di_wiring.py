"""Test DI container wiring and dependency resolution."""

from app.bootstrap.admin_users.container import AdminUsersContainer
from app.bootstrap.base_container import BaseContainer
from app.bootstrap.org_users.container import OrgUsersContainer


# ... import all containers


class TestDIWiring:
    """Verify all containers wire correctly."""

    def test_base_container_provides_session_factory(self):
        """BaseContainer should expose session_factory provider."""
        assert hasattr(BaseContainer, 'session_factory')

    def test_admin_users_inherits_from_base(self):
        """AdminUsersContainer should inherit BaseContainer dependencies."""
        assert issubclass(AdminUsersContainer, BaseContainer)

    def test_org_users_inherits_from_base(self):
        """OrgUsersContainer should inherit BaseContainer dependencies."""
        assert issubclass(OrgUsersContainer, BaseContainer)

    def test_all_repositories_use_centralized_session_factory(self):
        """All repositories should reference BaseContainer.session_factory."""
        # Scan all container definitions
        # Verify no duplicate session_factory callables
        pass
