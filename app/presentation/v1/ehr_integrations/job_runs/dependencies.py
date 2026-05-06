"""Dependency injection providers for Integration Job Runs endpoints.

This module contains FastAPI dependency providers that wire up the application's
dependency injection container to the API endpoints.
"""
import logging
from typing import Any, Callable, Dict, Optional

from dependency_injector.wiring import inject, Provide
from fastapi import Depends, HTTPException, status, Request
from opentelemetry import trace

from app.bootstrap.application import ApplicationContainer

logger = logging.getLogger(__name__)
tracer = trace.get_tracer(__name__)

# Track usage of dependencies
_dependency_usage = {}

def _track_dependency_usage(dependency_name: str) -> None:
    """Track usage of a dependency for monitoring and debugging."""
    _dependency_usage[dependency_name] = _dependency_usage.get(dependency_name, 0) + 1
    logger.debug(f"Dependency used: {dependency_name} (total: {_dependency_usage[dependency_name]})")

def get_dependency_usage() -> dict:
    """Get usage statistics for all dependencies."""
    return dict(_dependency_usage)

def _provide_use_case(use_case_name: str) -> Callable:
    """Create a dependency provider for a specific use case with tracing and monitoring.

    Args:
        use_case_name: The name of the use case to provide.

    Returns:
        A dependency provider function that can be used with FastAPI's Depends().
    """
    @inject
    async def provider(
        request: Request,
        container: ApplicationContainer = Depends(Provide[ApplicationContainer]),
    ) -> Any:
        # Track dependency usage
        _track_dependency_usage(use_case_name)
        
        # Create a span for this dependency
        with tracer.start_as_current_span(f"dependency.{use_case_name}") as span:
            span.set_attribute("http.request_id", request.state.request_id)
            span.set_attribute("dependency.name", use_case_name)
            
            try:
                # Get the use case factory from the container
                use_case_factory = getattr(container.integration_job_runs, use_case_name, None)
                if use_case_factory is None:
                    error_msg = f"No such use case: {use_case_name}"
                    logger.error(error_msg)
                    span.record_exception(ValueError(error_msg))
                    span.set_status(trace.Status(trace.StatusCode.ERROR, error_msg))
                    raise ValueError(error_msg)

                # Call the factory to create a new instance
                instance = use_case_factory()
                span.set_status(trace.Status(trace.StatusCode.OK))
                return instance
                
            except Exception as e:
                logger.exception(f"Error providing use case {use_case_name}")
                span.record_exception(e)
                span.set_status(trace.Status(trace.StatusCode.ERROR, str(e)))
                raise

    # Set the name and docstring for better debugging
    provider.__name__ = f"{use_case_name}_provider"
    provider.__doc__ = f"Dependency provider for {use_case_name} use case."
    return provider

# Common dependencies
async def get_job_run(
    run_id: str,
    request: Request,
    get_use_case=Depends(_provide_use_case("get_job_run_use_case")),
) -> Any:
    """Get job run by ID with proper error handling and tracing.
    
    Args:
        run_id: The ID of the job run to retrieve.
        request: The FastAPI request object for context.
        get_use_case: The injected use case for retrieving job runs.
        
    Returns:
        The job run if found.
        
    Raises:
        HTTPException: If the job run is not found.
    """
    with tracer.start_as_current_span("get_job_run_dependency") as span:
        span.set_attribute("job_run.id", run_id)
        span.set_attribute("http.request_id", request.state.request_id)
        
        try:
            job_run = await get_use_case.execute(run_id)
            if not job_run:
                error_msg = f"Job run not found with ID: {run_id}"
                logger.warning(error_msg)
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=error_msg
                )
            return job_run
            
        except HTTPException:
            # Re-raise HTTP exceptions as-is
            raise
            
        except Exception as e:
            error_msg = f"Error retrieving job run {run_id}: {str(e)}"
            logger.error(error_msg)
            span.record_exception(e)
            span.set_status(trace.Status(trace.StatusCode.ERROR, error_msg))
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="An error occurred while retrieving the job run"
            )

# List job runs with filtering and pagination
async def list_job_runs(
    request: Request,
    status: Optional[str] = None,
    integration_id: Optional[str] = None,
    limit: int = 100,
    offset: int = 0,
    list_use_case=Depends(_provide_use_case("list_job_runs_use_case")),
) -> Any:
    """List job runs with filtering and pagination.
    
    Args:
        request: The FastAPI request object.
        status: Filter by job run status.
        integration_id: Filter by integration ID.
        limit: Maximum number of results to return.
        offset: Number of results to skip.
        list_use_case: The injected use case for listing job runs.
        
    Returns:
        A paginated list of job runs.
    """
    with tracer.start_as_current_span("list_job_runs_dependency") as span:
        span.set_attributes({
            "http.request_id": request.state.request_id,
            "filter.status": status,
            "filter.integration_id": integration_id,
            "pagination.limit": limit,
            "pagination.offset": offset,
        })
        
        try:
            result = await list_use_case.execute(
                status=status,
                integration_id=integration_id,
                limit=limit,
                offset=offset
            )
            return result
            
        except Exception as e:
            error_msg = f"Error listing job runs: {str(e)}"
            logger.error(error_msg, exc_info=True)
            span.record_exception(e)
            span.set_status(trace.Status(trace.StatusCode.ERROR, error_msg))
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="An error occurred while listing job runs"
            )

