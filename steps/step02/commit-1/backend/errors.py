"""Errors the study rules raise. Each one carries the HTTP status the client receives."""


class AppError(Exception):
    """Base class for an error that is safe to show to the student."""

    status = 400


class ValidationError(AppError):
    """The request breaks a rule, such as an empty title or an invalid date."""


class DuplicateRecordError(ValidationError):
    """The record already exists, such as a second account with the same email."""


class NotFoundError(AppError):
    """The record does not exist in the signed-in student's account."""

    status = 404


class AuthenticationError(AppError):
    """The student is not signed in, or the sign-in details are wrong."""

    status = 401


class ForbiddenError(AppError):
    """The request came from another website."""

    status = 403
