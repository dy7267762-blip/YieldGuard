import os
import time
from contextlib import asynccontextmanager
from typing import Annotated

import jwt
import psycopg
from psycopg.rows import dict_row
from pwdlib import PasswordHash
from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from pydantic import BaseModel

router = APIRouter(tags=["Session"])
passwords = PasswordHash.recommended()
bearer = OAuth2PasswordBearer(tokenUrl="token")
secret = os.environ["JWT_SECRET"]
if len(secret) < 32:
    raise RuntimeError("JWT_SECRET must contain at least 32 characters")


def connect():
    return psycopg.connect(row_factory=dict_row, connect_timeout=5)


def database():
    with connect() as db:
        yield db


DB = Annotated[psycopg.Connection, Depends(database)]


class User(BaseModel):
    id: int
    username: str
    role: str


class Session(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: User


@asynccontextmanager
async def startup(app):
    with connect() as db:
        for role in ["engineer", "manager"]:
            password = os.environ[role.upper() + "_PASSWORD"]
            if len(password) < 10:
                raise RuntimeError("Use at least 10 characters for each demo password")
            db.execute(
                """INSERT INTO users(username,role,password_hash) VALUES (%s,%s,%s)
                          ON CONFLICT(username) DO UPDATE SET password_hash=excluded.password_hash""",
                (role, role, passwords.hash(password)),
            )
    yield


@router.post("/token")
def login(db: DB, form: Annotated[OAuth2PasswordRequestForm, Depends()]) -> Session:
    user = db.execute("SELECT * FROM users WHERE username=%s", (form.username,)).fetchone()
    if not user or not passwords.verify(form.password, user["password_hash"]):
        raise HTTPException(401, "Incorrect username or password")
    token = jwt.encode(
        {"sub": str(user["id"]), "exp": int(time.time()) + 4 * 3600}, secret, algorithm="HS256"
    )
    return Session(access_token=token, user=User(**user))


def current(db: DB, token: Annotated[str, Depends(bearer)]) -> User:
    try:
        uid = int(
            jwt.decode(token, secret, algorithms=["HS256"], options={"require": ["exp", "sub"]})[
                "sub"
            ]
        )
    except (jwt.InvalidTokenError, ValueError):
        raise HTTPException(401, "Please sign in again")
    row = db.execute("SELECT id,username,role FROM users WHERE id=%s", (uid,)).fetchone()
    if not row:
        raise HTTPException(401, "Account not found")
    return User(**row)


Actor = Annotated[User, Depends(current)]


def require(role):
    def check(user: Actor):
        if user.role != role:
            raise HTTPException(403, f"Only a {role} may perform this action")
        return user

    return check


Engineer = Annotated[User, Depends(require("engineer"))]
Manager = Annotated[User, Depends(require("manager"))]
