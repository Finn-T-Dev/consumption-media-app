"""One shape for every error we raise: {"detail": {"code": ..., "message": ...}}.

`code` is for the frontend to branch on; `message` is for people to read.
"""

from collections.abc import Iterator, Mapping
from contextlib import contextmanager

from fastapi import HTTPException, status

from app.media import MediaType
from app.providers import ProviderError, ProviderNotFoundError


def api_error(
    status_code: int, code: str, message: str, headers: Mapping[str, str] | None = None
) -> HTTPException:
    return HTTPException(
        status_code=status_code, detail={"code": code, "message": message}, headers=headers
    )


# The rest is shared by the search and details endpoints of every media type.


@contextmanager
def provider_errors(media_type: MediaType, not_found: HTTPException) -> Iterator[None]:
    """Turn any failure of an external database inside the `with` block into an HTTP error."""
    try:
        yield
    except ProviderNotFoundError:
        raise not_found from None
    except ProviderError:
        raise api_error(
            status.HTTP_502_BAD_GATEWAY,
            f"{media_type}_database_unavailable",
            f"The {media_type} database isn't responding. Please try again later.",
        ) from None


def media_not_found(media_type: MediaType) -> HTTPException:
    return api_error(
        status.HTTP_404_NOT_FOUND,
        f"{media_type}_not_found",
        f"We couldn't find that {media_type}.",
    )


def page_not_found() -> HTTPException:
    return api_error(
        status.HTTP_404_NOT_FOUND, "page_not_found", "There are no results on this page."
    )


def check_year_range(year_from: int | None, year_to: int | None) -> None:
    if year_from and year_to and year_from > year_to:
        raise api_error(
            status.HTTP_400_BAD_REQUEST,
            "invalid_year_range",
            'The "from" year must not be after the "to" year.',
        )
