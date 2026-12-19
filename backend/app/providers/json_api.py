"""Fetching JSON from an external service: the part that's the same for every provider."""

import logging
from collections.abc import Mapping

import httpx
from pydantic import BaseModel, ValidationError

from app.providers import ProviderError, ProviderNotFoundError

logger = logging.getLogger(__name__)


class JsonApi:
    def __init__(
        self,
        name: str,
        base_url: str,
        auth_params: Mapping[str, str],
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        """`auth_params` holds the API key, and is added to the URL of every request.

        `transport` lets tests supply canned replies instead of using the network.
        """
        self._name = name
        self._auth_params = auth_params
        self._http = httpx.Client(base_url=base_url, timeout=10, transport=transport)

    def get[T: BaseModel](self, path: str, params: Mapping[str, str], model: type[T]) -> T:
        """Fetch `path` and check that the reply looks like `model`."""
        # The API key is part of the URL, so never log the URL or an httpx error's text.
        try:
            response = self._http.get(path, params={**params, **self._auth_params})
        except httpx.HTTPError as exc:
            logger.warning("%s request to %s failed: %s", self._name, path, type(exc).__name__)
            raise ProviderError(f"{self._name} could not be reached") from None
        if response.status_code == httpx.codes.NOT_FOUND:
            raise ProviderNotFoundError
        if response.status_code != httpx.codes.OK:
            # 401 means a bad API key or, for RAWG, that the monthly limit has been used up.
            logger.warning("%s request to %s returned %s", self._name, path, response.status_code)
            raise ProviderError(f"{self._name} returned {response.status_code}")
        try:
            return model.model_validate_json(response.content)
        except ValidationError as exc:
            fields = [error["loc"] for error in exc.errors()]
            logger.warning("%s reply from %s had unexpected fields: %s", self._name, path, fields)
            raise ProviderError(f"{self._name} sent an unexpected reply") from None


def safe_url(url: str | None) -> str | None:
    """The public can edit these databases, so don't pass on links such as "javascript:..."."""
    return url if url and url.lower().startswith(("https://", "http://")) else None
