from typing import Callable, Optional, Any, List, Union
import inspect
from fastapi import Request, Response
from fastapi.routing import APIRoute
from app.application.base.dto.response import MaskableResponseDTO
from app.core.middleware.auth_context import get_current_user_from_context

class MaskingRoute(APIRoute):
    """
    Custom APIRoute that automatically masks sensitive data in responses.
    It intercepts the result of the route handler before serialization.
    """
    def get_route_handler(self) -> Callable:
        original_endpoint = self.endpoint

        async def custom_endpoint(*args, **kwargs):
            # Call the original endpoint
            if inspect.iscoroutinefunction(original_endpoint):
                response = await original_endpoint(*args, **kwargs)
            else:
                response = original_endpoint(*args, **kwargs)
            
            # Get current user role from context
            user = get_current_user_from_context()
            role = user.role if user else None
            
            # If the response is a MaskableResponseDTO, apply masking
            if isinstance(response, MaskableResponseDTO):
                response.mask(role)
            
            # If the response is a list, check if items are MaskableResponseDTO
            elif isinstance(response, list):
                for item in response:
                    if isinstance(item, MaskableResponseDTO):
                        item.mask(role)
            
            # Handle dictionary responses (e.g. from use cases that return dicts)
            elif isinstance(response, dict):
                # Check for pagination structure
                if "items" in response and isinstance(response["items"], list):
                    for item in response["items"]:
                        if isinstance(item, MaskableResponseDTO):
                            item.mask(role)
                
                # Check values directly
                for key, value in response.items():
                    if isinstance(value, MaskableResponseDTO):
                        value.mask(role)
                    elif isinstance(value, list):
                        for item in value:
                            if isinstance(item, MaskableResponseDTO):
                                item.mask(role)
            
            return response

        # Replace the endpoint with our custom one
        self.endpoint = custom_endpoint
        return super().get_route_handler()
