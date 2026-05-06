# Acuron Backend API

<div align="center">
  <img src="./docs/assets/acuron-logo.png" alt="Acuron Logo" width="200"/>
  
  [![License](https://img.shields.io/badge/License-Proprietary-blue.svg)](LICENSE)
  [![Python](https://img.shields.io/badge/python-3.12+-blue.svg)](https://www.python.org/downloads/)
  [![FastAPI](https://img.shields.io/badge/FastAPI-0.109.0-009688.svg?logo=fastapi)](https://fastapi.tiangolo.com/)
  [![Code Style](https://img.shields.io/badge/code%20style-black-000000.svg)](https://github.com/psf/black)
  [![Ruff](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/charliermarsh/ruff/main/assets/badge/v2.json)](https://github.com/astral-sh/ruff)
  [![Test Coverage](https://codecov.io/gh/your-org/acuron-be/branch/main/graph/badge.svg)](https://codecov.io/gh/your-org/acuron-be)
  [![Docker Pulls](https://img.shields.io/docker/pulls/acuron/backend)](https://hub.docker.com/r/acuron/backend)
</div>

## Overview

Acuron Backend is a high-performance, scalable API platform built with FastAPI, designed to power enterprise-grade AI-driven workflows with multi-tenant SaaS architecture. The system provides robust organization management, comprehensive audit logging, and enterprise-grade security features.

**Key Highlights:**
- 🏗️ **Clean Architecture** with strict separation of concerns
- 🏢 **Multi-tenant** design with data isolation
- 🔒 **Zero-trust** security model with JWT and OAuth2
- 📊 **Comprehensive** monitoring and observability
- 🚀 **High-performance** async implementation
- 🔄 **Event-driven** architecture with audit trail

## 🚀 Key Features

### **Architecture**

| Feature | Description |
|---------|-------------|
| **Clean Architecture** | Strict layer separation: Domain → Application → Infrastructure → Presentation |
| **Domain-Driven Design** | Entities, Value Objects, Aggregates, Domain Services, Repository Interfaces |
| **Multi-Tenant** | Organization-based data isolation with tenant context management |
| **Async-First** | Full async/await implementation with proper async database operations |
| **Event-Driven** | Domain events with publish/subscribe patterns and audit trail |
| **Dependency Injection** | Type-safe DI with constructor injection and interface-based abstractions |
| **CQRS** | Command Query Responsibility Segregation for complex operations |
| **Modular Design** | Feature-based modules with clear boundaries |
| **API Versioning** | Semantic versioning with backward compatibility |

## 🔍 Observability with OpenTelemetry

Acuron Backend leverages OpenTelemetry for comprehensive distributed tracing and observability. The configuration is fully environment-driven with sensible defaults.

### **Environment Variables**

| Variable | Description | Default | Required |
|----------|-------------|---------|----------|
| `TRACING_ENABLED` | Enable/disable distributed tracing | `true` | No |
| `TRACING_EXPORTER_TYPE` | Tracing exporter type (`console`, `jaeger`, `otlp`) | `console` | No |
| `OTEL_SERVICE_NAME` | Service name for distributed tracing | `acuron-be` | No |
| `OTEL_SERVICE_VERSION` | Service version for distributed tracing | `1.0.0` | No |
| `OTEL_RECEIVER_OTLP_GRPC_ENDPOINT` | gRPC endpoint for receiving OTLP data | `0.0.0.0:4317` | No |
| `OTEL_RECEIVER_OTLP_HTTP_ENDPOINT` | HTTP endpoint for receiving OTLP data | `0.0.0.0:4318` | No |
| `TRACING_JAEGER_ENDPOINT` | Jaeger collector endpoint | `http://localhost:14268/api/traces` | If using Jaeger |
| `TRACING_OTLP_ENDPOINT` | OTLP collector endpoint | `http://localhost:4317` | If using OTLP |
| `TRACING_SAMPLE_RATE` | Trace sampling rate (0.0 to 1.0) | `1.0` | No |
| `TRACING_INCLUDE_PAYLOADS` | Include request/response payloads in traces | `false` | No |
| `TRACING_INCLUDE_HEADERS` | Include HTTP headers in traces | `false` | No |

### **Available Exporters**

1. **Console Exporter** (default)
   - Outputs traces to the console (for development)
   - Set `TRACING_EXPORTER_TYPE=console`

2. **Jaeger Exporter**
   - Sends traces to a Jaeger instance
   - Requires `TRACING_JAEGER_ENDPOINT`
   - Set `TRACING_EXPORTER_TYPE=jaeger`

3. **OTLP Exporter**
   - Sends traces to any OTLP-compatible backend
   - Requires `TRACING_OTLP_ENDPOINT`
   - Set `TRACING_EXPORTER_TYPE=otlp`

### **Monitoring Endpoints**

- `GET /tracing/health` - Check tracing service health
- `GET /tracing/metrics` - Get tracing metrics and configuration

### **Security**

| Feature | Description |
|---------|-------------|
| **Authentication** | JWT with RS256/RS384/RS512 algorithms, private/public key pairs |
| **Authorization** | Role-based access control (RBAC) with granular permissions |
| **Data Protection** | SecretStr for sensitive data, TLS 1.3 for transport |
| **Password Security** | Configurable hashing algorithms (default: RS256) |
| **Rate Limiting** | Redis-based distributed rate limiting |
| **CORS** | Configurable CORS policies with allowed origins |
| **Security Headers** | HSTS, CSP, XSS Protection, secure cookies |
| **Audit Logging** | Immutable audit trail of all security events |

### **Organization Management**

- **Org User Management** - Complete CRUD operations for organization members
- **Role-Based Access Control** - Granular permissions and role management
- **Invitation System** - Email-based user invitations with token verification
- **Password Management** - Self-service password change and reset flows
- **User Status Management** - Activate/deactivate users with audit trail

### **Enterprise Capabilities**

| Feature | Description |
|---------|-------------|
| **Multi-tenancy** | Isolated tenant data with shared infrastructure |
| **Audit & Compliance** | Comprehensive audit trail with SIEM integration |
| **Observability** | Distributed tracing, metrics, and structured logging |
| **High Availability** | Stateless design with horizontal scaling |
| **Disaster Recovery** | Point-in-time recovery and backup strategies |
| **CI/CD** | GitOps workflow with automated testing and deployment |
| **Infrastructure as Code** | Terraform and Kubernetes manifests |
| **Documentation** | API docs, architecture decisions, and runbooks |

### **Development & Operations**

- **Docker Support** - Complete containerization with PostgreSQL and Redis
- **Database Migrations** - Alembic for schema management
- **Code Quality** - Ruff, Black, MyPy with pre-commit hooks
- **Testing Framework** - Pytest with async support and comprehensive coverage
- **CI/CD Ready** - GitLab CI configuration and deployment scripts

## 🚀 Getting Started

### Prerequisites

#### Core Dependencies

| Dependency | Version | Installation |
|------------|---------|--------------|
| Docker | 20.10+ | [Install Guide](https://docs.docker.com/get-docker/) |
| Docker Compose | 2.0+ | [Install Guide](https://docs.docker.com/compose/install/) |
| Git | 2.30+ | [Download](https://git-scm.com/downloads) |

#### Development Tools (Optional)

| Tool | Purpose | Installation |
|------|---------|--------------|
| Python | 3.12+ | [Download](https://www.python.org/downloads/) |
| PostgreSQL | 15+ | [Download](https://www.postgresql.org/download/) |
| Redis | 7.0+ | [Download](https://redis.io/download) |
| uv | Modern Python package manager | `curl -sSf https://astral.sh/uv/install.sh | sh` |

#### Environment Requirements

- **Disk Space**: Minimum 2GB free
- **Memory**: 8GB+ recommended
- **CPU**: 2+ cores recommended

## 🛠️ Installation

### 1. Clone the Repository

```bash
# Clone with SSH (recommended)
git clone git@github.com:your-org/acuron-be.git
cd acuron-be

# Or with HTTPS
git clone https://github.com/your-org/acuron-be.git
cd acuron-be
```

### 2. Environment Setup

Create and configure your environment:

```bash
# Copy example environment file
cp .env.example .env

# Generate secure secrets
openssl rand -hex 32 | xargs -I {} sed -i '' 's/SECRET_KEY=.*/SECRET_KEY={}/' .env
openssl rand -hex 32 | xargs -I {} sed -i '' 's/JWT_SECRET_KEY=.*/JWT_SECRET_KEY={}/' .env
```

#### Key Environment Variables

| Variable | Description | Required | Default |
|----------|-------------|----------|---------|
| `ENV` | Runtime environment (development/staging/production) | Yes | `development` |
| `DEBUG` | Enable debug mode | No | `false` |
| `PROJECT_NAME` | Application name | No | `acuron.ai API's` |
| `VERSION` | API version | No | `1.0.0` |
| `SECRET_KEY` | Application secret key | Yes | - |
| **Database** |||||
| `POSTGRES_HOST` | PostgreSQL host | No | `localhost` |
| `POSTGRES_PORT` | PostgreSQL port | No | `5432` |
| `POSTGRES_DB` | PostgreSQL database name | No | `acuron_db` |
| `POSTGRES_USER` | PostgreSQL username | No | `postgres` |
| `POSTGRES_PASSWORD` | PostgreSQL password | Yes | - |
| `DATABASE_URL` | PostgreSQL connection URL (computed) | No | Computed from above |
| **Redis** |||||
| `REDIS_HOST` | Redis server host | No | `localhost` |
| `REDIS_PORT` | Redis server port | No | `6379` |
| `REDIS_DB` | Redis database number | No | `0` |
| `REDIS_PASSWORD` | Redis password | No | - |
| `REDIS_URL` | Redis connection URL (computed) | No | Computed from above |
| **JWT Configuration** |||||
| `JWT_ALGORITHM` | JWT signing algorithm | No | `RS256` |
| `JWT_PRIVATE_KEY_PATH` | Path to JWT private key | No | `keys/jwt_private_key.pem` |
| `JWT_PUBLIC_KEY_PATH` | Path to JWT public key | No | `keys/jwt_public_key.pem` |
| `JWT_SECRET_KEY` | Fallback secret key for HS* algorithms | No | - |
| **OpenTelemetry Tracing** |||||
| `TRACING_ENABLED` | Enable OpenTelemetry distributed tracing | No | `false` |
| `TRACING_SERVICE_NAME` | Service name for distributed tracing | No | `acuron-api` |
| `TRACING_SERVICE_VERSION` | Service version for distributed tracing | No | `1.0.0` |
| `TRACING_EXPORTER_TYPE` | Tracing exporter type (console, jaeger, otlp) | No | `console` |
| `TRACING_JAEGER_ENDPOINT` | Jaeger collector endpoint | No | - |
| `TRACING_OTLP_ENDPOINT` | OTLP/gRPC endpoint | No | - |
| `TRACING_OTLP_HEADERS` | Headers for OTLP exporter | No | - |
| `TRACING_SAMPLE_RATE` | Sampling rate for traces (0.0-1.0) | No | `1.0` |
| `TRACING_INCLUDE_PAYLOADS` | Include request/response payloads in traces | No | `false` |
| `TRACING_INCLUDE_HEADERS` | Include request/response headers in traces | No | `false` |
| `TRACING_BATCH_SIZE` | Maximum number of spans to batch before export | No | `512` |
| `TRACING_MAX_EXPORT_BATCH_SIZE` | Maximum number of spans to export in a single batch | No | `512` |
| `TRACING_EXPORT_TIMEOUT_MILLIS` | Maximum time in milliseconds to wait for export to complete | No | `30000` |
| **Logging** |||||
| `LOG_LEVEL` | Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL) | No | `INFO` |
| `LOG_DIR` | Directory to store log files | No | - |
| `LOG_MAX_SIZE_MB` | Maximum size of log files before rotation | No | `100` |
| `LOG_RETENTION_DAYS` | Number of days to keep log files | No | `30` |
| `LOGGING_INCLUDE_PAYLOAD` | Include request/response payloads in logs | No | `false` |

### 3. Docker Setup (Recommended)

#### Start Development Environment

```bash
# Build and start all services
docker-compose up -d

# View logs
docker-compose logs -f

# Run database migrations
docker-compose exec api uv run alembic upgrade head

# Create initial admin user
docker-compose exec api uv run python -m app.bootstrap.cli create-superadmin
```

#### Production Deployment

For production deployments, use the production compose file:

```bash
docker-compose -f docker-compose.yml -f docker-compose.prod.yml up -d
```

### 4. Local Development (Alternative)

#### Install Dependencies

```bash
# Install uv (recommended)
curl -sSf https://astral.sh/uv/install.sh | sh

# Install project dependencies
uv sync

# Install development dependencies
uv sync --dev
```

#### Database Setup

```bash
# Create and migrate database
uv run alembic upgrade head

# Seed initial data
uv run python -m app.bootstrap.seed
```

#### Run Development Server

```bash
uv run uvicorn app.main:app \
  --host 0.0.0.0 \
  --port 8000 \
  --reload \
  --reload-dir app \
  --reload-exclude "*.pyc" \
  --log-level info
```

### 3. Docker Setup (Recommended)

#### Start the Application

```bash
# Build and start all services
docker-compose up -d

# View logs
docker-compose logs -f application

# Check service status
docker-compose ps
```

#### Stop the Application

```bash
# Stop all services
docker-compose down

# Stop and remove volumes ( This will delete all data)
docker-compose down -v
```

### 4. Local Development Setup (Alternative)

If you prefer to run locally without Docker:

#### Install Dependencies

```bash
# Install uv (recommended package manager)
pip install uv

# Install project dependencies
uv sync
```

#### Database Setup

1. Start PostgreSQL locally
2. Create a database named `acuron_db`
3. Update `DATABASE_URL` in `.env` to point to your local database
4. Run migrations:

```bash
uv run alembic upgrade head
```

#### Start the Application

```bash
uv run uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

## 🔐 First-Time Setup

### Creating Admin User

1. **Using Docker**:
   ```bash
   docker-compose exec api uv run python -m app.bootstrap.cli create-superadmin
   ```

2. **Locally**:
   ```bash
   # Enable admin creation
   export ALLOW_SUPERADMIN_CREATION=true
   
   # Create superadmin
   uv run python -m app.bootstrap.cli create-superadmin
   
   # Disable after creation
   unset ALLOW_SUPERADMIN_CREATION
   ```

### Verifying Installation

1. Access the API documentation:
   - Development: http://localhost:8000/docs
   - Production: https://api.yourdomain.com/docs

2. Run health check:
   ```bash
   curl http://localhost:8000/health
   ```

3. Check service status:
   ```bash
   docker-compose ps
   ```

## 📚 API Documentation

### Base URLs

| Environment | URL | Authentication |
|-------------|-----|----------------|
| Development | `http://localhost:8000/api` | Basic Auth / JWT |
| Staging | `https://staging-api.acuron.ai/api` | JWT |
| Production | `https://api.acuron.ai/api` | JWT |

### Authentication

#### 1. Get Access Token

```http
POST /api/v1/auth/token
Content-Type: application/x-www-form-urlencoded

username=admin&password=your_secure_password
```

#### 2. Using the Access Token

Include the token in the `Authorization` header:

```http
GET /api/v1/users/me
Authorization: Bearer your.jwt.token.here
```

### Rate Limiting

- **Rate Limit**: 100 requests per minute per IP
- **Authentication Endpoints**: 5 requests per minute per IP
- **Headers**:
  - `X-RateLimit-Limit`: Maximum requests allowed
  - `X-RateLimit-Remaining`: Remaining requests
  - `X-RateLimit-Reset`: Time when limit resets (UTC timestamp)

### Error Responses

| Status Code | Error Code | Description |
|-------------|------------|-------------|
| 400 | `validation_error` | Request validation failed |
| 401 | `unauthorized` | Invalid or missing authentication |
| 403 | `forbidden` | Insufficient permissions |
| 404 | `not_found` | Resource not found |
| 429 | `rate_limit_exceeded` | Too many requests |
| 500 | `internal_server_error` | Server error |

### Example: Create User

```http
POST /api/v1/users
Content-Type: application/json
Authorization: Bearer your.jwt.token.here

{
  "email": "user@example.com",
  "full_name": "John Doe",
  "password": "SecurePass123!",
  "role": "user"
}
```

Response (201 Created):

```json
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "email": "user@example.com",
  "full_name": "John Doe",
  "role": "user",
  "is_active": true,
  "created_at": "2025-01-01T00:00:00Z",
  "updated_at": "2025-01-01T00:00:00Z"
}
```
    "confirm_password": "newpassword123"
}
```

#### Organization Users Authentication

```http
POST /api/v1/org-users/auth/login
Content-Type: application/json

{
    "email": "user@organization.com",
    "password": "securepassword123"
}
```

```http
POST /api/v1/org-users/auth/change-password
Authorization: Bearer <jwt_token>
Content-Type: application/json

{
    "current_password": "oldpassword123",
    "new_password": "NewSecurePassword123",
    "confirm_password": "NewSecurePassword123"
}
```

```http
POST /api/v1/org-users/auth/logout
Authorization: Bearer <jwt_token>
```

### ** Organization Management**

#### User Management

```http
GET /api/v1/org-users?page=1&limit=20&organization_id=123
Authorization: Bearer <jwt_token>

POST /api/v1/org-users/
Authorization: Bearer <jwt_token>
Content-Type: application/json

{
    "first_name": "John",
    "last_name": "Doe",
    "email": "john.doe@company.com",
    "username": "johndoe",
    "password": "SecurePass123",
    "role": "USER",
    "permissions": ["LLM", "ANALYTICS"],
    "organization_id": 123
}
```

#### User Status Management

```http
POST /api/v1/org-users/{user_id}/activate
Authorization: Bearer <jwt_token>
Content-Type: application/json

{
    "reason": "User verified and approved"
}

POST /api/v1/org-users/{user_id}/deactivate
Authorization: Bearer <jwt_token>
Content-Type: application/json

{
    "reason": "User request deactivation"
}
```

#### Invitation System

```http
POST /api/v1/org-users/invite
Authorization: Bearer <jwt_token>
Content-Type: application/json

{
    "email": "newuser@company.com",
    "role": "USER",
    "permissions": ["LLM"],
    "message": "Welcome to our team!",
    "expires_in_hours": 48
}

POST /api/v1/org-users/invite/verify
Content-Type: application/json

{
    "token": "invitation-token-here"
}

POST /api/v1/org-users/invite/accept
Content-Type: application/json

{
    "token": "invitation-token-here",
    "first_name": "Jane",
    "last_name": "Smith",
    "username": "janesmith",
    "password": "SecurePass123",
    "confirm_password": "SecurePass123"
}
```

#### Password Reset

```http
POST /api/v1/org-users/request-password-reset
Content-Type: application/json

{
    "email": "user@organization.com"
}

POST /api/v1/org-users/reset-password
Content-Type: application/json

{
    "token": "reset-token-here",
    "new_password": "NewSecurePassword123",
    "confirm_password": "NewSecurePassword123"
}
```

### **🔧 Admin User Management**

```http
GET /api/v1/admin-users?page=1&limit=20&role=ADMIN
Authorization: Bearer <jwt_token>

POST /api/v1/admin-users
Authorization: Bearer <jwt_token>
Content-Type: application/json

{
    "name": "John Admin",
    "email": "admin@example.com",
    "username": "admin",
    "password": "securepassword123",
    "role": "ADMIN"
}

PUT /api/v1/admin-users/{admin_id}
Authorization: Bearer <jwt_token>
Content-Type: application/json

{
    "name": "Updated Name",
    "email": "newemail@example.com"
}
```

### **📊 Audit & Monitoring**

```http
GET /api/v1/audit-logs?severity=warning&limit=50
Authorization: Bearer <jwt_token>

GET /api/v1/audit-logs/stats?days=7
Authorization: Bearer <jwt_token>
```

### **🏥 System Health**

```http
GET /health
GET /live
GET /ready
GET /api/health
```

## 🔧 Configuration

### Environment Variables

| Variable                          | Description                          | Default           | Required |
|-----------------------------------|--------------------------------------|-------------------|----------|
| **Database Configuration**        |                                      |                   |          |
| `DATABASE_URL`                    | PostgreSQL connection string         | -                 | Yes      |
| `POSTGRES_DB`                     | Database name                        | `acuron_db`       | No       |
| `POSTGRES_USER`                   | Database username                    | `acuron_user`     | No       |
| `POSTGRES_PASSWORD`               | Database password                    | `acuron_password` | No       |
| **Redis Configuration**           |                                      |                   |          |
| `REDIS_HOST`                      | Redis server host                    | `redis`           | No       |
| `REDIS_PORT`                      | Redis server port                    | `6379`            | No       |
| `REDIS_PASSWORD`                  | Redis password                       | -                 | No       |
| **Application Configuration**     |                                      |                   |          |
| `ENV`                             | Environment (development/production) | development       | No       |
| `DEBUG`                           | Debug mode flag                      | `false`           | No       |
| `API_PORT`                        | API server port                      | `8000`            | No       |
| **JWT Configuration**             |                                      |                   |          |
| `JWT_SECRET_KEY`                  | Secret key for JWT signing           | -                 | Yes      |
| `JWT_ALGORITHM`                   | JWT signing algorithm                | `HS256`           | No       |
| `JWT_ACCESS_TOKEN_EXPIRE_SECONDS` | Token expiration time                | `86400`           | No       |
| **Security Configuration**        |                                      |                   |          |
| `ENABLE_HYBRID_AUTH`              | Enable hybrid auth (cookies + JWT)   | `false`           | No       |
| `ENABLE_CSRF_PROTECTION`          | Enable CSRF protection               | `false`           | No       |
| **Audit Configuration**           |                                      |                   |          |
| `AUDIT_LOG_RETENTION_DAYS`        | Audit log retention period           | `365`             | No       |
| `ALERT_EMAIL`                     | Email for audit alerts               | -                 | No       |
| **Vector Database**               |                                      |                   |          |
| `QDRANT_HOST`                     | Qdrant server host                   | `qdrant`          | No       |
| `QDRANT_PORT`                     | Qdrant server port                   | `6333`            | No       |
| `QDRANT_API_KEY`                  | Qdrant API key                       | -                 | No       |
| **Superadmin Creation**           |                                      |                   |          |
| `ALLOW_SUPERADMIN_CREATION`       | Allow superadmin creation            | `false`           | No       |

### Database Configuration

The application uses PostgreSQL with the following default settings:

- **Database:** `acuron_db`
- **Username:** `acuron_user`
- **Password:** `acuron_password`
- **Port:** `5432` (Docker) / `5432` (Local)

### Redis Configuration

Redis is used for caching and session management:

- **Host:** `redis` (Docker) / `localhost` (Local)
- **Port:** `6379`
- **Password:** Optional (configured via `REDIS_PASSWORD`)

### Vector Database

Qdrant is used for AI workflow vector storage:

- **Host:** `qdrant` (Docker) / `localhost` (Local)
- **Port:** `6333`
- **API Key:** Optional (configured via `QDRANT_API_KEY`)

## 🐳 Docker Services

### Services Overview

| Service    | Image              | Port      | Description         |
|------------|--------------------|-----------|---------------------|
| `postgres` | postgres:15-alpine | 5432:5432 | PostgreSQL database |
| `app`      | acuron-be-app      | 8000:8000 | FastAPI application |

### Database Access

Connect to the PostgreSQL database:

```bash
# Using psql
psql -h localhost -p 5432 -U acuron_user -d acuron_db

# Connection string
postgresql+psycopg://acuron_user:acuron_password@localhost:5432/acuron_db
```

## 🧪 Testing the API

### 1. Health Check

```bash
curl -X GET "http://localhost:8000/health"
```

### 2. Create an Admin User

```bash
curl -X POST "http://localhost:8000/api/v1/admin-users" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Admin User",
    "email": "admin@acuron.com",
    "username": "admin_user",
    "password": "admin123456",
    "role": "ADMIN"
  }'
```

### 3. Login and Get Token

```bash
curl -X POST "http://localhost:8000/api/v1/admin-users/auth/login" \
  -H "Content-Type: application/json" \
  -d '{
    "username": "admin_user",
    "password": "admin123456"
  }'
```

### 4. List Admin Users (Authenticated)

```bash
# Replace <JWT_TOKEN> with the token from login response
curl -X GET "http://localhost:8000/api/v1/admin-users?page=1&limit=10" \
  -H "Authorization: Bearer <JWT_TOKEN>"
```

### 5. Change Password (Authenticated)

```bash
curl -X PATCH "http://localhost:8000/api/v1/admin-users/{admin_id}/change-password" \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <JWT_TOKEN>" \
  -d '{
    "current_password": "admin123456",
    "new_password": "newpassword123",
    "confirm_password": "newpassword123"
  }'
```

## 📁 Project Structure

```
acuron-be/
├── app/
│   ├── __init__.py
│   ├── main.py                           # FastAPI entry point
│   ├── bootstrap/                        # Bootstrap Layer
│   │   ├── app.py                        # App factory
│   │   ├── application.py                # Main DI container
│   │   ├── admin_users/                  # Admin DI configuration
│   │   ├── org_users/                    # Org users DI configuration
│   │   ├── audit_security/               # Audit & security DI
│   │   └── cli/                          # CLI commands
│   │       ├── main.py                   # CLI entry point
│   │       ├── superadmin.py             # Superadmin management
│   │       └── audit_logs.py             # Audit CLI commands
│   ├── core/                             # Core Layer
│   │   ├── config.py                     # Settings & env vars
│   │   ├── exceptions.py                 # Custom exceptions
│   │   ├── exception_handlers.py         # Exception middleware
│   │   ├── types.py                      # Custom types
│   │   ├── security/                     # Security utilities
│   │   │   ├── jwt_rsa.py                # JWT with RSA
│   │   │   ├── rsa_keys.py               # RSA key management
│   │   │   ├── password.py               # Password hashing
│   │   │   └── hybrid_auth.py            # Hybrid authentication
│   │   ├── middleware/                   # Custom middleware
│   │   │   └── security_headers.py       # Security headers
│   │   └── lifespan/                     # Application lifecycle
│   │       ├── main.py                   # Lifespan events
│   │       ├── health_checks.py          # Health check endpoints
│   │       ├── rsa_loader.py             # RSA key loading
│   │       └── jwks_loader.py            # JWKS setup
│   ├── domain/                           # Domain Layer
│   │   ├── admin_users/                  # Admin domain entities
│   │   │   ├── entities.py               # Admin user entity
│   │   │   ├── exceptions.py             # Domain exceptions
│   │   │   ├── repository.py             # Repository interface
│   │   │   └── events.py                 # Domain events
│   │   ├── org_users/                    # Org user domain entities
│   │   │   ├── entities.py               # Org user entity
│   │   │   ├── exceptions.py             # Domain exceptions
│   │   │   ├── repository.py             # Repository interface
│   │   │   └── events.py                 # Domain events
│   │   ├── organization/                 # Organization domain
│   │   │   ├── entities.py               # Organization entity
│   │   │   ├── exceptions.py             # Domain exceptions
│   │   │   ├── repository.py             # Repository interface
│   │   │   └── events.py                 # Domain events
│   │   ├── audit_logs/                   # Audit log domain
│   │   │   ├── entities.py               # Audit log entity
│   │   │   ├── exceptions.py             # Domain exceptions
│   │   │   └── repository.py             # Repository interface
│   │   ├── enums.py                      # Domain enums
│   │   └── shared/                       # Shared domain components
│   │       └── exceptions/               # Shared exceptions
│   ├── application/                      # Application Layer
│   │   ├── admin_users/                  # Admin use cases
│   │   │   ├── use_cases/                # Use case implementations
│   │   │   ├── dto/                      # Request/response DTOs
│   │   │   └── services/                 # Application services
│   │   ├── org_users/                    # Org user use cases
│   │   │   ├── use_cases/                # Use case implementations
│   │   │   │   ├── login_org_user.py     # Login use case
│   │   │   │   ├── change_password.py    # Password change
│   │   │   │   ├── create_org_user.py    # User creation
│   │   │   │   ├── list_org_users.py     # User listing
│   │   │   │   ├── invite/               # Invitation system
│   │   │   │   └── ...                   # Other use cases
│   │   │   ├── dto/                      # Request/response DTOs
│   │   │   │   ├── request/              # Request DTOs
│   │   │   │   ├── response/             # Response DTOs
│   │   │   │   └── invite/               # Invitation DTOs
│   │   │   └── services/                 # Application services
│   │   ├── audit_logs/                   # Audit use cases
│   │   │   ├── use_cases/                # Cleanup and monitoring
│   │   │   └── dto/                      # Audit DTOs
│   │   └── dtos/                         # Shared DTOs
│   ├── infrastructure/                   # Infrastructure Layer
│   │   ├── db/                           # Database components
│   │   │   ├── models/                   # SQLAlchemy models
│   │   │   │   ├── admin_users.py        # Admin user model
│   │   │   │   ├── org_users.py          # Org user model
│   │   │   │   ├── organization.py       # Organization model
│   │   │   │   └── audit_logs.py         # Audit log model
│   │   │   ├── migrations/               # Alembic migrations
│   │   │   ├── session.py                # DB session factory
│   │   │   ├── unit_of_work.py           # UoW pattern
│   │   │   └── exceptions.py             # DB exceptions
│   │   ├── admin_users/                  # Admin repositories
│   │   │   └── repositories/             # Repository implementations
│   │   ├── org_users/                    # Org user repositories
│   │   │   └── repositories/             # Repository implementations
│   │   ├── events/                       # Event system
│   │   │   ├── event_publisher.py        # Main event publisher
│   │   │   ├── handlers/                 # Event handlers
│   │   │   ├── router.py                 # Event router
│   │   │   └── config.py                 # Event configuration
│   │   ├── mappers/                      # Entity ↔ DTO mapping
│   │   │   ├── admin_user_mapper.py      # Admin mapper
│   │   │   └── org_user_mapper.py        # Org user mapper
│   │   └── redis/                        # Redis client
│   └── presentation/                     # Presentation Layer
│       ├── __init__.py                   # Presentation router
│       ├── shared/                       # Shared components
│       │   ├── health/                   # Health endpoints
│       │   ├── middlewares/              # Shared middleware
│       │   └── responses.py              # Common responses
│       ├── system/                       # System endpoints
│       │   └── health.py                 # System health
│       └── v1/                           # API v1 endpoints
│           ├── __init__.py               # V1 router
│           ├── admin_users/              # Admin endpoints
│           │   ├── router.py              # Admin router
│           │   ├── dependencies.py        # DI providers
│           │   └── schemas/              # Request/response schemas
│           ├── org_users/                # Org user endpoints
│           │   ├── router.py              # Org user router
│           │   ├── dependencies.py        # DI providers
│           │   ├── types.py               # Type definitions
│           │   └── schemas/              # Request/response schemas
│           ├── audit_logs/               # Audit endpoints
│           │   ├── router.py              # Audit router
│           │   └── schemas.py             # Audit schemas
│           └── docs/                     # API documentation
│               ├── auth_docs.py           # Auth documentation
│               └── openapi_config.py      # OpenAPI configuration
├── scripts/                               # Utility scripts
│   ├── audit_monitoring.sh               # Audit monitoring script
│   ├── cleanup_audit_logs.py             # Audit cleanup script
│   └── __init__.py
├── tests/                                 # Test suite
│   ├── unit/                             # Unit tests
│   │   ├── org_users/                    # Org user tests
│   │   ├── admin_users/                  # Admin user tests
│   │   └── repositories/                 # Repository tests
│   └── integration/                      # Integration tests
│       └── test_rbac_integration.py      # RBAC tests
├── .windsurf/                            # Windsurf configuration
│   ├── docs/                             # Documentation
│   ├── rules/                            # Architecture rules
│   └── specs/                            # API specifications
├── deploy/                               # Deployment scripts
├── docs/                                 # Project documentation
├── Dockerfile                            # Container image
├── docker-compose.yml                    # Compose orchestration
├── pyproject.toml                        # Python dependencies
├── README.md                             # This file
└── README_AUDIT_CLI.md                   # Audit CLI documentation
```

## � Event System & Audit Logging

The application features a comprehensive event system with enterprise-grade audit logging and monitoring capabilities.

### **🏗️ Event Architecture**

#### **Core Components**

- **Domain Events**: Structured audit events with rich metadata
- **Event Publisher**: Multi-handler event routing system
- **Unit of Work Integration**: Transaction-safe event collection and publishing
- **Audit Logger**: Persistent event storage with database integration

#### **Event Handlers**

- **Audit Handler**: Database event persistence (backward compatible)
- **Webhook Handler**: External system integration with HMAC signatures
- **Notification Handler**: Alert system integration
- **Metrics Handler**: Real-time performance monitoring

### **📈 Event Types & Monitoring**

#### **Security Events**

- **Login Attempts**: Success and failed logins with IP tracking
- **Password Changes**: All password modifications with security context
- **Role Changes**: Permission and role audit trail
- **Status Changes**: User activation/deactivation events

#### **User Management Events**

- **User Creation**: New user account creation
- **User Updates**: Profile and information changes
- **Invitation Events**: User invitation lifecycle
- **Session Events**: Login/logout tracking

#### **System Events**

- **Configuration Changes**: System setting modifications
- **Error Events**: System errors and exceptions
- **Performance Events**: Slow operations and bottlenecks

### **🔍 Event Data Structure**

Each audit event contains comprehensive context:

```python
@dataclass(frozen=True)
class DomainAuditEvent:
    actor_admin_id: int | None = None        # Admin user ID
    actor_org_user_id: int | None = None     # Org user ID
    organization_id: int | None = None        # Organization context
    target_type: Any = None                   # Target entity type
    target_id: str = ""                      # Target entity ID
    action: Any = None                        # Action performed
    severity: Any = None                      # Event severity (info/warning/critical)
    old_data: dict | None = None              # Before state
    new_data: dict | None = None              # After state
    ip_address: str | None = None             # Client IP address
    user_agent: str | None = None             # Browser/client info
    request_id: str | None = None             # Request correlation ID
    occurred_at: datetime = field(default_factory=utcnow)
```

### **⚙️ Event Configuration**

#### **Environment Variables**

```bash
# Event Publisher Configuration
EVENT_WEBHOOKS='[
  {
    "name": "security-webhook",
    "url": "https://security.example.com/events",
    "secret": "webhook-secret",
    "event_types": ["OrgUserLoginFailed"],
    "severity": ["warning", "critical"]
  }
]'

# Notification Settings
EVENT_NOTIFICATION_ENABLED=true
EVENT_NOTIFICATION_MIN_SEVERITY=warning

# Metrics Settings
EVENT_METRICS_ENABLED=true
EVENT_METRICS_RETENTION_HOURS=24
```

#### **Webhook Security**

- **HMAC Signatures**: SHA-256 signature verification
- **Custom Headers**: Authentication and metadata support
- **Retry Logic**: Exponential backoff with configurable delays
- **Event Filtering**: Per-webhook event type and severity filtering

### **📊 Event Monitoring**

#### **Real-time Metrics**

```python
# Get event publisher metrics
metrics = event_publisher.get_metrics()

# Metrics include:
# - Processing times (average, min, max)
# - Success rates per handler
# - Event throughput (events/second)
# - Error rates and types
# - Handler performance statistics
```

#### **Audit CLI Monitoring**

```bash
# Check for security anomalies
python -m app.bootstrap.cli.main audit check --check-minutes 30

# View audit statistics
python -m app.bootstrap.cli.main audit stats --days 7

# Export audit data
python -m app.bootstrap.cli.main audit check --format json > audit_report.json
```

### **🔧 Event Integration Examples**

#### **Creating Events**

```python
# In domain entities
def change_password(self, new_password: str, actor_id: int) -> tuple[Self, DomainAuditEvent]:
    old_password = self.hashed_password
    self.hashed_password = hash_password(new_password)
    
    event = OrgUserPasswordChanged(
        actor_org_user_id=actor_id,
        organization_id=self.organization_id,
        target_type="OrgUser",
        target_id=str(self.id),
        action="PASSWORD_CHANGED",
        severity="warning",
        old_data={"password_changed": True},
        new_data={"password_changed": True},
        ip_address=get_client_ip(),
        user_agent=get_user_agent()
    )
    return self, event
```

#### **Publishing Events**

```python
# In use cases
async def execute(self, user_id: int, dto: ChangePasswordDTO) -> ChangePasswordResponseDTO:
    async with self.uow:
        user = await self.uow.org_users.get_by_id(user_id)
        updated_user, event = user.change_password(dto.new_password, user_id)
        
        # Collect event for publishing
        self.uow.collect([event])
        
        # Events are published automatically on successful commit
        await self.uow.commit()
        
    return ChangePasswordResponseDTO(
        success=True,
        message="Password changed successfully",
        user_id=user_id,
        timestamp=utcnow()
    )
```

### **🚀 Performance & Scalability**

#### **Concurrent Processing**

- Multiple event handlers execute in parallel
- Configurable concurrency limits
- Non-blocking event processing

#### **Transaction Safety**

- Events only published on successful transaction commit
- Automatic rollback prevents orphaned events
- Atomic consistency between data and events

#### **Memory Efficiency**

- Configurable metrics retention
- Event aggregation for high-volume processing
- Efficient data structures for scalability

### **📋 Event Benefits**

#### **🔒 Security & Compliance**

- **Complete Audit Trail**: All user actions logged with context
- **Failed Login Tracking**: Security breach detection
- **IP Address Logging**: Geographic security analysis
- **User Agent Tracking**: Device and browser identification
- **Severity Levels**: Event prioritization and alerting

#### **📊 Monitoring & Analytics**

- **User Activity Patterns**: Login frequency and timing analysis
- **Security Event Trends**: Failed login pattern detection
- **System Change Tracking**: Role and permission modifications
- **Compliance Reporting**: Full audit history for regulations

#### **🔍 Debugging & Troubleshooting**

- **Event Timeline**: Sequential action reconstruction
- **Context Information**: Full request context preservation
- **Change History**: Before/after state comparison
- **Actor Attribution**: Clear responsibility tracking

### **📚 Additional Documentation**

- **Event Publisher Expansion**: `.windsurf/docs/event_publisher_expansion.md`
- **Audit Monitoring Setup**: `.windsurf/docs/audit_monitoring.md`
- **Architecture Rules**: `.windsurf/rules/architecture.md`
- **CLI Reference**: `README_AUDIT_CLI.md`

## 🚨 Troubleshooting

### Common Issues

**1. Port Already in Use**

```bash
# Check what's using the port
lsof -i :8000
lsof -i :5432

# Kill the process or change ports in docker-compose.yml
```

**2. Database Connection Failed**

```bash
# Check if PostgreSQL container is running
docker-compose ps

# View database logs
docker-compose logs postgres
```

**3. Health Check Failing**

```bash
# Verify health endpoints are accessible
curl -X GET http://localhost:8000/health
curl -X GET http://localhost:8000/live
curl -X GET http://localhost:8000/ready
```

**4. JWT Token Issues**

- Ensure `JWT_SECRET_KEY` is set in `.env`
- Check token expiration time
- Verify token format in Authorization header
- Confirm RSA keys are loaded at startup

### Logs and Debugging

```bash
# View application logs
docker-compose logs -f app

# View database logs
docker-compose logs -f postgres

# Access application container
docker-compose exec app bash

# Access database container
docker-compose exec postgres psql -U acuron_user -d acuron_db
```

## �️ CLI Tools

The Acuron CLI provides management commands for superadmin operations and audit monitoring.

### **CLI Installation**

```bash
# The CLI is automatically available when using the project
python -m app.bootstrap.cli.main --help

# Or use the project script
acuron --help
```

### **Superadmin Management**

```bash
# Create initial superadmin user
python -m app.bootstrap.cli.main superadmin create

# Check superadmin status
python -m app.bootstrap.cli.main superadmin status
```

**Superadmin Creation Process:**

1. Set `ALLOW_SUPERADMIN_CREATION=true` in `.env`
2. Run the create command
3. Enter email, username, and password when prompted
4. System automatically disables the feature after creation

### **Audit Management CLI**

```bash
# Check for security anomalies
python -m app.bootstrap.cli.main audit check

# Show audit statistics
python -m app.bootstrap.cli.main audit stats

# Clean up old audit logs (dry-run)
python -m app.bootstrap.cli.main audit cleanup --dry-run

# Clean up old audit logs (actual cleanup)
python -m app.bootstrap.cli.main audit cleanup --retention-days 365
```

**Audit CLI Options:**

- `--check-minutes`: Time window for anomaly detection (default: 15)
- `--format`: Output format - table, json, summary (default: table)
- `--days`: Number of days for statistics (default: 7)
- `--retention-days`: Retention period for cleanup (default: from config)
- `--dry-run`: Show what would be deleted without actually deleting

### **Standalone Scripts**

```bash
# Audit monitoring script (for cron/systemd)
./scripts/audit_monitoring.sh check
./scripts/audit_monitoring.sh cleanup
./scripts/audit_monitoring.sh all

# Audit cleanup script
python -m scripts.cleanup_audit_logs --dry-run
python -m scripts.cleanup_audit_logs --retention-days 180
```

### **Scheduled Operations**

#### Cron Setup

```bash
# Every 15 minutes - audit monitoring
*/15 * * * * /path/to/scripts/audit_monitoring.sh check >> /var/log/audit_monitoring.log 2>&1

# Monthly - audit cleanup (1st of each month at 3 AM)
0 3 1 * * cd /path/to/project && python -m scripts.cleanup_audit_logs >> /var/log/audit_cleanup.log 2>&1
```

#### systemd Setup

See `.windsurf/docs/audit_monitoring.md` for complete systemd service files.

## �� Development

### Adding New Features

1. Create domain entity in `app/domain/{feature}/entities.py`
2. Create repository interface in `app/domain/{feature}/repository.py`
3. Create database model in `app/infrastructure/db/models/{feature}.py`
4. Generate migration: `uv run alembic revision --autogenerate -m "description"`
5. Apply migration: `uv run alembic upgrade head`
6. Create use case in `app/application/{feature}/use_cases/{use_case_name}.py`
7. Create DTOs in `app/application/{feature}/dto/`
8. Create repository implementation in `app/infrastructure/{feature}/repositories/`
9. Register in DI container `app/bootstrap/{feature}/container.py`
10. Create endpoints in `app/presentation/v1/{feature}/router.py`

### Event-Driven Development

When creating new features that require audit logging:

1. **Create Domain Events** in `app/domain/{feature}/events.py`:

```python
@dataclass(frozen=True)
class FeatureCreated(DomainAuditEvent):
    # Event-specific fields
    pass
```

2. **Generate Events** in domain entities:

```python
def create_feature(self, data: dict, actor_id: int) -> tuple[Self, DomainAuditEvent]:
    # Create entity
    event = FeatureCreated(
        actor_org_user_id=actor_id,
        organization_id=self.organization_id,
        target_type="Feature",
        target_id=str(self.id),
        action="CREATE",
        severity="info",
        new_data=data
    )
    return self, event
```

3. **Collect Events** in use cases:

```python
# In use case
updated_entity, event = entity.create_feature(data, actor_id)
uow.collect([event])
await uow.commit()
```

### Code Quality

```bash
# Install development dependencies
uv sync --group dev

# Run linting
uv run ruff check .

# Format code
uv run ruff format .

# Type checking
uv run mypy app/
```

**Happy Coding! 🚀**
