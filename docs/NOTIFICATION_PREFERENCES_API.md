# Notification Preferences API

## Overview

This document describes the Notification Preferences API implementation for the Application Settings section. The API allows users to configure their notification preferences, specifically enabling/disabling dashboard notifications.

## API Endpoints

### 1. Get Notification Preferences
**GET** `/api/v1/system/notification-preferences/`

**Authentication:** Required

**Response:**
```json
{
  "user_id": 1,
  "user_type": "admin",
  "send_to_dashboard": true,
  "send_to_email": null,
  "denial_trend_enabled": null,
  "cash_flow_enabled": null,
  "created_at": "2026-01-13T11:33:00Z",
  "updated_at": "2026-01-13T11:33:00Z"
}
```

### 2. Update Notification Preferences
**PUT** `/api/v1/system/notification-preferences/`

**Authentication:** Required

**Request Body:**
```json
{
  "send_to_dashboard": true
}
```

**Response:**
```json
{
  "success": true,
  "message": "Notification preferences updated successfully",
  "preferences": {
    "user_id": 1,
    "user_type": "admin",
    "send_to_dashboard": true,
    "send_to_email": null,
    "denial_trend_enabled": null,
    "cash_flow_enabled": null,
    "created_at": "2026-01-13T11:33:00Z",
    "updated_at": "2026-01-13T11:33:00Z"
  }
}
```

## Implementation Details

### Current Scope
- ✅ **Dashboard Notifications**: Fully implemented
  - When `send_to_dashboard` is enabled, notifications will be sent to the dashboard
  - Uses existing WebSocket infrastructure for real-time delivery

### Future Scope (Not Yet Implemented)
- ⏳ **Email Notifications** (`send_to_email`)
- ⏳ **Denial Trend Notifications** (`denial_trend_enabled`)
- ⏳ **Cash Flow Notifications** (`cash_flow_enabled`)

## AWS Services for Notifications

### Recommended Architecture

#### 1. **AWS SNS (Simple Notification Service)** - Primary Recommendation
**Use Case:** Pub/Sub messaging for notifications

**Benefits:**
- Scalable message delivery
- Multiple subscribers (dashboard, email, SMS, etc.)
- Dead-letter queues for failed deliveries
- Topic-based routing
- Cost-effective for high-volume notifications

**Implementation:**
```python
# Publish notification to SNS topic
sns_client.publish(
    TopicArn='arn:aws:sns:us-east-1:123456789:notifications',
    Message=json.dumps({
        'user_id': user_id,
        'notification_type': 'dashboard',
        'title': 'New Alert',
        'message': 'Your notification message'
    }),
    MessageAttributes={
        'user_id': {'DataType': 'Number', 'StringValue': str(user_id)},
        'notification_type': {'DataType': 'String', 'StringValue': 'dashboard'}
    }
)
```

**Subscribers:**
- **Dashboard**: Lambda function → WebSocket API Gateway → Frontend
- **Email**: SNS → SES (Simple Email Service)
- **SMS**: SNS → SMS (if needed)

#### 2. **AWS SQS (Simple Queue Service)** - For Reliable Processing
**Use Case:** Queue notifications for processing

**Benefits:**
- Guaranteed delivery
- Retry mechanism
- Dead-letter queues
- Long polling support

**Use When:**
- Need guaranteed delivery
- Processing notifications asynchronously
- Rate limiting/throttling

#### 3. **WebSocket API Gateway** - For Real-Time Dashboard Updates
**Use Case:** Real-time notification delivery to dashboard

**Benefits:**
- Low latency
- Bidirectional communication
- Built-in connection management
- Auto-scaling

**Current Implementation:**
- Already using WebSocket manager (`app/infrastructure/realtime/websocket_manager.py`)
- Can be enhanced with AWS API Gateway WebSocket for production

#### 4. **AWS AppSync** - Alternative for GraphQL + Real-Time
**Use Case:** GraphQL API with real-time subscriptions

**Benefits:**
- GraphQL API
- Real-time subscriptions
- Built-in authorization
- Offline support

**Use When:**
- Need GraphQL API
- Complex real-time requirements
- Multiple data sources

### Recommended Architecture Flow

```
Notification Event
    ↓
AWS SNS Topic (notifications)
    ↓
    ├─→ SQS Queue (dashboard-notifications)
    │       ↓
    │   Lambda Function
    │       ↓
    │   WebSocket API Gateway
    │       ↓
    │   Frontend Dashboard (Real-time)
    │
    ├─→ SNS → SES (email-notifications) [Future]
    │
    └─→ SNS → SMS (sms-notifications) [Future]
```

### Current Implementation (Without AWS)

**Current Stack:**
- **Database**: PostgreSQL (stores notification preferences)
- **Real-time**: WebSocket Manager (in-memory, can use Redis pub/sub)
- **Notifications**: Redis pub/sub (already implemented in `app/core/shared_services.py`)

**Enhancement Path:**
1. **Phase 1 (Current)**: Use existing WebSocket + Redis pub/sub
2. **Phase 2**: Migrate to AWS SNS for pub/sub
3. **Phase 3**: Add AWS API Gateway WebSocket for production scaling
4. **Phase 4**: Add email notifications via SNS → SES

## Database Schema

### Table: `user_notification_preferences`

```sql
CREATE TABLE user_notification_preferences (
    id BIGSERIAL PRIMARY KEY,
    user_id BIGINT NOT NULL,
    user_type VARCHAR(20) NOT NULL,
    send_to_dashboard BOOLEAN NOT NULL DEFAULT true,
    send_to_email BOOLEAN,
    denial_trend_enabled BOOLEAN,
    cash_flow_enabled BOOLEAN,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT now(),
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT now(),
    UNIQUE (user_id, user_type)
);

CREATE INDEX ix_user_notification_preferences_user_id ON user_notification_preferences(user_id);
CREATE INDEX ix_user_notification_preferences_user_type ON user_notification_preferences(user_type);
```

## Integration with Notification System

When a notification needs to be sent:

1. **Check User Preferences:**
   ```python
   preferences = await notification_preferences_repo.get_by_user(user_id, user_type)
   if preferences and preferences.send_to_dashboard:
       # Send to dashboard
   ```

2. **Send via WebSocket:**
   ```python
   await websocket_manager.broadcast(
       channel=f"user_{user_id}_notifications",
       message={
           "type": "notification",
           "title": "Alert",
           "message": "Your notification",
           "timestamp": datetime.now(timezone.utc).isoformat()
       }
   )
   ```

3. **Store in Database:**
   ```python
   await notification_repo.create(Notification(
       user_id=user_id,
       title="Alert",
       message="Your notification",
       notification_type="dashboard",
       is_read=False
   ))
   ```

## Migration

Run the migration to create the table:

```bash
uv run alembic upgrade head
```

## Testing

### Test Get Preferences
```bash
curl -X GET 'http://localhost:8000/api/v1/system/notification-preferences/' \
  -H 'Authorization: Bearer YOUR_TOKEN'
```

### Test Update Preferences
```bash
curl -X PUT 'http://localhost:8000/api/v1/system/notification-preferences/' \
  -H 'Authorization: Bearer YOUR_TOKEN' \
  -H 'Content-Type: application/json' \
  -d '{"send_to_dashboard": true}'
```

## Future Enhancements

1. **Email Notifications**: Integrate with AWS SES
2. **Denial Trend Notifications**: Implement denial trend detection and alerts
3. **Cash Flow Notifications**: Implement cash flow monitoring and alerts
4. **Notification Categories**: Support different notification types
5. **Notification Preferences per Category**: Allow users to configure preferences per notification type
