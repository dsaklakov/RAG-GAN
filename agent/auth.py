import hashlib
import hmac
import os
import secrets
import streamlit as st

from persistence.db import add_user, get_user_hash


def _secret() -> str:
    return st.secrets.get("AUTH_SECRET_KEY", os.getenv("AUTH_SECRET_KEY", "dev-auth-secret"))


def _hash_password(username: str, password: str) -> str:
    salted = f"{username}:{password}:{_secret()}".encode("utf-8")
    return hashlib.sha256(salted).hexdigest()


def signup(username: str, password: str) -> bool:
    return add_user(username.strip(), _hash_password(username.strip(), password))


def login(username: str, password: str) -> bool:
    stored = get_user_hash(username.strip())
    if not stored:
        return False
    provided = _hash_password(username.strip(), password)
    return hmac.compare_digest(stored, provided)


def generate_session_token() -> str:
    return secrets.token_urlsafe(32)
