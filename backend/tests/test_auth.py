from datetime import datetime
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.models import Base, User, InstitutionalAPIKey
from app.auth import (
    hash_password, verify_password, create_access_token, decode_access_token,
    authenticate_user, generate_api_key, verify_api_key,
)


@pytest.fixture
def db_session():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine)
    session = Session()
    yield session
    session.close()


def test_password_hash_and_verify_roundtrip():
    hashed = hash_password("correct-horse-battery-staple")
    assert verify_password("correct-horse-battery-staple", hashed) is True
    assert verify_password("wrong-password", hashed) is False


def test_password_hash_never_stores_plaintext():
    hashed = hash_password("my-secret-password")
    assert "my-secret-password" not in hashed


def test_jwt_create_and_decode_roundtrip():
    token = create_access_token(username="admin", role="admin")
    payload = decode_access_token(token)
    assert payload is not None
    assert payload["sub"] == "admin"
    assert payload["role"] == "admin"


def test_jwt_decode_rejects_garbage_token():
    assert decode_access_token("not.a.real.token") is None


def test_jwt_decode_rejects_tampered_token():
    token = create_access_token(username="admin", role="admin")
    tampered = token[:-4] + "abcd"
    assert decode_access_token(tampered) is None


def test_authenticate_user_success(db_session):
    db_session.add(User(username="admin", hashed_password=hash_password("secret123"), role="admin"))
    db_session.commit()

    user = authenticate_user(db_session, "admin", "secret123")
    assert user is not None
    assert user.username == "admin"


def test_authenticate_user_wrong_password(db_session):
    db_session.add(User(username="admin", hashed_password=hash_password("secret123"), role="admin"))
    db_session.commit()

    user = authenticate_user(db_session, "admin", "wrong-password")
    assert user is None


def test_authenticate_user_unknown_username(db_session):
    user = authenticate_user(db_session, "nobody", "whatever")
    assert user is None


def test_authenticate_user_inactive_account_rejected(db_session):
    db_session.add(User(username="disabled", hashed_password=hash_password("secret123"),
                         role="admin", is_active=False))
    db_session.commit()

    user = authenticate_user(db_session, "disabled", "secret123")
    assert user is None


# --- Institutional API keys ---------------------------------------------

def test_generate_api_key_returns_plaintext_and_hash():
    plaintext, key_hash = generate_api_key()
    assert plaintext.startswith("apix_")
    assert key_hash != plaintext
    assert len(key_hash) == 64  # sha256 hex digest length


def test_verify_api_key_accepts_valid_key(db_session):
    plaintext, key_hash = generate_api_key()
    db_session.add(InstitutionalAPIKey(key_hash=key_hash, organization="NSO"))
    db_session.commit()

    record = verify_api_key(db_session, plaintext)
    assert record is not None
    assert record.organization == "NSO"


def test_verify_api_key_rejects_invalid_key(db_session):
    plaintext, key_hash = generate_api_key()
    db_session.add(InstitutionalAPIKey(key_hash=key_hash, organization="NSO"))
    db_session.commit()

    record = verify_api_key(db_session, "apix_totally-wrong-key")
    assert record is None


def test_verify_api_key_rejects_deactivated_key(db_session):
    plaintext, key_hash = generate_api_key()
    db_session.add(InstitutionalAPIKey(key_hash=key_hash, organization="RBI", is_active=False))
    db_session.commit()

    record = verify_api_key(db_session, plaintext)
    assert record is None


def test_verify_api_key_tracks_usage(db_session):
    plaintext, key_hash = generate_api_key()
    db_session.add(InstitutionalAPIKey(key_hash=key_hash, organization="NSO"))
    db_session.commit()

    verify_api_key(db_session, plaintext)
    verify_api_key(db_session, plaintext)

    record = db_session.query(InstitutionalAPIKey).filter_by(organization="NSO").first()
    assert record.request_count == 2
    assert record.last_used_at is not None
