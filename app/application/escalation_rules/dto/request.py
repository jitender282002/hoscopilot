"""Request DTOs for Escalation Rules API."""

from typing import List, Optional, Dict, Any

from pydantic import BaseModel, Field, field_validator

from app.domain.escalation_rules.entities import EscalationStatus, EscalationTrigger


class ListEscalationRulesDTO(BaseModel):
    """DTO for listing escalation rules with filtering and pagination."""

    page: int = Field(1, ge=1, description="Page number (default: 1)")
    limit: int = Field(
        20, ge=1, le=100, description="Items per page (default: 20, max: 100)"
    )
    notification_rule_id: Optional[str] = Field(
        None, description="Filter by notification rule ID (UUID)"
    )
    status: Optional[EscalationStatus] = Field(None, description="Filter by status")
    trigger: Optional[EscalationTrigger] = Field(
        None, description="Filter by trigger type"
    )
    search: Optional[str] = Field(
        None, description="Search in rule name or description"
    )
    organization_id: Optional[int] = Field(
        None, description="Filter by organization ID"
    )
    is_active: Optional[bool] = Field(None, description="Filter by active status")

    @field_validator("search")
    @classmethod
    def validate_search(cls, v):
        if v and len(v) < 3:
            raise ValueError("Search term must be at least 3 characters")
        return v


class GetEscalationRuleDTO(BaseModel):
    """DTO for retrieving a specific escalation rule."""

    rule_id: str = Field(..., description="Escalation rule ID (UUID)")
    include_conditions: bool = Field(True, description="Include rule conditions")
    include_actions: bool = Field(True, description="Include rule actions")
    include_history: bool = Field(False, description="Include execution history")


class CreateEscalationRuleRequestDTO(BaseModel):
    """DTO for creating a new escalation rule."""

    name: str = Field(..., description="Rule name")
    description: Optional[str] = Field(None, description="Rule description")
    notification_rule_id: Optional[str] = Field(
        None, description="Associated notification rule ID (UUID)"
    )
    trigger: EscalationTrigger = Field(..., description="Trigger type")
    conditions: Dict[str, Any] = Field(..., description="Trigger conditions")
    actions: List[Dict[str, Any]] = Field(..., description="Escalation actions")
    priority: int = Field(1, ge=1, le=10, description="Rule priority (1-10)")
    timeout_minutes: int = Field(30, ge=1, le=1440, description="Timeout in minutes")
    max_escalations: int = Field(
        3, ge=1, le=10, description="Maximum escalation levels"
    )
    organization_id: int = Field(..., description="Organization ID")
    is_active: bool = Field(True, description="Whether the rule is active")

    @field_validator("name")
    @classmethod
    def validate_name(cls, v):
        if not v or not v.strip():
            raise ValueError("Name cannot be empty")
        if len(v) > 200:
            raise ValueError("Name too long (max 200 characters)")
        return v.strip()

    @field_validator("description")
    @classmethod
    def validate_description(cls, v):
        if v and len(v) > 1000:
            raise ValueError("Description too long (max 1000 characters)")
        return v

    @field_validator("actions")
    @classmethod
    def validate_actions(cls, v):
        if not v:
            raise ValueError("At least one action must be specified")
        return v


class UpdateEscalationRuleRequestDTO(BaseModel):
    """DTO for updating an escalation rule."""

    name: Optional[str] = Field(None, description="Updated rule name")
    description: Optional[str] = Field(None, description="Updated rule description")
    notification_rule_id: Optional[str] = Field(
        None, description="Updated notification rule ID (UUID)"
    )
    conditions: Optional[Dict[str, Any]] = Field(
        None, description="Updated trigger conditions"
    )
    actions: Optional[List[Dict[str, Any]]] = Field(
        None, description="Updated escalation actions"
    )
    priority: Optional[int] = Field(
        None, ge=1, le=10, description="Updated rule priority"
    )
    timeout_minutes: Optional[int] = Field(
        None, ge=1, le=1440, description="Updated timeout in minutes"
    )
    max_escalations: Optional[int] = Field(
        None, ge=1, le=10, description="Updated maximum escalation levels"
    )


    @field_validator("name")
    @classmethod
    def validate_name(cls, v):
        if v is not None:
            if not v or not v.strip():
                raise ValueError("Name cannot be empty")
            if len(v) > 200:
                raise ValueError("Name too long (max 200 characters)")
            return v.strip()
        return v

    @field_validator("description")
    @classmethod
    def validate_description(cls, v):
        if v is not None and len(v) > 1000:
            raise ValueError("Description too long (max 1000 characters)")
        return v

    @field_validator("actions")
    @classmethod
    def validate_actions(cls, v):
        if v is not None and not v:
            raise ValueError("At least one action must be specified")
        return v


class DeleteEscalationRuleDTO(BaseModel):
    """DTO for deleting an escalation rule."""

    rule_id: str = Field(..., description="Escalation rule ID (UUID)")
    reason: Optional[str] = Field(None, description="Reason for deletion")
    force_delete: bool = Field(False, description="Force delete even if rule is in use")

    @field_validator("reason")
    @classmethod
    def validate_reason(cls, v):
        if v and len(v) > 500:
            raise ValueError("Reason too long (max 500 characters)")
        return v


class TestEscalationRuleDTO(BaseModel):
    """DTO for testing an escalation rule."""

    rule_id: str = Field(..., description="Escalation rule ID (UUID)")
    test_data: Dict[str, Any] = Field(
        ..., description="Test data for trigger evaluation"
    )
    dry_run: bool = Field(True, description="Perform dry run without executing actions")


class TriggerEscalationRequestDTO(BaseModel):
    """DTO for manually triggering an escalation rule."""

    rule_id: str = Field(..., description="Escalation rule ID (UUID)")
    trigger_data: Dict[str, Any] = Field(..., description="Trigger data")
    context: Optional[Dict[str, Any]] = Field(None, description="Additional context")
    bypass_conditions: bool = Field(False, description="Bypass rule conditions")
