import pytest
from unittest.mock import MagicMock
from app.bootstrap.notification_rules.container import NotificationRulesContainer
from app.infrastructure.notification_rules.repository_impl import NotificationRuleRepositoryImpl
from app.application.notification_rules.use_cases.create_notification_rule import CreateNotificationRuleUseCase
from app.application.notification_rules.use_cases.delete_notification_rule import DeleteNotificationRuleUseCase

def test_notification_rules_container_wiring():
    """Verify that the container correctly provides all dependencies."""
    container = NotificationRulesContainer()
    
    # We catch errors during instantiation of providers
    try:
        repo_provider = container.notification_rules_repository
        create_use_case_provider = container.create_notification_rule_use_case
        update_use_case_provider = container.update_notification_rule_use_case
        delete_use_case_provider = container.delete_notification_rule_use_case
        
        assert repo_provider is not None
        assert create_use_case_provider is not None
        assert update_use_case_provider is not None
        assert delete_use_case_provider is not None
    except AttributeError as e:
        pytest.fail(f"Container missing provider: {e}")

def test_repository_methods_implemented():
    """Verify that RepositoryImpl has all required CRUD methods."""
    # We don't need real UoW for this structure check
    repo = NotificationRuleRepositoryImpl(unit_of_work=MagicMock())
    
    assert hasattr(repo, 'create'), "Repository missing 'create' method"
    assert hasattr(repo, 'update'), "Repository missing 'update' method"
    assert hasattr(repo, 'delete'), "Repository missing 'delete' method"
    assert hasattr(repo, 'get_by_id'), "Repository missing 'get_by_id' method"

def test_use_case_uow_injection():
    """Verify Use Cases accept unit_of_work in __init__."""
    repo_mock = MagicMock()
    uow_mock = MagicMock()
    
    try:
        use_case = CreateNotificationRuleUseCase(repository=repo_mock, unit_of_work=uow_mock)
        assert use_case._unit_of_work == uow_mock
    except TypeError as e:
        pytest.fail(f"CreateNotificationRuleUseCase instantiation failed: {e}")

    try:
        del_use_case = DeleteNotificationRuleUseCase(repository=repo_mock, unit_of_work=uow_mock)
        assert del_use_case._unit_of_work == uow_mock
    except TypeError as e:
        pytest.fail(f"DeleteNotificationRuleUseCase instantiation failed: {e}")
