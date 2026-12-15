"""Sign Google-style ID tokens with a throwaway RSA key, for tests."""

import time
from typing import Any

import jwt
from cryptography.hazmat.primitives.asymmetric import rsa
from jwt.algorithms import RSAAlgorithm

KID = "test-key-1"
CLIENT_ID = "test-client.apps.googleusercontent.com"

_private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)


def jwks() -> dict[str, Any]:
    public = RSAAlgorithm.to_jwk(_private_key.public_key(), as_dict=True)
    public.update({"kid": KID, "alg": "RS256", "use": "sig"})
    return {"keys": [public]}


def id_token(**overrides: Any) -> str:
    now = int(time.time())
    claims: dict[str, Any] = {
        "iss": "https://accounts.google.com",
        "aud": CLIENT_ID,
        "sub": "1234567890",
        "email": "Mint@Example.com",
        "email_verified": True,
        "name": "Mint",
        "iat": now,
        "exp": now + 600,
    }
    claims.update(overrides)
    return jwt.encode(claims, _private_key, algorithm="RS256", headers={"kid": KID})
