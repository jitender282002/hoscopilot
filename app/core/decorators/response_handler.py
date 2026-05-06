from functools import wraps
from typing import Any, Callable, Optional, Type, TypeVar

from app.core.responses.factory import ResponseFactory
from app.core.responses.models import BaseResponse

T = TypeVar('T')

def api_response(
    status_code: int = 200,
    response_model: Optional[Type[BaseResponse]] = None,
    message: str = "Operation completed successfully",
    include_in_schema: bool = True
):
    def decorator(func: Callable):
        @wraps(func)
        async def wrapper(*args, **kwargs) -> Any:
            try:
                result = await func(*args, **kwargs)

                if isinstance(result, tuple) and len(result) == 2:
                    data, custom_message = result
                    msg = custom_message or message
                else:
                    data = result
                    msg = message

                if hasattr(data, 'items') and hasattr(data, 'total'):
                    return ResponseFactory.paginated(
                        items=data.items,
                        total=data.total,
                        page=getattr(data, 'page', 1),
                        size=getattr(data, 'size', 20),
                        message=msg,
                        status_code=status_code
                    )

                return ResponseFactory.success(
                    data=data,
                    message=msg,
                    status_code=status_code
                )

            except Exception as e:
                raise e

        if not hasattr(wrapper, '__annotations__'):
            wrapper.__annotations__ = {}

        wrapper.__annotations__['return'] = response_model or BaseResponse[Any]

        wrapper.__api_route__ = {
            'status_code': status_code,
            'response_model': response_model,
            'include_in_schema': include_in_schema
        }

        return wrapper

    return decorator
