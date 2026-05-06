"""
Examples of using the new response system throughout the application
"""

from typing import List, Dict, Any

from fastapi import status

from app.core.decorators.response_handler import api_response
from app.core.exceptions import AppException
from app.core.responses import ResponseFactory


class ExampleService:
    """Example service demonstrating response patterns"""

    def create_item_success(self) -> Dict[str, Any]:
        """Example: Successful item creation"""
        item = {"id": 1, "name": "Example Item", "created_at": "2025-01-01T00:00:00Z"}
        return ResponseFactory.success(
            data=item,
            message="Item created successfully",
            status_code=status.HTTP_201_CREATED
        )

    def create_item_error(self) -> Dict[str, Any]:
        """Example: Item creation with error"""
        return ResponseFactory.error(
            message="Item creation failed",
            code="CREATION_ERROR",
            status_code=status.HTTP_400_BAD_REQUEST,
            details={"field": "name", "error": "Name is required"}
        )

    def list_items_paginated(self) -> Dict[str, Any]:
        """Example: Paginated item list"""
        items = [
            {"id": 1, "name": "Item 1"},
            {"id": 2, "name": "Item 2"},
            {"id": 3, "name": "Item 3"}
        ]
        return ResponseFactory.paginated(
            items=items,
            total=3,
            page=1,
            size=20,
            message="Items retrieved successfully"
        )

    def raise_custom_exception(self):
        """Example: Raising a custom exception"""
        raise AppException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Item not found",
            code="ITEM_NOT_FOUND",
            meta={"item_id": 123}
        )


# Example route implementations
from fastapi import APIRouter
from app.application.dtos.base_dto import BaseResponseDTO

router = APIRouter()


@router.post(
    "/items",
    response_model=BaseResponseDTO[Dict[str, Any]]
)
@api_response(
    status_code=status.HTTP_201_CREATED,
    response_model=BaseResponseDTO[Dict[str, Any]],
    message="Item created successfully"
)
async def create_item(item_data: Dict[str, Any]):
    """Example endpoint using the @api_response decorator"""
    # Business logic here
    created_item = {"id": 1, **item_data}
    return created_item


@router.get(
    "/items",
    response_model=BaseResponseDTO[List[Dict[str, Any]]]
)
@api_response(
    status_code=status.HTTP_200_OK,
    response_model=BaseResponseDTO[List[Dict[str, Any]]],
    message="Items retrieved successfully"
)
async def list_items(page: int = 1, size: int = 20):
    """Example endpoint with pagination support"""
    # Simulate paginated data
    items = [{"id": i, "name": f"Item {i}"} for i in range(1, 21)]

    # If you want to use paginated response
    if page > 1:
        # Return items and total for pagination
        return items, 100  # items, total

    return items


@router.get(
    "/items/{item_id}",
    response_model=BaseResponseDTO[Dict[str, Any]]
)
@api_response(
    status_code=status.HTTP_200_OK,
    response_model=BaseResponseDTO[Dict[str, Any]],
    message="Item retrieved successfully"
)
async def get_item(item_id: int):
    """Example endpoint that might raise an exception"""
    if item_id > 100:
        raise AppException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Item not found",
            code="ITEM_NOT_FOUND",
            meta={"item_id": item_id}
        )

    return {"id": item_id, "name": f"Item {item_id}"}


# Example of manual response handling (without decorator)
@router.delete("/items/{item_id}")
async def delete_item(item_id: int):
    """Example endpoint with manual response handling"""
    try:
        # Business logic to delete item
        if item_id > 100:
            raise AppException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Item not found",
                code="ITEM_NOT_FOUND",
                meta={"item_id": item_id}
            )

        # Return success response manually
        return ResponseFactory.success(
            data={"id": item_id},
            message="Item deleted successfully",
            status_code=status.HTTP_200_OK
        )

    except AppException as e:
        # Let exception handlers deal with AppException
        raise e
    except Exception as e:
        # Handle unexpected errors
        return ResponseFactory.error(
            message="Failed to delete item",
            code="DELETE_ERROR",
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            details={"error": str(e)}
        )


# Example of using the service layer
service = ExampleService()

@router.post("/examples/success")
async def example_success():
    """Example endpoint returning success response from service"""
    return service.create_item_success()

@router.post("/examples/error")
async def example_error():
    """Example endpoint returning error response from service"""
    return service.create_item_error()

@router.get("/examples/paginated")
async def example_paginated():
    """Example endpoint returning paginated response from service"""
    return service.list_items_paginated()

@router.get("/examples/exception")
async def example_exception():
    """Example endpoint that raises a custom exception"""
    return service.raise_custom_exception()
