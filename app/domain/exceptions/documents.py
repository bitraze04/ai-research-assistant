from app.domain.exceptions.application_exception import ApplicationException, ConflictError


class DocumentTooLargeError(ApplicationException):
    status_code = 413
    code = "document_too_large"
    message = "Document exceeds the maximum allowed size."


class UnsupportedDocumentError(ApplicationException):
    status_code = 415
    code = "unsupported_document"
    message = "Unsupported file type."


class InvalidDocumentError(ApplicationException):
    status_code = 422
    code = "invalid_document"
    message = "The document can't be accepted."


class DuplicateDocumentError(ConflictError):
    code = "duplicate_document"


class DocumentParseError(Exception):
    """The file can't be used. The message is shown to the user."""


class EmbeddingError(Exception):
    """Embeddings could not be produced. The message is safe to show."""
