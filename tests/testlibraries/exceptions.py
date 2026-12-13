# SPDX-FileCopyrightText: Copyright (c) 2020 Yukihiko Shinoda
# SPDX-License-Identifier: MIT
"""This module implements exceptions for this package."""

from __future__ import annotations

from typing import TYPE_CHECKING
from typing import TypeVar
from typing import cast
from typing import overload

if TYPE_CHECKING:
    from collections.abc import Callable
    from collections.abc import Sequence
    from typing import Self

TypeVarError = TypeVar("TypeVarError", bound=Exception)
TypeVarDerivedError = TypeVar("TypeVarDerivedError", bound=Exception)
TypeVarDerivedBaseError = TypeVar("TypeVarDerivedBaseError", bound=BaseException)


class Error(Exception):
    """Base class for exceptions in this module.

    @see https://docs.python.org/3/tutorial/errors.html#user-defined-exceptions
    """


class ErrorForTestFrom1Error(Error):
    """This error is used only for test."""


class ErrorForTestFrom2Error(Error):
    """This error is used only for test."""


class ErrorForTestToError(Error):
    """This error is used only for test."""


class GroupForTestError(ExceptionGroup[TypeVarError]):
    """This exception group carries extra data, used only for test.

    ExceptionGroup requires such a subclass to override __new__ and derive(), so that split() and subgroup() keep the
    extra data.
    """

    extra: str

    def __new__(cls, message: str, exceptions: Sequence[TypeVarError], extra: str) -> Self:
        instance = super().__new__(cls, message, exceptions)
        instance.extra = extra
        return instance

    @overload
    def derive(self, excs: Sequence[TypeVarDerivedError], /) -> GroupForTestError[TypeVarDerivedError]: ...

    @overload
    def derive(self, excs: Sequence[TypeVarDerivedBaseError], /) -> BaseExceptionGroup[TypeVarDerivedBaseError]: ...

    def derive(self, excs: Sequence[BaseException], /) -> BaseExceptionGroup[BaseException]:
        # Reason: split() and subgroup() pass only sub-exceptions of this group, which are always Exception.
        return GroupForTestError(self.message, cast("Sequence[Exception]", excs), self.extra)

    @classmethod
    def create_factory(
        cls,
        extra: str,
    ) -> Callable[[str, Sequence[TypeVarError]], GroupForTestError[TypeVarError]]:
        return lambda message, exceptions: cls(message, exceptions, extra)
