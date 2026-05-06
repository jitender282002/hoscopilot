"""Base use case class for all security-related use cases.

This module provides the base UseCase class that all concrete use cases should inherit from,
ensuring a consistent interface for executing use cases with input parameters and returning results.
"""
from abc import ABC, abstractmethod
from typing import Generic, TypeVar

import opentelemetry.trace as trace

# Define type variables for input and output types
Input = TypeVar("Input")
Output = TypeVar("Output")

tracer = trace.get_tracer(__name__)


class UseCase(Generic[Input, Output], ABC):
    """Abstract base class for all use cases.

    This class defines the common interface that all use cases must implement.
    Use cases follow the Command pattern, encapsulating a single business operation.
    """

    @abstractmethod
    async def execute(self, input_data: Input) -> Output:
        """Execute the use case with the given input.

        Args:
            input_data: The input data for the use case

        Returns:
            The result of the use case execution

        Raises:
            Exception: If the use case execution fails
        """
        with tracer.start_as_current_span("base") as span:
            # Add span attributes here
            # span.set_attribute("key", value)
            pass


class UseCaseWithoutInput(Generic[Output], UseCase[None, Output], ABC):
    """Base class for use cases that don't require input parameters."""

    async def execute(self, input_data: None = None) -> Output:
        """Execute the use case with no input.

        Returns:
            The result of the use case execution
        """
        return await self._execute()

    @abstractmethod
    async def _execute(self) -> Output:
        """Implementation of the use case logic."""
        pass
