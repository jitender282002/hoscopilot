from __future__ import annotations

from passlib.context import CryptContext

pwd_context = CryptContext(
    schemes=["argon2", "bcrypt"],
    deprecated="auto",
    argon2__memory_cost=194560,
    argon2__time_cost=4,
    argon2__parallelism=8,
)
