import pytest
from pydantic import ValidationError

from app.config import Settings


@pytest.mark.parametrize("secret", ["short", "generate-with-python--c-and-some-more-padding"])
def test_weak_jwt_secret_rejected_without_leaking_it(secret: str) -> None:
    with pytest.raises(ValidationError) as error:
        Settings(
            database_url="postgresql://x", rawg_api_key="k", tmdb_api_key="k", jwt_secret=secret
        )
    assert "JWT_SECRET" in str(error.value)
    assert secret not in str(error.value)
