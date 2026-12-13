# SPDX-FileCopyrightText: Copyright (c) 2020 Yukihiko Shinoda
# SPDX-License-Identifier: MIT
"""This module implements error collector."""

from __future__ import annotations

from abc import abstractmethod
from contextlib import ContextDecorator
from typing import TYPE_CHECKING
from typing import Generic
from typing import TypeVar
from typing import overload

if TYPE_CHECKING:
    from collections.abc import Callable
    from collections.abc import Sequence
    from types import TracebackType

__all__ = ["MultipleErrorCollector", "SingleErrorCollector", "build_group"]

TypeVarError = TypeVar("TypeVarError", bound=Exception)
TypeVarGroup = TypeVar("TypeVarGroup", bound="ExceptionGroup[Exception]")


class ErrorCollector(ContextDecorator, Generic[TypeVarError]):
    """This class implements base methods of error collector."""

    def __init__(self, error_class: type[TypeVarError], message: str) -> None:
        self.error_class = error_class
        self.message = message

    def __enter__(self) -> ErrorCollector[TypeVarError]:
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_value: BaseException | None,
        traceback: TracebackType | None,
    ) -> bool:
        if exc_value is None:
            return False

        try:
            self.raise_as_error_class(exc_value)
        except self.error_class as error:
            self.collect(error)
        return True

    def raise_as_error_class(self, exc_value: BaseException) -> None:
        raise self.error_class(self.message) from exc_value

    @abstractmethod
    def collect(self, error: TypeVarError) -> None:
        """This method collects error into property."""


class SingleErrorCollector(ErrorCollector[TypeVarError]):
    """This class implements error collector for single error."""

    def __init__(self, error_class: type[TypeVarError], message: str) -> None:
        super().__init__(error_class, message)
        self.error: TypeVarError | None = None

    def collect(self, error: TypeVarError) -> None:
        self.error = error


class MultipleErrorCollector(ErrorCollector[TypeVarError]):
    """This class implements error collector for multiple error."""

    def __init__(self, error_class: type[TypeVarError], message: str, list_error: list[TypeVarError]) -> None:
        super().__init__(error_class, message)
        self.list_error = list_error

    def collect(self, error: TypeVarError) -> None:
        self.list_error.append(error)


@overload
def build_group(message: str, errors: Sequence[TypeVarError]) -> ExceptionGroup[TypeVarError] | None: ...


@overload
def build_group(
    message: str,
    errors: Sequence[TypeVarError],
    factory: Callable[[str, Sequence[TypeVarError]], TypeVarGroup],
) -> TypeVarGroup | None: ...


def build_group(
    message: str,
    errors: Sequence[TypeVarError],
    factory: Callable[[str, Sequence[TypeVarError]], TypeVarGroup] | None = None,
) -> ExceptionGroup[TypeVarError] | TypeVarGroup | None:
    """Build an exception group from collected errors.

    Use this to report errors collected by MultipleErrorCollector together, after all validations have run.

    Args:
        message: The message of the exception group.
        errors: The collected errors.
        factory: Callable that builds the exception group from the message and the errors,
            e.g. a subclass of ExceptionGroup. Defaults to ExceptionGroup itself.

    Returns:
        The exception group, or None when no error was collected,
        since ExceptionGroup can't be created from an empty sequence.
    """
    if not errors:
        return None
    if factory is None:
        return ExceptionGroup(message, errors)
    return factory(message, errors)
