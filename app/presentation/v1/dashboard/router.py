from __future__ import annotations

import asyncio
import json
from typing import Optional

from fastapi import APIRouter, Depends, Query, HTTPException, WebSocket, WebSocketDisconnect, status, Request
from fastapi.responses import HTMLResponse, StreamingResponse
from loguru import logger

# Lightweight router for dashboard endpoints (wire controller via DI or fallback)
from app.application.system.controllers.dashboard_controller import DashboardController
from app.application.user_dashboard_preferences.dto import (
    SaveDashboardLayoutDTO,
    DashboardLayoutResponseDTO,
    SaveDashboardLayoutResponseDTO,
)
from app.application.user_dashboard_preferences.use_cases import (
    SaveDashboardLayoutUseCase,
    GetDashboardLayoutUseCase,
)
from app.core.auth import get_current_user, CurrentUser
from app.domain.enums.user_type import UserType
from app.infrastructure.realtime.websocket_manager import websocket_manager
from app.infrastructure.realtime.sse_manager import sse_manager
from app.presentation.v1.dashboard import cache

router = APIRouter(prefix="/dashboard", tags=[" Dashboard"])

router.include_router(cache.router, prefix="/cache")


# Dependency resolver example: prefer DI container at runtime (ApplicationContainer should be passed)
def get_controller_dependency() -> DashboardController:
    """Get dashboard controller with proper services."""
    from app.infrastructure.metrics.system_metrics import SystemMetricsClient
    from app.application.system.services.system_health_service import SystemHealthService
    from app.application.system.services.user_activity_service import UserActivityService
    from app.application.system.services.integrations_service import IntegrationsService

    metrics = SystemMetricsClient(cache_ttl=5)
    health_service = SystemHealthService(metrics)
    user_activity_service = UserActivityService()
    integration_service = IntegrationsService(lambda: None)

    return DashboardController(
        health_service=health_service,
        user_activity_service=user_activity_service,
        integration_service=integration_service
    )


@router.get("/health")
async def get_health(controller: DashboardController = Depends(get_controller_dependency)):
    """Get system health summary."""
    if not controller or not controller.health:
        raise HTTPException(status_code=503, detail="Health service unavailable")
    return await controller.health()


@router.get("/users")
async def get_users(status: Optional[str] = Query(None, description="Filter by user status")):
    """Get user summary (counts, recent logins, filters)."""
    controller = get_controller_dependency()
    return await controller.users(status)


@router.get("/integrations")
async def get_integrations():
    """List integrations and statuses."""
    controller = get_controller_dependency()
    return await controller.integrations()


@router.post("/alerts/publish")
async def publish_alert(channel: str, payload: dict):
    """Publish an alert to realtime channel (used by system monitors)."""
    controller = get_controller_dependency()
    ok = await controller.publish_alert(channel, payload)
    if not ok:
        raise HTTPException(status_code=500, detail="Failed to publish alert")
    return {"ok": True}


# New endpoints for enhanced dashboard
@router.get("/users/summary")
async def get_users_summary(controller: DashboardController = Depends(get_controller_dependency)):
    """Get user statistics summary."""
    return await controller.get_user_summary()


@router.get("/users/activity")
async def get_recent_activity(
    hours: int = Query(24, le=168, description="Hours to look back (max 168)"),
    limit: int = Query(20, le=100, description="Maximum activities to return (max 100)"),
    controller: DashboardController = Depends(get_controller_dependency)
):
    """Get recent user activity."""
    return await controller.get_user_activity(hours=hours, limit=limit)


@router.get("/activity/summary")
async def get_activity_summary(
    days: int = Query(7, le=90, description="Days to include in summary (max 90)"),
    controller: DashboardController = Depends(get_controller_dependency)
):
    """Get activity trends over time."""
    return await controller.get_activity_summary(days=days)


@router.get("/overview")
async def get_dashboard_overview(controller: DashboardController = Depends(get_controller_dependency)):
    """Get all dashboard data in one request."""
    return await controller.get_dashboard_data()


@router.websocket("/ws/updates")
async def websocket_updates(
    websocket: WebSocket,
    channels: str = "system_health,user_activity,integrations"
):
    """
    WebSocket endpoint for real-time dashboard updates.

    Query Parameters:
        channels: Comma-separated list of channels to subscribe to
                 (system_health, user_activity, integrations)
    """
    channel_list = [c.strip() for c in channels.split(",") if c.strip()]

    try:
        await websocket_manager.connect(websocket, channel_list[0] if channel_list else "system_health")

        # Subscribe to additional channels
        for channel in channel_list[1:]:
            await websocket_manager.connect(websocket, channel)

        # Keep connection alive
        while True:
            data = await websocket.receive_text()
            # Handle pings or other messages if needed
            if data == "ping":
                await websocket.send_text("pong")

    except WebSocketDisconnect:
        pass
    finally:
        for channel in channel_list:
            await websocket_manager.disconnect(websocket, channel)


