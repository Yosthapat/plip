"""Google Identity Services: check an ID token against Google's public keys."""

import time
from dataclasses import dataclass
from typing import Any

import httpx
import jwt

from app.auth.const import GOOGLE_CERTS_TTL_SECONDS, GOOGLE_CERTS_URL, GOOGLE_ISSUERS

HTTP_TIMEOUT_SECONDS = 10.0


class GoogleTokenError(Exception):
    """The ID token is malformed, expired, for another app or not verified."""


class GoogleUnavailableError(Exception):
    """Google's public keys could not be fetched."""


@dataclass(frozen=True)
class GoogleIdentity:
    email: str
    name: str | None


_certs: dict[str, Any] = {"keys": None, "expires_at": 0.0}


def clear_certs_cache() -> None:
    _certs["keys"] = None
    _certs["expires_at"] = 0.0


async def _google_keys() -> jwt.PyJWKSet:
    keys = _certs["keys"]
    if isinstance(keys, jwt.PyJWKSet) and time.monotonic() < float(_certs["expires_at"]):
        return keys
    try:
        async with httpx.AsyncClient(timeout=HTTP_TIMEOUT_SECONDS) as client:
            response = await client.get(GOOGLE_CERTS_URL)
            response.raise_for_status()
            key_set = jwt.PyJWKSet.from_dict(response.json())
    except (httpx.HTTPError, ValueError, jwt.PyJWKSetError) as exc:
        raise GoogleUnavailableError(str(exc)) from exc
    _certs["keys"] = key_set
    _certs["expires_at"] = time.monotonic() + GOOGLE_CERTS_TTL_SECONDS
    return key_set


async def verify_google_id_token(token: str, client_id: str) -> GoogleIdentity:
    try:
        kid = jwt.get_unverified_header(token).get("kid")
    except jwt.PyJWTError as exc:
        raise GoogleTokenError("malformed token") from exc

    key_set = await _google_keys()
    key = next((k for k in key_set.keys if k.key_id == kid), None)
    if key is None:
        clear_certs_cache()  # Google may have rotated its keys; refetch next time.
        raise GoogleTokenError("unknown signing key")

    try:
        claims: dict[str, Any] = jwt.decode(
            token,
            key=key,
            algorithms=["RS256"],
            audience=client_id,
            options={"require": ["exp", "iat", "iss", "aud", "sub", "email"]},
        )
    except jwt.PyJWTError as exc:
        raise GoogleTokenError(str(exc)) from exc

    if claims.get("iss") not in GOOGLE_ISSUERS:
        raise GoogleTokenError("wrong issuer")
    if claims.get("email_verified") is not True:
        raise GoogleTokenError("email not verified")

    name = claims.get("name")
    return GoogleIdentity(email=str(claims["email"]).lower(), name=str(name) if name else None)
