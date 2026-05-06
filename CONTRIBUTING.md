# Contributing to Acuron.AI Backend

Thank you for your interest in contributing to Acuron.AI! This document outlines the process for contributing to our backend services.

## Development Setup

### Prerequisites
- Python 3.12+
- PostgreSQL 14+
- Redis 6+
- Poetry (for dependency management)

### Installation

1. Clone the repository:
   ```bash
   git clone https://github.com/your-org/acuron-be.git
   cd acuron-be
   ```

2. Install dependencies:
   ```bash
   poetry install
   ```

3. Set up environment variables:
   ```bash
   cp .env.example .env
   # Edit .env with your configuration
   ```

4. Run database migrations:
   ```bash
   poetry run alembic upgrade head
   ```

## Development Guidelines

### Code Style
- Follow [PEP 8](https://www.python.org/dev/peps/pep-0008/) for Python code
- Use type hints for all function signatures
- Keep lines under 100 characters
- Use docstrings for all public functions and classes

### Testing

#### Running Tests
```bash
# Run all tests
poetry run pytest

# Run a specific test file
poetry run pytest tests/unit/test_example.py

# Run tests with coverage
poetry run pytest --cov=app --cov-report=term-missing
```

#### Writing Tests
- Place unit tests in `tests/unit/`
- Place integration tests in `tests/integration/`
- Use descriptive test names that explain the expected behavior
- Follow the Arrange-Act-Assert pattern
- Mock external services in unit tests

### API Development

#### Adding New Endpoints
1. Create a new router in the appropriate module under `app/presentation/v1/`
2. Add the router to the main FastAPI app in `app/main.py`
3. Add OpenAPI documentation using docstrings
4. Write tests for the new endpoint

#### Environment-Specific Features
Use environment variables to control feature flags and environment-specific behavior:

```python
from app.core.config import settings

if settings.ENV == "development":
    # Development-only features
```

## Pull Request Process

1. Create a feature branch from `main`
2. Make your changes
3. Add tests for new features
4. Update documentation as needed
5. Run the test suite
6. Submit a pull request with a clear description of changes

## Code Review

- All pull requests require at least one approval
- Address all code review feedback before merging
- Keep pull requests focused and small when possible

## Deployment

- The `main` branch is automatically deployed to staging
- Create a release tag to deploy to production
- Follow semantic versioning for releases

## IDE Setup

### PyCharm / IntelliJ IDEA
1. Open the project in PyCharm
2. Configure Python interpreter: `Settings > Project > Python Interpreter`
3. Point to your virtual environment or uv-managed Python
4. **Do not commit** `.idea/` directory — it's in `.gitignore`

### VS Code
1. Install Python and Pylance extensions
2. Select interpreter: `Ctrl+Shift+P` → "Python: Select Interpreter"
3. **Do not commit** `.vscode/` directory — it's in `.gitignore`

### Pre-commit Hooks
Run this once to enable pre-commit validation:
```bash
git config core.hooksPath .githooks
```

This ensures IDE metadata and swap files are never accidentally committed.

## Need Help?

If you have questions or need assistance, please open an issue or reach out to the development team.
