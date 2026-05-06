"""Mapper for CustomReport entity and model."""

from app.domain.custom_reports.entities import CustomReport
from app.infrastructure.db.models.custom_reports import CustomReportModel


class CustomReportMapper:
    """Mapper for CustomReport entity and model."""

    @staticmethod
    def to_domain(model: CustomReportModel) -> CustomReport:
        """Convert model to domain entity."""
        return CustomReport(
            id=model.id,
            report_name=model.report_name,
            output_filters=model.output_filters or [],
            x_axis=model.x_axis,
            y_axis=model.y_axis,
            organization_id=model.organization_id,
            created_by=model.created_by,
            configuration=model.configuration or {},
            is_active=getattr(model, "is_active", True),
            send_email_daily=getattr(model, "send_email_daily", False),
            created_at=model.created_at,
            updated_at=model.updated_at,
        )

    @staticmethod
    def to_model(entity: CustomReport) -> CustomReportModel:
        """Convert domain entity to model."""
        return CustomReportModel(
            id=entity.id,
            report_name=entity.report_name,
            output_filters=entity.output_filters,
            x_axis=entity.x_axis,
            y_axis=entity.y_axis,
            organization_id=entity.organization_id,
            created_by=entity.created_by,
            configuration=entity.configuration or {},
            is_active=entity.is_active,
            send_email_daily=getattr(entity, "send_email_daily", False),
            created_at=entity.created_at,
            updated_at=entity.updated_at,
        )

    @staticmethod
    def update_model(model: CustomReportModel, entity: CustomReport) -> CustomReportModel:
        """Update model from domain entity."""
        model.report_name = entity.report_name
        model.output_filters = entity.output_filters
        model.x_axis = entity.x_axis
        model.y_axis = entity.y_axis
        model.organization_id = entity.organization_id
        model.configuration = entity.configuration or {}
        model.is_active = entity.is_active
        model.send_email_daily = getattr(entity, "send_email_daily", False)
        model.updated_at = entity.updated_at
        return model
