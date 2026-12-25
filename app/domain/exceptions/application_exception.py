"""Errors the application raises on purpose. The API turns them into responses."""


class ApplicationException(Exception):
    status_code: int = 400
    code: str = "bad_request"
    message: str = "Bad request."

    def __init__(self, message: str | None = None, headers: dict[str, str] | None = None):
        self.message = message or self.message
        self.headers = headers
        super().__init__(self.message)


class NotFoundError(ApplicationException):
    status_code = 404
    code = "not_found"
    message = "Resource not found."


class ConflictError(ApplicationException):
    status_code = 409
    code = "conflict"
    message = "Resource conflict."


class AuthenticationError(ApplicationException):
    status_code = 401
    code = "not_authenticated"
    message = "Could not validate credentials."

    def __init__(self, message: str | None = None):
        super().__init__(message, headers={"WWW-Authenticate": "Bearer"})


class PermissionDeniedError(ApplicationException):
    status_code = 403
    code = "permission_denied"
    message = "You do not have permission to perform this action."