@router.get(
    "/notifications/stream",
    summary="Stream Notifications (SSE)",
    response_model=None,  # Disable response validation for streaming
    description="""Server-Sent Events (SSE) stream for real-time notifications.

    **Authentication Required** - Use Bearer token in Authorization header (same as all other APIs)

    This endpoint streams notifications to the client using Server-Sent Events (SSE).
    Perfect for one-way server-to-client communication.

    **How it works:**
    1. Client connects to this endpoint with Bearer token in Authorization header
    2. Server keeps connection open and streams events
    3. When a notification is created, it's sent to the client
    4. Connection automatically reconnects if dropped

    **Frontend Usage (JavaScript):**
    ```javascript
    // Using Fetch API (recommended - supports headers)
    const response = await fetch('/api/v1/dashboard/notifications/stream', {
      headers: {
        'Authorization': 'Bearer YOUR_TOKEN'
      }
    });
    
    const reader = response.body.getReader();
    const decoder = new TextDecoder();
    
    while (true) {
      const {done, value} = await reader.read();
      if (done) break;
      
      const chunk = decoder.decode(value);
      const lines = chunk.split('\\n');
      
      for (const line of lines) {
        if (line.startsWith('data: ')) {
          const data = JSON.parse(line.slice(6));
          if (data.type === 'notification') {
            showNotification(data.data);
          }
        }
      }
    }
    ```

    **Note:** Standard EventSource doesn't support custom headers in all browsers.
    For production, use Fetch API with ReadableStream or a Next.js API route proxy.
    """,
)
async def stream_notifications(
    current_user: CurrentUser = Depends(get_current_user),
):
    """Stream notifications via Server-Sent Events (SSE)."""
    try:
        if not current_user.user_type:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="User type not found in token",
            )

        user_id = int(current_user.sub)
        channel = f"user_{user_id}_notifications"

        async def event_generator():
            """Generate SSE events."""
            try:
                # Start streaming immediately
                async for event in sse_manager.stream_events(channel):
                    yield event
                    # Small delay to ensure each event is sent before next
                    await asyncio.sleep(0.01)
            except asyncio.CancelledError:
                # Client disconnected, normal behavior
                pass
            except Exception as e:
                logger.error(f"Error in SSE event generator: {str(e)}", exc_info=True)
                # Send error event before closing
                try:
                    yield f"data: {json.dumps({'type': 'error', 'message': 'Stream error occurred'})}\n\n"
                except:
                    pass

        return StreamingResponse(
            event_generator(),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "X-Accel-Buffering": "no",  # Disable nginx buffering
                "X-Content-Type-Options": "nosniff",
            },
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error streaming notifications: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to stream notifications: {str(e)}",
        )


@router.get("/sse-test", response_class=HTMLResponse)
async def sse_test():
    """Test Server-Sent Events (SSE) connection with the test HTML page."""
    from pathlib import Path
    
    # Get the project root directory (go up from app/presentation/v1/dashboard/router.py)
    # app/presentation/v1/dashboard/router.py -> app/presentation/v1/dashboard -> app/presentation/v1 -> app/presentation -> app -> root
    current_file = Path(__file__)
    project_root = current_file.parent.parent.parent.parent.parent
    test_file = project_root / "test-sse.html"
    
    if test_file.exists():
        return test_file.read_text()
    else:
        logger.warning(f"test-sse.html not found at {test_file}, serving inline version")
        # Fallback to a simple inline version
        return """
    <!DOCTYPE html>
    <html>
    <head>
        <title>WebSocket Test</title>
        <script>
            let socket;
            function connect() {
                const channels = document.getElementById('channels').value.split(',').map(c => c.trim());
                const url = `ws://${window.location.host}/dashboard/ws/updates?channels=${channels.join(',')}`;
                socket = new WebSocket(url);

                socket.onmessage = function(event) {
                    const data = JSON.parse(event.data);
                    const log = document.getElementById('log');
                    log.innerHTML = `<pre>${JSON.stringify(data, null, 2)}</pre>` + log.innerHTML;
                };

                socket.onopen = function() {
                    document.getElementById('status').innerText = 'Connected';
                };

                socket.onclose = function() {
                    document.getElementById('status').innerText = 'Disconnected';
                };
            }

            function disconnect() {
                if (socket) {
                    socket.close();
                }
            }
        </script>
    </head>
    <body>
        <h1>WebSocket Test</h1>
        <div>
            <label for="channels">Channels (comma-separated):</label>
            <input type="text" id="channels" value="system_health,user_activity" size="50">
        </div>
        <div>
            <button onclick="connect()">Connect</button>
            <button onclick="disconnect()">Disconnect</button>
            <span>Status: <span id="status">Disconnected</span></span>
        </div>
        <div id="log" style="font-family: monospace; white-space: pre;"></div>
    </body>
    </html>
    """


