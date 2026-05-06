#!/usr/bin/env python3
"""
Demo script showing expanded Event Publisher capabilities.

This script demonstrates:
1. Multiple event handlers
2. Webhook integration
3. Metrics collection
4. Configuration options
5. Custom handler registration
"""

import asyncio
import json
import os
from datetime import datetime, timezone


# Mock dependencies for demo
class MockSession:
    """Mock database session for demo."""

    async def add(self, obj):
        print(f"📝 Adding to database: {obj.__class__.__name__}")

    async def flush(self):
        print(" Flushing database session")


class MockAuditLogger:
    """Mock audit logger for demo."""

    async def persist(self, session, events):
        for event in events:
            print(f"🔍 Audit log: {event.__class__.__name__}")


class MockEmailService:
    """Mock email service for demo."""

    async def send_notification(self, notification_type, data):
        print(f"📧 Email notification: {notification_type} - {data['event_type']}")


# Mock event classes for demo
class DomainAuditEvent:
    """Mock audit event."""

    def __init__(self, action: str, severity: str = "info"):
        self.action = action
        self.severity = severity
        self.occurred_at = datetime.now(timezone.utc)
        self.actor_admin_id = 1
        self.actor_org_user_id = None
        self.organization_id = 123
        self.target_type = "User"
        self.target_id = "user-123"
        self.ip_address = "192.168.1.1"
        self.user_agent = "Demo-Agent/1.0"


class OrgUserLoginFailed(DomainAuditEvent):
    """Mock failed login event."""

    def __init__(self):
        super().__init__("login_failed", "warning")


class OrgUserCreated(DomainAuditEvent):
    """Mock user creation event."""

    def __init__(self):
        super().__init__("user_created", "info")


class OrgUserPasswordChanged(DomainAuditEvent):
    """Mock password change event."""

    def __init__(self):
        super().__init__("password_changed", "warning")


async def demo_basic_event_publishing():
    """Demo basic event publishing with multiple handlers."""
    print("\n🚀 Demo 1: Basic Event Publishing")
    print("=" * 50)

    from app.infrastructure.events.event_publisher import EventPublisher
    from app.infrastructure.events.config import EventPublisherConfig

    # Create event publisher with demo configuration
    config = EventPublisherConfig(
        enabled=True,
        concurrent_handlers=True,
        audit={"enabled": True},
        notification=EventPublisherConfig.NotificationConfig(
            enabled=True, severities=["warning", "error", "critical"]
        ),
        metrics=EventPublisherConfig.MetricsConfig(enabled=True),
        webhooks=[],
    )

    # Create publisher with mock dependencies
    audit_logger = MockAuditLogger()
    email_service = MockEmailService()

    publisher = EventPublisher(
        audit_logger=audit_logger, config=config, notification_service=email_service
    )

    # Publish different types of events
    events = [OrgUserLoginFailed(), OrgUserCreated(), OrgUserPasswordChanged()]

    session = MockSession()

    for i, event in enumerate(events, 1):
        print(f"\n📤 Publishing event {i}: {event.__class__.__name__}")
        result = await publisher.publish(event, session, f"demo-correlation-{i}")

        print(f"✅ Result: {result['message']}")
        print(
            f"📊 Handlers: {result['successful_handlers']}/{result['handlers_processed']} successful"
        )
        print(f"⏱️  Time: {result['processing_time_ms']:.2f}ms")

    # Show metrics
    print("\n📈 Final Metrics:")
    metrics = publisher.get_metrics()
    if metrics:
        print(f"   Events processed: {metrics['events_processed']}")
        print(f"   Success rate: {metrics['success_rate']:.2%}")
        print(f"   Avg time: {metrics['avg_processing_time_ms']:.2f}ms")
        print(f"   Events/sec: {metrics['events_per_second']:.2f}")


async def demo_webhook_integration():
    """Demo webhook integration with signature verification."""
    print("\n🚀 Demo 2: Webhook Integration")
    print("=" * 50)

    from app.infrastructure.events.event_publisher import EventPublisher
    from app.infrastructure.events.config import EventPublisherConfig, WebhookConfig

    # Configure webhooks
    webhook_configs = [
        WebhookConfig(
            name="security-webhook",
            url="https://httpbin.org/post",  # Test endpoint
            method="POST",
            secret="demo-secret-key",
            headers={"X-Source": "acuron-events"},
            event_types=["OrgUserLoginFailed", "OrgUserPasswordChanged"],
            severities=["warning", "error", "critical"],
        ),
        WebhookConfig(
            name="analytics-webhook",
            url="https://httpbin.org/post",  # Test endpoint
            method="POST",
            headers={"Content-Type": "application/json"},
            event_types=["OrgUserCreated"],
        ),
    ]

    config = EventPublisherConfig(
        enabled=True,
        audit={"enabled": True},
        notification=EventPublisherConfig.NotificationConfig(enabled=False),
        metrics=EventPublisherConfig.MetricsConfig(enabled=True),
        webhooks=webhook_configs,
    )

    publisher = EventPublisher(audit_logger=MockAuditLogger(), config=config)

    # Publish events that trigger webhooks
    events = [
        OrgUserLoginFailed(),  # Triggers security webhook
        OrgUserCreated(),  # Triggers analytics webhook
        OrgUserPasswordChanged(),  # Triggers security webhook
    ]

    session = MockSession()

    for i, event in enumerate(events, 1):
        print(f"\n📤 Publishing event {i}: {event.__class__.__name__}")
        result = await publisher.publish(event, session, f"webhook-demo-{i}")

        print(f"✅ Result: {result['message']}")
        print(
            f"📊 Handlers: {result['successful_handlers']}/{result['handlers_processed']} successful"
        )

        if result["has_failures"]:
            print(f"❌ Failures: {result['failed_handlers']}")

    print("\n📈 Webhook Metrics:")
    metrics = publisher.get_metrics()
    if metrics and "handler_stats" in metrics:
        webhook_stats = metrics["handler_stats"].get("WebhookEventHandler", {})
        if webhook_stats:
            print(f"   Total webhook calls: {webhook_stats.get('total_processed', 0)}")
            print(f"   Success rate: {webhook_stats.get('success_rate', 0):.2%}")


