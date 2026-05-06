from fastapi import Request, HTTPException, status

from app.application.admin_users.dto.request import LoginAdminDTO


async def get_login_credentials(
    request: Request,
) -> LoginAdminDTO:
    """
    Dependency to parse login credentials from either JSON body or Form data.
    This allows the same endpoint to support both API clients (JSON) and Swagger UI (Form).
    """
    content_type = request.headers.get("content-type", "")

    if "application/json" in content_type:
        try:
            data = await request.json()
            return LoginAdminDTO(**data)
        except Exception:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid JSON body"
            )

    elif "application/x-www-form-urlencoded" in content_type:
        # Manually parse form data to avoid conflict with strict dependencies
        form = await request.form()
        username = form.get("username")
        password = form.get("password")

        if not username or not password:
             raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Missing username or password"
            )

        return LoginAdminDTO(identifier=username, password=password)

    else:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail="Content-Type must be application/json or application/x-www-form-urlencoded"
        )
