"""Refuse oversized requests while they are still arriving."""

from starlette.exceptions import HTTPException
from starlette.types import ASGIApp, Message, Receive, Scope, Send

OVERHEAD_BYTES = 64 * 1024  # multipart boundaries and headers around the file


class BodySizeLimitMiddleware:
    def __init__(self, app: ASGIApp, max_file_bytes: int):
        self.app = app
        self.limit = max_file_bytes + OVERHEAD_BYTES
        self.message = f"The file is larger than the {max_file_bytes // (1024 * 1024)} MB limit."

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        received = 0

        async def limited() -> Message:
            nonlocal received
            message = await receive()
            if message["type"] == "http.request":
                received += len(message.get("body", b""))
                if received > self.limit:
                    # Raised inside the app's body parsing, so the normal
                    # error handlers turn it into a 413 response.
                    raise HTTPException(413, self.message)
            return message

        await self.app(scope, limited, send)
