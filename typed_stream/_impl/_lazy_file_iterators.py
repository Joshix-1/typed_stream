# Licensed under the EUPL-1.2 or later.
# You may obtain a copy of the licence in all the official languages of the
# European Union at https://joinup.ec.europa.eu/collection/eupl/eupl-text-eupl-12

"""Utilities for lazy iteration over lines of files."""

from __future__ import annotations

import abc
import contextlib
from abc import abstractmethod
from collections.abc import Iterator
from typing import IO, AnyStr, Generic

from ._types import Closeable, PathLikeType, PrettyRepr
from ._typing import Self, override

__all__ = (
    "LazyFileIteratorBytes",
    "LazyFileIteratorStr",
    "LazyFileIteratorRemovingEndsBytes",
    "LazyFileIteratorRemovingEndsStr",
)


class _LazyFileIteratorABC(
    Generic[AnyStr], Iterator[AnyStr], PrettyRepr, Closeable, abc.ABC
):
    """Iterate over a file line by line. Only open it when necessary."""

    path: PathLikeType
    _iterator: Iterator[AnyStr] | None
    _file_object: IO[AnyStr] | None

    __slots__ = ("path", "_iterator", "_file_object")

    def __init__(
        self,
        path: PathLikeType,
        /,
    ) -> None:
        """Create a LazyFileIterator."""
        self.path = path
        self._iterator = None
        self._file_object = None

    @override
    def __iter__(self) -> Self:
        """Return self."""
        return self

    @override
    def __next__(self) -> AnyStr:
        """Get the next line."""
        if self._iterator is None:
            self._file_object = self._open_file()
            self._iterator = iter(self._file_object)

        try:
            return next(self._iterator)
        except StopIteration:
            with contextlib.suppress(Exception):
                self.close()
            raise

    @override
    def _get_args(self) -> tuple[object, ...]:
        return (self.path,)

    @override
    def close(self) -> None:
        """Close the underlying file."""
        if self._file_object:
            self._file_object.close()
            self._file_object = None
            self._iterator = iter(())

    @abstractmethod
    def _open_file(self) -> IO[AnyStr]:
        """Open the underlying file."""


class LazyFileIteratorStr(_LazyFileIteratorABC[str]):
    """Iterate over a file line by line. Only open it when necessary.

    If you only partially iterate the file you have to call .close or use a
    with statement.

    with LazyFileIteratorStr(...) as lfi:
        first_line = next(lfi)
    """

    encoding: str

    __slots__ = ("encoding",)

    @override
    def __init__(
        self,
        path: PathLikeType,
        /,
        encoding: str = "UTF-8",
    ) -> None:
        """Create a LazyFileIteratorBytes."""
        super().__init__(path)
        self.encoding = encoding

    @override
    def _open_file(self) -> IO[str]:
        """Open the underlying file."""
        return open(self.path, "rt", encoding=self.encoding)  # noqa: SIM115


class LazyFileIteratorBytes(_LazyFileIteratorABC[bytes]):
    """Iterate over a file line by line. Only open it when necessary.

    If you only partially iterate the file you have to call .close or use a
    with statement.

    with LazyFileIteratorBytes(...) as lfi:
        first_line = next(lfi)
    """

    __slots__ = ()

    @override
    def __init__(
        self,
        path: PathLikeType,
        /,
    ) -> None:
        """Create a LazyFileIteratorBytes."""
        super().__init__(path)

    @override
    def _open_file(self) -> IO[bytes]:
        """Open the underlying file."""
        return open(self.path, "rb")  # noqa: SIM115


class LazyFileIteratorRemovingEndsStr(LazyFileIteratorStr):
    """The same as LazyFileIteratorStr but it removes line-ends from lines."""

    __slots__ = ()

    @override
    def __next__(self) -> str:
        r"""Return the next line without '\n' in the end."""
        return super().__next__().removesuffix("\n")


class LazyFileIteratorRemovingEndsBytes(LazyFileIteratorBytes):
    """The same as LazyFileIteratorBytes but it removes line-ends from lines."""

    __slots__ = ()

    @override
    def __next__(self) -> bytes:
        r"""Return the next line without '\n' in the end."""
        return super().__next__().removesuffix(b"\n")
