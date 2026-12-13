# Error Collector

[![Test](https://github.com/yukihiko-shinoda/error-collector/workflows/Test/badge.svg)](https://github.com/yukihiko-shinoda/error-collector/actions?query=workflow%3ATest)
[![CodeQL](https://github.com/yukihiko-shinoda/error-collector/actions/workflows/github-code-scanning/codeql/badge.svg)](https://github.com/yukihiko-shinoda/error-collector/actions/workflows/github-code-scanning/codeql)
[![Code Coverage](https://qlty.sh/gh/yukihiko-shinoda/projects/error-collector/coverage.svg)](https://qlty.sh/gh/yukihiko-shinoda/projects/error-collector)
[![Maintainability](https://qlty.sh/gh/yukihiko-shinoda/projects/error-collector/maintainability.svg)](https://qlty.sh/gh/yukihiko-shinoda/projects/error-collector)
[![Dependabot](https://flat.badgen.net/github/dependabot/yukihiko-shinoda/error-collector?icon=dependabot)](https://github.com/yukihiko-shinoda/error-collector/security/dependabot)
[![PyPI - Python Version](https://img.shields.io/pypi/pyversions/errorcollector)](https://pypi.org/project/errorcollector/)
[![X URL](https://img.shields.io/twitter/url?style=social&url=https%3A%2F%2Fgithub.com%2Fyukihiko-shinoda%2Ferror-collector)](https://x.com/intent/post?text=Error%20Collector&url=https%3A%2F%2Fpypi.org%2Fproject%2Ferrorcollector%2F&hashtags=python)

Collects raised error during with statement.

## Features

In some cases we don't want to raise an error immediately.
For example, case when return error HTTP response to client
after validating whole HTTP POST data.

This package helps to collect error, and to report the collected errors together as an `ExceptionGroup`.

## Installation

```console
pip install errorcollector
```

errorcollector 2.0.0 and later require Python 3.11 or later, since they use `ExceptionGroup`.
On older Python, use errorcollector 1.x.

## Usage

### MultipleErrorCollector

Let's say, there are data model which has two properties.
Before process this data model, we want to validate properties.

Ex:

```python
from collections.abc import Callable
from typing import Any

from errorcollector import MultipleErrorCollector
from yourproduct.exceptions import ConvertError


class PostDataModel:
    def __init__(self, property_a_string: str, property_b_string: str) -> None:
        self._property_a_string = property_a_string
        self._property_b_string = property_b_string
        self.list_error: list[ConvertError] = []

    def validate(self) -> None:
        self.stock_convert_error(
            lambda: self.property_a_int,
            f"Property string A couldn't be converted to integer. Property string = {self._property_a_string}",
        )
        self.stock_convert_error(
            lambda: self.property_b_int,
            f"Property string B couldn't be converted to integer. Property string = {self._property_b_string}",
        )

    def stock_convert_error(self, method: Callable[[], Any], message: str) -> None:
        with MultipleErrorCollector(ConvertError, message, self.list_error):
            method()

    @property
    def property_a_int(self) -> int:
        """May raise ValueError"""
        return int(self._property_a_string)

    @property
    def property_b_int(self) -> int:
        """May raise ValueError"""
        return int(self._property_b_string)
```

When we call method `validate()`, even if `ValueError` occurs,
the exception is not raised and execution does not stop.

When `method()` in method `stock_convert_error()` raises `ValueError`,
`ConvertError` which is set raised `ValueError` into `__cause__` is appended
into property `self.list_error`.
Every `MultipleErrorCollector` which receives the same list appends to it,
so the errors can be collected across several methods and properties.

### Reporting collected errors as an ExceptionGroup

`build_group()` builds an `ExceptionGroup` from the collected errors,
so that we can raise all of them at once after all validations have run:

```python
from errorcollector import build_group

model = PostDataModel("1", "b")
model.validate()
group = build_group("Invalid post data", model.list_error)
if group is not None:
    raise group
```

`build_group()` returns `None` when no error was collected,
since `ExceptionGroup` can't be created from an empty sequence.

The caller can handle the errors by the `except*` syntax:

```python
try:
    process(model)
except* ConvertError as group:
    for error in group.exceptions:
        print(error, error.__cause__)
```

Since it is a standard `ExceptionGroup`, we get the following all features without writing our own group exception:

- The traceback shows every collected error together with its `__cause__`, the original `ValueError`
- `.exceptions` gives the collected errors
- `split()` / `subgroup()` and `except*` filter the errors by type

#### Using a subclass of ExceptionGroup

When the group needs its own class, pass `factory`, a callable which receives the message and the errors.
A subclass of `ExceptionGroup` itself can be passed as it is.
When the subclass carries extra data, pass a function which binds the extra data:

```python
group = build_group(
    "Invalid record",
    list_error,
    lambda message, errors: InvalidRecordError(message, errors, handler),
)
```

`ExceptionGroup` requires such a subclass to override `__new__()` and `derive()`,
so that `split()` / `subgroup()` keep the extra data:

```python
from collections.abc import Sequence
from typing import Self


class InvalidRecordError(ExceptionGroup[ConvertError]):
    def __new__(cls, message: str, errors: Sequence[ConvertError], handler: Handler) -> Self:
        instance = super().__new__(cls, message, errors)
        instance.handler = handler
        return instance

    def derive(self, errors: Sequence[ConvertError]) -> "InvalidRecordError":
        return InvalidRecordError(self.message, errors, self.handler)
```

To pass mypy strict, `derive()` needs to follow the overloads of `BaseExceptionGroup.derive()`.
See [`GroupForTestError` in tests](https://github.com/yukihiko-shinoda/error-collector/blob/main/tests/testlibraries/exceptions.py)
for a fully typed example.

### SingleErrorCollector

This is single version of Error Collector.
This may be useful in case when need to handle
multiple cases and singular cases in an integrated method by polymorphism.

Ex:

```python
from collections.abc import Callable
from typing import Any

from errorcollector import SingleErrorCollector
from yourproduct.exceptions import ConvertError


class PostDataModel:
    def __init__(self, property_string: str) -> None:
        self._property_string = property_string
        self.convert_error: ConvertError | None = None

    def validate(self) -> bool:
        self.stock_convert_error(
            lambda: self.property_int,
            f"Property string couldn't be converted to integer. Property string = {self._property_string}",
        )
        return self.convert_error is None

    def stock_convert_error(self, method: Callable[[], Any], message: str) -> None:
        error_collector = SingleErrorCollector(ConvertError, message)
        with error_collector:
            method()
        self.convert_error = error_collector.error

    @property
    def property_int(self) -> int:
        """May raise ValueError"""
        return int(self._property_string)
```
