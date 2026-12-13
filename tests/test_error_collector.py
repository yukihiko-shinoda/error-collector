# SPDX-FileCopyrightText: Copyright (c) 2020 Yukihiko Shinoda
# SPDX-License-Identifier: MIT
"""Tests for error_collector.py."""

from errorcollector.error_collector import MultipleErrorCollector
from errorcollector.error_collector import SingleErrorCollector
from errorcollector.error_collector import build_group
from tests.testlibraries.error_checker import ErrorChecker
from tests.testlibraries.exceptions import ErrorForTestFrom1Error
from tests.testlibraries.exceptions import ErrorForTestFrom2Error
from tests.testlibraries.exceptions import ErrorForTestToError
from tests.testlibraries.exceptions import GroupForTestError


class TestSingleErrorCollector:
    """Tests for Single Error Collector."""

    @staticmethod
    def test() -> None:
        """Should."""
        error_message = "test"
        error_collector = SingleErrorCollector(ErrorForTestToError, error_message)
        with error_collector:
            raise ErrorForTestFrom1Error
        error = error_collector.error
        assert error is not None
        ErrorChecker.assert_error(error, error_message, ErrorForTestToError, ErrorForTestFrom1Error)


class TestMultipleErrorCollector:
    """Tests for Multiple Error Collector."""

    @staticmethod
    def test() -> None:
        """Should."""
        error_message = "test"
        error_collector = MultipleErrorCollector(ErrorForTestToError, error_message, [])
        with error_collector:
            raise ErrorForTestFrom1Error
        with error_collector:
            raise ErrorForTestFrom2Error
        list_error = error_collector.list_error
        expected_error_count = 2
        assert len(list_error) == expected_error_count
        ErrorChecker.assert_error(list_error[0], error_message, ErrorForTestToError, ErrorForTestFrom1Error)
        ErrorChecker.assert_error(list_error[1], error_message, ErrorForTestToError, ErrorForTestFrom2Error)

    @staticmethod
    def test_no_error() -> None:
        """Should."""
        error_message = "test"
        error_collector = MultipleErrorCollector(ErrorForTestToError, error_message, [])
        with error_collector:
            pass
        list_error = error_collector.list_error
        assert len(list_error) == 0


class TestBuildGroup:
    """Tests for build_group()."""

    @staticmethod
    def test_no_error() -> None:
        """Should return None since ExceptionGroup can't be created from an empty sequence."""
        list_error: list[ErrorForTestToError] = []
        assert build_group("group", list_error) is None
        assert build_group("group", list_error, GroupForTestError.create_factory("extra")) is None

    @staticmethod
    def test_default() -> None:
        """Should build ExceptionGroup which keeps each collected error and its cause."""
        error_message = "test"
        list_error: list[ErrorForTestToError] = []
        with MultipleErrorCollector(ErrorForTestToError, error_message, list_error):
            raise ErrorForTestFrom1Error
        with MultipleErrorCollector(ErrorForTestToError, error_message, list_error):
            raise ErrorForTestFrom2Error
        group = build_group("group", list_error)
        assert group is not None
        # Reason: Using type() is required to check perfectly same class. pylint: disable=unidiomatic-typecheck
        assert type(group) is ExceptionGroup
        assert group.message == "group"
        assert group.exceptions == tuple(list_error)
        ErrorChecker.assert_error(group.exceptions[0], error_message, ErrorForTestToError, ErrorForTestFrom1Error)
        ErrorChecker.assert_error(group.exceptions[1], error_message, ErrorForTestToError, ErrorForTestFrom2Error)

    @staticmethod
    def test_factory() -> None:
        """Should build the exception group by the factory, and split() should keep its extra data."""
        list_error = [ErrorForTestToError("1"), ErrorForTestToError("2")]
        group = build_group("group", list_error, GroupForTestError.create_factory("extra"))
        assert group is not None
        # Reason: Using type() is required to check perfectly same class. pylint: disable=unidiomatic-typecheck
        assert type(group) is GroupForTestError
        assert group.extra == "extra"
        match, rest = group.split(lambda error: str(error) == "1")
        assert isinstance(match, GroupForTestError)
        assert isinstance(rest, GroupForTestError)
        assert match.extra == "extra"
        assert match.exceptions == (list_error[0],)
        assert rest.exceptions == (list_error[1],)
