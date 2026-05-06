"""Webhook event handler for sending events to external webhooks."""

from __future__ import annotations

import asyncio
import hashlib
import hmac
import json
import logging
from typing import Any, Dict, List

import aiohttp
from aiohttp import ClientTimeout, ClientError

from app.domain.shared.events import DomainEvent
from app.infrastructure.events.context import EventContext, EventResult
from app.infrastructure.events.handlers.base import ConditionalEventHandler

logger = logging.getLogger(__name__)


class WebhookEventHandler(ConditionalEventHandler):
    """Event handler that sends events to external webhooks."""

    def __init__(
        self,
        webhook_configs: List[Dict[str, Any]] | None = None,
        timeout: int = 30,
        retry_attempts: int = 3,
        retry_delay: int = 60,
        enabled: bool = True,
        **kwargs,
    ):
        super().__init__(name="WebhookEventHandler", enabled=enabled, **kwargs)
        self.webhook_configs = webhook_configs or []
        self.timeout = timeout
        self.retry_attempts = retry_attempts
        self.retry_delay = retry_delay

    async def can_handle(self, event: DomainEvent) -> bool:
        """Check if any webhooks are configured for this event type."""
        if not await super().can_handle(event):
            return False

        event_type = self._get_event_type(event)

        # Check if any webhook is configured for this event type
        for config in self.webhook_configs:
            if self._should_send_to_webhook(event_type, config):
                return True

        return False

    async def handle(self, event: DomainEvent, context: EventContext) -> EventResult:
        """Handle event by sending to configured webhooks."""
        event_type = self._get_event_type(event)
        event_data = self._get_event_data(event)

        # Prepare webhook payload
        payload = self._prepare_webhook_payload(event, event_data, context)

        # Send to all applicable webhooks
        webhook_results = []
        failed_webhooks = []

        for config in self.webhook_configs:
            if self._should_send_to_webhook(event_type, config):
                try:
                    result = await self._send_to_webhook(payload, config, context)
                    webhook_results.append(result)

                    if not result["success"]:
                        failed_webhooks.append(config["name"])

                except Exception as e:
                    logger.error(
                        f"Failed to send webhook {config.get('name', 'unknown')}: {str(e)}"
                    )
                    failed_webhooks.append(config.get("name", "unknown"))

        # Determine overall result
        if not webhook_results:
            return EventResult.success(
                handler_name=self.name,
                message="No webhooks configured for this event type",
            )

        if failed_webhooks:
            return EventResult.failure(
                handler_name=self.name,
                error=Exception(
                    f"Failed to send to webhooks: {', '.join(failed_webhooks)}"
                ),
                metadata={
                    "webhook_results": webhook_results,
                    "failed_webhooks": failed_webhooks,
                    "total_webhooks": len(webhook_results),
                },
            )

        return EventResult.success(
            handler_name=self.name,
            message=f"Event sent to {len(webhook_results)} webhook(s) successfully",
            metadata={"webhook_results": webhook_results},
        )

    def _should_send_to_webhook(self, event_type: str, config: Dict[str, Any]) -> bool:
        """Check if event should be sent to this webhook."""
        # Check event type filters
        event_types = config.get("event_types", [])
        if event_types and event_type not in event_types:
            return False

        # Check severity filters
        severities = config.get("severities", [])
        if severities:
            # This would need to be mapped from event severity
            pass

        # Check action filters
        actions = config.get("actions", [])
        if actions:
            # This would need to be mapped from event action
            pass

        return True

    def _prepare_webhook_payload(
        self, event: DomainEvent, event_data: Dict[str, Any], context: EventContext
    ) -> Dict[str, Any]:
        """Prepare webhook payload."""
        payload = {
            "event": {
                "id": context.event_id,
                "type": self._get_event_type(event),
                "occurred_at": event_data.get("occurred_at"),
                "data": {
                    "actor_admin_id": event_data.get("actor_admin_id"),
                    "actor_org_user_id": event_data.get("actor_org_user_id"),
                    "organization_id": event_data.get("organization_id"),
                    "action": event_data.get("action"),
                    "severity": event_data.get("severity"),
                    "target_type": getattr(event, "target_type", None),
                    "target_id": getattr(event, "target_id", None),
                    "old_data": getattr(event, "old_data", None),
                    "new_data": getattr(event, "new_data", None),
                },
            },
            "context": {
                "correlation_id": context.correlation_id,
                "retry_count": context.retry_count,
                "ip_address": getattr(event, "ip_address", None),
                "user_agent": getattr(event, "user_agent", None),
                "request_id": getattr(event, "request_id", None),
            },
        }

        return payload

    async def _send_to_webhook(
        self, payload: Dict[str, Any], config: Dict[str, Any], context: EventContext
    ) -> Dict[str, Any]:
        """Send payload to webhook endpoint."""
        webhook_name = config.get("name", "unnamed")
        webhook_url = config["url"]
        method = config.get("method", "POST").upper()
        headers = config.get("headers", {})
        secret = config.get("secret")

        # Add content-type if not specified
        if "Content-Type" not in headers:
            headers["Content-Type"] = "application/json"

        # Add signature if secret is provided
        if secret:
            signature = self._generate_signature(payload, secret)
            headers["X-Webhook-Signature"] = signature

        # Prepare request data
        json_payload = json.dumps(payload, default=str)

        timeout = ClientTimeout(total=self.timeout)

        async with aiohttp.ClientSession(timeout=timeout) as session:
            for attempt in range(self.retry_attempts + 1):
                try:
                    async with session.request(
                        method=method,
                        url=webhook_url,
                        data=json_payload,
                        headers=headers,
                    ) as response:
                        response_text = await response.text()

                        if response.status >= 200 and response.status < 300:
                            logger.info(
                                f"Webhook {webhook_name} sent successfully "
                                f"(status: {response.status}, attempt: {attempt + 1})"
                            )
                            return {
                                "webhook_name": webhook_name,
                                "success": True,
                                "status_code": response.status,
                                "response": response_text,
                                "attempt": attempt + 1,
                            }
                        else:
                            error_msg = f"HTTP {response.status}: {response_text}"
                            logger.warning(
                                f"Webhook {webhook_name} failed: {error_msg} "
                                f"(attempt: {attempt + 1})"
                            )

                            if attempt < self.retry_attempts:
                                await asyncio.sleep(self.retry_delay)
                                continue
                            else:
                                return {
                                    "webhook_name": webhook_name,
                                    "success": False,
                                    "error": error_msg,
                                    "status_code": response.status,
                                    "response": response_text,
                                    "attempt": attempt + 1,
                                }

                except ClientError as e:
                    error_msg = f"Client error: {str(e)}"
                    logger.warning(
                        f"Webhook {webhook_name} failed: {error_msg} "
                        f"(attempt: {attempt + 1})"
                    )

                    if attempt < self.retry_attempts:
                        await asyncio.sleep(self.retry_delay)
                        continue
                    else:
                        return {
                            "webhook_name": webhook_name,
                            "success": False,
                            "error": error_msg,
                            "attempt": attempt + 1,
                        }

                except Exception as e:
                    error_msg = f"Unexpected error: {str(e)}"
                    logger.error(f"Webhook {webhook_name} failed: {error_msg}")
                    return {
                        "webhook_name": webhook_name,
                        "success": False,
                        "error": error_msg,
                        "attempt": attempt + 1,
                    }

    def _generate_signature(self, payload: Dict[str, Any], secret: str) -> str:
        """Generate HMAC signature for webhook payload."""
        payload_str = json.dumps(payload, sort_keys=True, separators=(",", ":"))
        signature = hmac.new(
            secret.encode("utf-8"), payload_str.encode("utf-8"), hashlib.sha256
        ).hexdigest()

        return f"sha256={signature}"
