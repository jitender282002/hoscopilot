# Email Templates

This directory contains email templates for use with the AWS SES mailer service.

## Structure

You can organize email templates in this directory as needed. Templates can be:

- HTML email templates
- Text email templates
- Jinja2 templates (for dynamic content)

## Usage Examples

### Basic HTML Template

Create HTML files (e.g., `welcome.html`) that can be read and used with the mailer service.

### Template Example

```python
from app.infrastructure.mail.mailer import get_mailer
from pathlib import Path

mailer = get_mailer()

# Load template
template_path = Path("application/templates/email/welcome.html")
html_content = template_path.read_text()

# Send email
result = mailer.send_email(
    to_emails=["user@example.com"],
    subject="Welcome!",
    body_html=html_content
)
```

### For AWS SES Templates

If using AWS SES templates, register them in AWS SES console and reference them by name using `send_templated_email()`
method.

