"""Errors that splitapp raises on purpose."""


class SplitAppError(Exception):
    """Base class for every error in the app."""


class InvalidInputError(SplitAppError):
    """A value given by the user can't be used."""


class NotFoundError(SplitAppError):
    """A member, expense or group doesn't exist."""


class DuplicateError(SplitAppError):
    """Something with the same name already exists."""


class NotSettledError(SplitAppError):
    """The action needs a zero balance first."""


class StorageError(SplitAppError):
    """The data file can't be read or written."""
