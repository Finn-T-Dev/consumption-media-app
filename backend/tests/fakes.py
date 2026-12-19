import json
from collections.abc import Callable

import httpx


class FakeService:
    """Stands in for RAWG's or TMDB's server: set the reply, then inspect `request`."""

    def __init__(self) -> None:
        self.reply: Callable[[], httpx.Response] = lambda: httpx.Response(500)
        self.request: httpx.Request | None = None

    def returns(self, body: object, status: int = 200) -> None:
        self.reply = lambda: httpx.Response(status, content=json.dumps(body))

    def handle(self, request: httpx.Request) -> httpx.Response:
        self.request = request
        return self.reply()

    @property
    def params(self) -> dict[str, str]:
        assert self.request is not None
        return dict(self.request.url.params)

    @property
    def path(self) -> str:
        assert self.request is not None
        return self.request.url.path
