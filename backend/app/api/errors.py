"""One shape for every error we raise: {"detail": {"code": ..., "message": ...}}.

`code` is for the frontend to branch on; `message` is for people to read.
"""

from collections.abc import Mapping

from fastapi import HTTPException


def api_error(
    status_code: int, code: str, message: str, headers: Mapping[str, str] | None = None
) -> HTTPException:
    return HTTPException(
        status_code=status_code, detail={"code": code, "message": message}, headers=headers
    )