async def demo_custom_handler():
    """Demo custom event handler registration."""
    print("\n🚀 Demo 3: Custom Event Handler")
    print("=" * 50)

    from app.infrastructure.events.event_publisher import EventPublisher
    from app.infrastructure.events.config import EventPublisherConfig
    from app.infrastructure.events.handlers.base import BaseEventHandler
    from app.infrastructure.events.context import EventContext, EventResult

    class SlackEventHandler(BaseEventHandler):
        """Custom handler that sends events to Slack."""

        def __init__(self, webhook_url: str):
            super().__init__(name="SlackEventHandler")
            self.webhook_url = webhook_url

        async def can_handle(self, event):
            # Only handle security-related events
            return (
                "Failed" in event.__class__.__name__
                or "Password" in event.__class__.__name__
            )

        async def handle(self, event, context: EventContext) -> EventResult:
            # Simulate sending to Slack
            message = f"🚨 Security Event: {event.__class__.__name__} - {event.action}"
            print(f"📱 Slack: {message}")

            return EventResult.success(
                handler_name=self.name, message="Event sent to Slack successfully"
            )

    # Create publisher
    config = EventPublisherConfig(
        enabled=True,
        audit={"enabled": True},
        notification=EventPublisherConfig.NotificationConfig(enabled=False),
        metrics=EventPublisherConfig.MetricsConfig(enabled=True),
    )

    publisher = EventPublisher(audit_logger=MockAuditLogger(), config=config)

    # Add custom handler
    slack_handler = SlackEventHandler("https://hooks.slack.com/demo")
    publisher.add_custom_handler(slack_handler)

    print(f"📋 Registered handlers: {publisher.get_handler_info()['handler_names']}")

    # Publish events
    events = [OrgUserLoginFailed(), OrgUserCreated()]
    session = MockSession()

    for i, event in enumerate(events, 1):
        print(f"\n📤 Publishing event {i}: {event.__class__.__name__}")
        result = await publisher.publish(event, session, f"custom-demo-{i}")

        print(f"✅ Result: {result['message']}")
        print(f"📊 Handlers processed: {result['handlers_processed']}")

    # Remove custom handler
    publisher.remove_handler("SlackEventHandler")
    print(
        f"\n📋 Handlers after removal: {publisher.get_handler_info()['handler_names']}"
    )


async def demo_configuration_options():
    """Demo different configuration options."""
    print("\n🚀 Demo 4: Configuration Options")
    print("=" * 50)

    from app.infrastructure.events.config import EventPublisherConfig

    # Show default configuration
    default_config = EventPublisherConfig()
    print("📋 Default Configuration:")
    print(json.dumps(default_config.to_dict(), indent=2))

    # Show environment-based configuration
    print("\n🌍 Environment Variables Configuration:")
    env_vars = {
        "EVENT_PUBLISHER_ENABLED": "true",
        "EVENT_PUBLISHER_CONCURRENT": "true",
        "EVENT_NOTIFICATION_ENABLED": "true",
        "EVENT_NOTIFICATION_MIN_SEVERITY": "warning",
        "EVENT_METRICS_ENABLED": "true",
        "EVENT_WEBHOOKS": json.dumps(
            [
                {
                    "name": "demo-webhook",
                    "url": "https://httpbin.org/post",
                    "event_types": ["OrgUserLoginFailed"],
                    "enabled": True,
                }
            ]
        ),
    }

    # Temporarily set environment variables
    original_env = {}
    for key, value in env_vars.items():
        original_env[key] = os.environ.get(key)
        os.environ[key] = value

    try:
        env_config = EventPublisherConfig.from_env()
        print("📋 Environment Configuration:")
        print(json.dumps(env_config.to_dict(), indent=2))
    finally:
        # Restore original environment
        for key, original_value in original_env.items():
            if original_value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = original_value


async def main():
    """Run all demos."""
    print("🎯 Expanded Event Publisher Demo")
    print("=" * 60)
    print("This demo shows the new capabilities of the expanded Event Publisher:")
    print("• Multiple event handlers (audit, notification, webhook, metrics)")
    print("• Concurrent event processing")
    print("• Webhook integration with signature verification")
    print("• Comprehensive metrics and monitoring")
    print("• Flexible configuration options")
    print("• Custom handler registration")

    await demo_basic_event_publishing()
    await demo_webhook_integration()
    await demo_custom_handler()
    await demo_configuration_options()

    print("\n🎉 Demo completed!")
    print("📚 For more information, see: .windsurf/docs/event_publisher_expansion.md")


if __name__ == "__main__":
    asyncio.run(main())
