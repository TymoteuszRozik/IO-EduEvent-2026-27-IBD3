"""Kontrolery REST API modułu 1: AuthRouter, UserRouter, RoleRouter."""
from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.users.dependencies import get_bearer_token, get_current_user, require_admin
from app.users.models import User
from app.users.schemas import (
    PasswordChange,
    RoleResponse,
    RoleUpdate,
    Token,
    UserCreate,
    UserLogin,
    UserResponse,
    UserUpdate,
)
from app.users.services import AuthService, UserService

auth_router = APIRouter(prefix="/auth", tags=["Auth"])
user_router = APIRouter(prefix="/users", tags=["Users"])
role_router = APIRouter(prefix="/roles", tags=["Roles"])


# ---------------- AuthRouter ----------------
@auth_router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def register(data: UserCreate, db: Session = Depends(get_db)):
    return AuthService(db).register_user(data)


@auth_router.post("/login", response_model=Token)
def login(data: UserLogin, db: Session = Depends(get_db)):
    return AuthService(db).login_user(data)


@auth_router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(token: str = Depends(get_bearer_token), db: Session = Depends(get_db)):
    """Unieważnia bieżący token. Klient powinien też usunąć go z pamięci."""
    AuthService(db).logout(token)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# ---------------- UserRouter ----------------
# UWAGA: trasy /users/me muszą być przed /users/{user_id}
@user_router.get("/me", response_model=UserResponse)
def get_me(current_user: User = Depends(get_current_user)):
    return current_user


@user_router.patch("/me", response_model=UserResponse)
def update_me(
    data: UserUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return UserService(db).update_profile(current_user.id, data)


@user_router.put("/me/password", status_code=status.HTTP_204_NO_CONTENT)
def change_my_password(
    data: PasswordChange,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    UserService(db).change_password(current_user.id, data)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@user_router.get("", response_model=list[UserResponse])
def list_users(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    return UserService(db).list_users(skip=skip, limit=limit)


@user_router.get("/{user_id}", response_model=UserResponse)
def get_user(user_id: int, _admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    return UserService(db).get_user(user_id)


@user_router.patch("/{user_id}/role", response_model=UserResponse)
def update_user_role(
    user_id: int,
    data: RoleUpdate,
    _admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    return UserService(db).assign_role(user_id, data.role_id)


# ---------------- RoleRouter ----------------
@role_router.get("", response_model=list[RoleResponse])
def list_roles(_admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    return UserService(db).list_roles()
