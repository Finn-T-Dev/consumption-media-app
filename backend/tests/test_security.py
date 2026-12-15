from app.security import generate_temporary_password, hash_password, verify_password


def test_hash_is_not_the_password_and_verifies() -> None:
    hashed = hash_password("correct horse")
    assert hashed != "correct horse"
    assert verify_password("correct horse", hashed)
    assert not verify_password("wrong", hashed)


def test_verify_handles_garbage_hash() -> None:
    assert not verify_password("anything", "not-a-real-hash")


def test_temporary_passwords_are_random() -> None:
    assert generate_temporary_password() != generate_temporary_password()
