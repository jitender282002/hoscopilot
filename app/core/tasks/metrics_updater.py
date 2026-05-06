import asyncio
from typing import Optional

class MetricsUpdater:
    """Background task to update and broadcast system metrics."""
    
    def __init__(self, dashboard_controller, update_interval: int = 5):
        self.controller = dashboard_controller
        self.update_interval = update_interval
        self._task: Optional[asyncio.Task] = None
        
    async def start(self):
        """Start the metrics updater task."""
        if self._task is None or self._task.done():
            self._task = asyncio.create_task(self._run())
            
    async def stop(self):
        """Stop the metrics updater task."""
        if self._task and not self._task.done():
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass
                
    async def _run(self):
        """Main update loop."""
        while True:
            try:
                # Update and broadcast system health
                await self.controller.get_health(broadcast=True)
                
                # Update and broadcast other metrics
                await self.controller.broadcast_updates(
                    "user_activity",
                    await self.controller.user_activity_service.get_activity_summary()
                )
                
                await self.controller.broadcast_updates(
                    "integrations",
                    await self.controller.integration_service.list_integrations()
                )
                
            except Exception as e:
                print(f"Error in metrics updater: {e}")
                
            await asyncio.sleep(self.update_interval)
