import pytest

from app.core.security import InvalidTokenError, decode_access_token, hash_password, verify_password
from app.modules.auth.models import User
from app.modules.auth.schemas import UserCreate
from app.modules.auth.service import (
    AuthService,
    InvalidCredentialsError,
    PermissionDeniedError,
    UserAlreadyExistsError,
)


class FakeUserRepository:
    def __init__(self) -> None:
        self.users: dict[int, User] = {}
        self.next_id = 1

    def get(self, user_id: int) -> User | None:
        return self.users.get(user_id)

    def get_by_email(self, email: str) -> User | None:
        normalized_email = email.strip().lower()
        return next(
            (user for user in self.users.values() if user.email == normalized_email),
            None,
        )

    def create(self, user_in: UserCreate, password_hash: str) -> User:
        user = User(
            id=self.next_id,
            email=user_in.email.strip().lower(),
            password_hash=password_hash,
            full_name=user_in.full_name,
            role="customer",
            is_active=True,
        )
        self.users[user.id] = user
        self.next_id += 1
        return user


def test_password_hash_is_not_plaintext_and_can_be_verified() -> None:
    password_hash = hash_password("secret-password")

    assert password_hash != "secret-password"
    assert verify_password("secret-password", password_hash) is True
    assert verify_password("wrong-password", password_hash) is False


def test_register_user_hashes_password_and_blocks_duplicate_email() -> None:
    service = AuthService(FakeUserRepository())

    user = service.register_user(
        UserCreate(email="TEST@example.com", password="secret-password", full_name="Test User")
    )

    assert user.email == "test@example.com"
    assert user.password_hash != "secret-password"

    with pytest.raises(UserAlreadyExistsError):
        service.register_user(UserCreate(email="test@example.com", password="another-secret"))


def test_authenticate_user_accepts_correct_password_only() -> None:
    service = AuthService(FakeUserRepository())
    service.register_user(UserCreate(email="user@example.com", password="secret-password"))

    user = service.authenticate_user("user@example.com", "secret-password")

    assert user.email == "user@example.com"

    with pytest.raises(InvalidCredentialsError):
        service.authenticate_user("user@example.com", "wrong-password")


def test_token_identifies_user_and_rejects_tampering() -> None:
    service = AuthService(FakeUserRepository())
    user = service.register_user(UserCreate(email="user@example.com", password="secret-password"))

    token = service.create_token_for_user(user)

    assert service.get_user_from_token(token) == user

    tampered_token = token[:-1] + ("a" if token[-1] != "a" else "b")
    with pytest.raises(InvalidTokenError):
        decode_access_token(tampered_token)


@pytest.mark.parametrize("token", ["not-a-token", "a.b.c"])
def test_decode_access_token_rejects_malformed_tokens(token: str) -> None:
    with pytest.raises(InvalidTokenError):
        decode_access_token(token)


def test_require_admin_rejects_customer_and_accepts_admin() -> None:
    service = AuthService(FakeUserRepository())
    customer = service.register_user(
        UserCreate(email="customer@example.com", password="secret-password")
    )
    admin = service.register_user(UserCreate(email="admin@example.com", password="secret-password"))
    admin.role = "admin"

    with pytest.raises(PermissionDeniedError):
        service.require_admin(customer)

    assert service.require_admin(admin) == admin
