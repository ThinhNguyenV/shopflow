from typing import Protocol

from app.core.security import (
    InvalidTokenError,
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)
from app.modules.auth.models import User
from app.modules.auth.schemas import UserCreate


class UserAlreadyExistsError(Exception):
    pass


class InvalidCredentialsError(Exception):
    pass


class InactiveUserError(Exception):
    pass


class PermissionDeniedError(Exception):
    pass


class UserRepositoryProtocol(Protocol):
    def get(self, user_id: int) -> User | None:
        ...

    def get_by_email(self, email: str) -> User | None:
        ...

    def create(self, user_in: UserCreate, password_hash: str) -> User:
        ...


class AuthService:
    def __init__(self, repository: UserRepositoryProtocol) -> None:
        self.repository = repository

    def register_user(self, user_in: UserCreate) -> User:
        normalized_email = user_in.email.strip().lower()
        if self.repository.get_by_email(normalized_email) is not None:
            raise UserAlreadyExistsError("A user with this email already exists.")

        clean_user = user_in.model_copy(update={"email": normalized_email})
        return self.repository.create(clean_user, hash_password(user_in.password))

    def authenticate_user(self, email: str, password: str) -> User:
        user = self.repository.get_by_email(email.strip().lower())
        if user is None or not verify_password(password, user.password_hash):
            raise InvalidCredentialsError("Email or password is incorrect.")

        if not user.is_active:
            raise InactiveUserError("User is inactive.")

        return user

    def create_token_for_user(self, user: User) -> str:
        return create_access_token(subject=str(user.id), role=user.role)

    def get_user_from_token(self, token: str) -> User:
        try:
            payload = decode_access_token(token)
            user_id = int(payload.get("sub", ""))
        except (InvalidTokenError, ValueError):
            raise InvalidCredentialsError("Token is invalid.") from None

        user = self.repository.get(user_id)
        if user is None:
            raise InvalidCredentialsError("Token user no longer exists.")

        if not user.is_active:
            raise InactiveUserError("User is inactive.")

        return user

    def require_admin(self, user: User) -> User:
        if user.role != "admin":
            raise PermissionDeniedError("Admin permission is required.")
        return user