# =============================================================================
# Dashboard Layout Management Endpoints
# =============================================================================


def get_save_dashboard_layout_use_case() -> SaveDashboardLayoutUseCase:
    """Dependency to get SaveDashboardLayoutUseCase."""
    from app.infrastructure.user_dashboard_preferences.repository_impl import (
        UserDashboardPreferencesRepositoryImpl,
    )
    from app.infrastructure.db.unit_of_work import UnitOfWork
    from app.infrastructure.db.factory import DBSessionFactory
    from app.core.config import Settings

    settings = Settings()
    db_factory = DBSessionFactory(settings)
    unit_of_work = UnitOfWork(session_factory=db_factory.session_factory)
    repository = UserDashboardPreferencesRepositoryImpl(unit_of_work)
    return SaveDashboardLayoutUseCase(repository, unit_of_work)


def get_get_dashboard_layout_use_case() -> GetDashboardLayoutUseCase:
    """Dependency to get GetDashboardLayoutUseCase."""
    from app.infrastructure.user_dashboard_preferences.repository_impl import (
        UserDashboardPreferencesRepositoryImpl,
    )
    from app.infrastructure.db.unit_of_work import UnitOfWork
    from app.infrastructure.db.factory import DBSessionFactory
    from app.core.config import Settings

    settings = Settings()
    db_factory = DBSessionFactory(settings)
    unit_of_work = UnitOfWork(session_factory=db_factory.session_factory)
    repository = UserDashboardPreferencesRepositoryImpl(unit_of_work)
    return GetDashboardLayoutUseCase(repository, unit_of_work)


@router.get(
    "/layout",
    response_model=DashboardLayoutResponseDTO,
    summary="Get User Dashboard Layout",
    description="""Get the current user's dashboard layout preferences including section positions and visibility.

    **Available Sections:**
    - `chat` - Acuron.ai Chat Interface
    - `kpis` - Key Performance Indicators
    - `financial-summarization` - Financial Summarization
    - `provider-performance` - Provider Performance
    - `ar-ageing` - AR Ageing
    - `denial-analytics` - Denial Analytics
    - `unbilled-claims-summary` - Unbilled Claims Summary
    """,
)
async def get_dashboard_layout(
    current_user: CurrentUser = Depends(get_current_user),
    use_case: GetDashboardLayoutUseCase = Depends(get_get_dashboard_layout_use_case),
) -> DashboardLayoutResponseDTO:
    """Get dashboard layout for the current user."""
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
        logger.error(f"Error getting dashboard layout: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get dashboard layout: {str(e)}",
        )


@router.post(
    "/layout",
    response_model=SaveDashboardLayoutResponseDTO,
    status_code=status.HTTP_200_OK,
    summary="Save User Dashboard Layout",
    description="""Save the current user's dashboard layout preferences.

    This endpoint allows users to customize their dashboard by:
    - Reordering sections (via position)
    - Showing/hiding sections (via is_visible)
    - Setting section dimensions (width/height)
    - Storing additional configuration per section

    **Section IDs** (available dashboard sections):
    - `chat` - Acuron.ai Chat Interface
    - `kpis` - Key Performance Indicators
    - `financial-summarization` - Financial Summarization
    - `provider-performance` - Provider Performance
    - `ar-ageing` - AR Ageing
    - `denial-analytics` - Denial Analytics
    - `unbilled-claims-summary` - Unbilled Claims Summary
    """,
)
async def save_dashboard_layout(
    payload: SaveDashboardLayoutDTO,
    current_user: CurrentUser = Depends(get_current_user),
    use_case: SaveDashboardLayoutUseCase = Depends(get_save_dashboard_layout_use_case),
) -> SaveDashboardLayoutResponseDTO:
    """Save dashboard layout for the current user."""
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
        logger.error(f"Error saving dashboard layout: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to save dashboard layout: {str(e)}",
        )
