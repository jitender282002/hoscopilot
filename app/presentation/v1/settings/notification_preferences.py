"""Notification Preferences API router."""

from typing import Any

from fastapi import APIRouter, Depends, Request, status, HTTPException
from loguru import logger

from app.application.user_notification_preferences.dto import (
    UpdateNotificationPreferencesDTO,
    TriggerTestNotificationDTO,
    NotificationPreferencesResponseDTO,
    UpdateNotificationPreferencesResponseDTO,
)
from app.application.user_notification_preferences.use_cases import (
    GetNotificationPreferencesUseCase,
    UpdateNotificationPreferencesUseCase,
    TriggerTestNotificationUseCase,
)
from app.core.auth import get_current_user, CurrentUser
from app.domain.enums.user_type import UserType
from app.infrastructure.db.factory import DBSessionFactory
from app.infrastructure.db.unit_of_work import UnitOfWork
from app.infrastructure.user_notification_preferences.repository_impl import UserNotificationPreferencesRepositoryImpl
from app.infrastructure.notifications.repository_impl import NotificationsRepositoryImpl
from app.bootstrap.application import ApplicationContainer

router = APIRouter(prefix="/notification-preferences", tags=["Notification Preferences"])


def get_notification_preferences_use_case(request: Request) -> GetNotificationPreferencesUseCase:
    """Dependency to get GetNotificationPreferencesUseCase."""
    container: ApplicationContainer = request.app.state.container
    db_session_factory = container.db_session_factory()
    session_factory = db_session_factory.session_factory  # Get the async_sessionmaker
    unit_of_work = UnitOfWork(session_factory)
    repository = UserNotificationPreferencesRepositoryImpl(unit_of_work)
    return GetNotificationPreferencesUseCase(repository, unit_of_work)


def get_update_notification_preferences_use_case(request: Request) -> UpdateNotificationPreferencesUseCase:
    """Dependency to get UpdateNotificationPreferencesUseCase."""
    container: ApplicationContainer = request.app.state.container
    db_session_factory = container.db_session_factory()
    session_factory = db_session_factory.session_factory  # Get the async_sessionmaker
    unit_of_work = UnitOfWork(session_factory)
    repository = UserNotificationPreferencesRepositoryImpl(unit_of_work)
    return UpdateNotificationPreferencesUseCase(repository, unit_of_work)


def get_trigger_test_notification_use_case(request: Request) -> TriggerTestNotificationUseCase:
    """Dependency to get TriggerTestNotificationUseCase."""
    container: ApplicationContainer = request.app.state.container
    db_session_factory = container.db_session_factory()
    session_factory = db_session_factory.session_factory  # Get the async_sessionmaker
    unit_of_work = UnitOfWork(session_factory)
    notification_repository = NotificationsRepositoryImpl(unit_of_work)
    preferences_repository = UserNotificationPreferencesRepositoryImpl(unit_of_work)
    return TriggerTestNotificationUseCase(
        notification_repository=notification_repository,
        preferences_repository=preferences_repository,
        unit_of_work=unit_of_work,
    )


@router.get(
    "/",
    response_model=NotificationPreferencesResponseDTO,
    summary="Get Notification Preferences",
    description="""Get the current user's notification preferences.

    **Authentication Required**

    Returns the user's notification preferences including:
    - `send_to_dashboard`: Whether to send notifications to dashboard
    - Future scope fields (not yet implemented):
      - `send_to_email`: Email notifications
      - `denial_trend_enabled`: Denial trend notifications
      - `cash_flow_enabled`: Cash flow notifications
    """,
)
async def get_notification_preferences(
    current_user: CurrentUser = Depends(get_current_user),
    use_case: GetNotificationPreferencesUseCase = Depends(get_notification_preferences_use_case),
) -> NotificationPreferencesResponseDTO:
    """Get notification preferences for the current user."""
    try:
        if not current_user.user_type:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="User type not found in token",
            )

        user_type = UserType.from_string(current_user.user_type)
        user_id = int(current_user.sub)

        return await use_case.execute(user_id, user_type)

    except Exception as e:
        logger.error(f"Error getting notification preferences: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get notification preferences: {str(e)}",
        )


@router.put(
    "/",
    response_model=UpdateNotificationPreferencesResponseDTO,
    status_code=status.HTTP_200_OK,
    summary="Update Notification Preferences",
    description="""Update the current user's notification preferences.

    **Authentication Required**

    **Request Body:**
    - `send_to_dashboard`: (Required) Enable/disable dashboard notifications
    - `send_to_email`: (Optional, Future scope) Email notifications
    - `denial_trend_enabled`: (Optional, Future scope) Denial trend notifications
    - `cash_flow_enabled`: (Optional, Future scope) Cash flow notifications

    **Note:** Currently only `send_to_dashboard` is implemented. Other fields are reserved for future implementation.
    """,
)
async def update_notification_preferences(
    payload: UpdateNotificationPreferencesDTO,
    current_user: CurrentUser = Depends(get_current_user),
    use_case: UpdateNotificationPreferencesUseCase = Depends(get_update_notification_preferences_use_case),
) -> UpdateNotificationPreferencesResponseDTO:
    """Update notification preferences for the current user."""
    try:
        if not current_user.user_type:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="User type not found in token",
            )

        user_type = UserType.from_string(current_user.user_type)
        user_id = int(current_user.sub)

        return await use_case.execute(user_id, user_type, payload)

    except Exception as e:
        logger.error(f"Error updating notification preferences: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update notification preferences: {str(e)}",
        )


@router.post(
    "/trigger-test",
    status_code=status.HTTP_200_OK,
    summary="Trigger Test Notification",
    description="""Trigger a test notification to verify the notification system is working.

    **Authentication Required**

    This endpoint:
    1. Checks your notification preferences
    2. Creates a test notification in the database
    3. Sends it to your dashboard via WebSocket (if `send_to_dashboard` is enabled)
    4. Returns notification details and delivery status

    **Request Body (Optional):**
    - `title`: Custom title for the test notification
    - `message`: Custom message for the test notification

    **Response:**
    - Notification details
    - Delivery status (dashboard sent, preferences checked)
    - WebSocket channel information

    **Example:**
    ```json
    {
      "title": "Test Alert",
      "message": "This is a test notification"
    }
    ```
    """,
)
async def trigger_test_notification(
    payload: TriggerTestNotificationDTO = TriggerTestNotificationDTO(),
    current_user: CurrentUser = Depends(get_current_user),
    use_case: TriggerTestNotificationUseCase = Depends(get_trigger_test_notification_use_case),
) -> dict:
    """Trigger a test notification for the current user."""
    try:
        if not current_user.user_type:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="User type not found in token",
            )

        user_type = UserType.from_string(current_user.user_type)
        user_id = int(current_user.sub)

        # Use custom title/message if provided, otherwise use defaults
        title = payload.title or "Test Notification"
        message = payload.message or "This is a test notification to verify the notification system is working correctly."

        result = await use_case.execute(user_id, user_type, title=title, message=message)
        
        if not result.get("success"):
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=result.get("message", "Failed to trigger test notification"),
            )

        return result

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error triggering test notification: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to trigger test notification: {str(e)}",
        )
