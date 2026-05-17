from __future__ import annotations

from collections.abc import Callable

from fastapi import Depends, Header, HTTPException, Request, status

from electronics_sales.domain.exceptions import (
    AuthenticationError,
    AuthorizationError,
    NotFoundError,
)
from electronics_sales.domain.models import Role, User
from electronics_sales.repositories import InMemoryStore
from electronics_sales.security import decode_token, ensure_role


def get_store(request: Request) -> InMemoryStore:
    return request.app.state.store


def current_user(
    store: InMemoryStore = Depends(get_store), authorization: str | None = Header(default=None)
) -> User:
    if authorization is None or not authorization.lower().startswith("bearer "):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing bearer token")
    token = authorization.split(" ", 1)[1]
    try:
        payload = decode_token(token)
        return store.get_user(str(payload["sub"]))
    except (AuthenticationError, NotFoundError) as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(exc)) from exc


def require_roles(*roles: Role) -> Callable[[User], User]:
    allowed = set(roles)

    def dependency(user: User = Depends(current_user)) -> User:
        try:
            ensure_role(user, allowed)
        except AuthorizationError as exc:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
        return user

    return dependency