# Create a new job run
async def create_job_run(
    request: Request,
    job_run_data: Dict[str, Any],
    create_use_case=Depends(_provide_use_case("create_job_run_use_case")),
) -> Any:
    """Create a new job run.
    
    Args:
        request: The FastAPI request object.
        job_run_data: The data for the new job run.
        create_use_case: The injected use case for creating job runs.
        
    Returns:
        The created job run.
    """
    with tracer.start_as_current_span("create_job_run_dependency") as span:
        span.set_attributes({
            "http.request_id": request.state.request_id,
            "job_run.integration_id": job_run_data.get("integration_id"),
            "job_run.type": job_run_data.get("type"),
        })
        
        try:
            return await create_use_case.execute(**job_run_data)
            
        except ValueError as e:
            error_msg = f"Invalid job run data: {str(e)}"
            logger.warning(error_msg)
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=error_msg
            )
            
        except Exception as e:
            error_msg = f"Error creating job run: {str(e)}"
            logger.error(error_msg, exc_info=True)
            span.record_exception(e)
            span.set_status(trace.Status(trace.StatusCode.ERROR, error_msg))
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="An error occurred while creating the job run"
            )

# Update an existing job run
async def update_job_run(
    run_id: str,
    request: Request,
    update_data: Dict[str, Any],
    update_use_case=Depends(_provide_use_case("update_job_run_use_case")),
) -> Any:
    """Update an existing job run.
    
    Args:
        run_id: The ID of the job run to update.
        request: The FastAPI request object.
        update_data: The data to update the job run with.
        update_use_case: The injected use case for updating job runs.
        
    Returns:
        The updated job run.
    """
    with tracer.start_current_span("update_job_run_dependency") as span:
        span.set_attributes({
            "http.request_id": request.state.request_id,
            "job_run.id": run_id,
            "update_fields": ",".join(update_data.keys()) if update_data else "none",
        })
        
        try:
            result = await update_use_case.execute(run_id, **update_data)
            if not result:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Job run with ID {run_id} not found"
                )
            return result
            
        except HTTPException:
            raise
            
        except Exception as e:
            error_msg = f"Error updating job run {run_id}: {str(e)}"
            logger.error(error_msg, exc_info=True)
            span.record_exception(e)
            span.set_status(trace.Status(trace.StatusCode.ERROR, error_msg))
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="An error occurred while updating the job run"
            )

# Delete a job run
async def delete_job_run(
    run_id: str,
    request: Request,
    delete_use_case=Depends(_provide_use_case("delete_job_run_use_case")),
) -> Any:
    """Delete a job run by ID.
    
    Args:
        run_id: The ID of the job run to delete.
        request: The FastAPI request object.
        delete_use_case: The injected use case for deleting job runs.
        
    Returns:
        The result of the delete operation.
    """
    with tracer.start_current_span("delete_job_run_dependency") as span:
        span.set_attributes({
            "http.request_id": request.state.request_id,
            "job_run.id": run_id,
        })
        
        try:
            result = await delete_use_case.execute(run_id)
            if not result:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Job run with ID {run_id} not found"
                )
            return {"status": "success", "message": f"Job run {run_id} deleted"}
            
        except HTTPException:
            raise
            
        except Exception as e:
            error_msg = f"Error deleting job run {run_id}: {str(e)}"
            logger.error(error_msg, exc_info=True)
            span.record_exception(e)
            span.set_status(trace.Status(trace.StatusCode.ERROR, error_msg))
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="An error occurred while deleting the job run"
            )
# Export common dependencies for easier imports
__all__ = [
    "get_job_run",
    "list_job_runs",
    "create_job_run",
    "update_job_run",
    "delete_job_run",
    # Use case providers
    "list_integration_job_runs_use_case",
    "create_integration_job_run_use_case",
    "get_integration_job_run_use_case",
    "update_integration_job_run_use_case",
    "cancel_integration_job_run_use_case",
    "retry_integration_job_run_use_case",
    "get_integration_job_run_stats_use_case",
    "delete_integration_job_run_use_case",
]

# Create use case dependency providers
list_integration_job_runs_use_case = _provide_use_case("list_integration_job_runs_use_case")
create_integration_job_run_use_case = _provide_use_case("create_integration_job_run_use_case")
get_integration_job_run_use_case = _provide_use_case("get_integration_job_run_use_case")
update_integration_job_run_use_case = _provide_use_case("update_integration_job_run_use_case")
cancel_integration_job_run_use_case = _provide_use_case("cancel_integration_job_run_use_case")
retry_integration_job_run_use_case = _provide_use_case("retry_integration_job_run_use_case")
get_integration_job_run_stats_use_case = _provide_use_case("get_integration_job_run_stats_use_case")
delete_integration_job_run_use_case = _provide_use_case("delete_integration_job_run_use_case")

