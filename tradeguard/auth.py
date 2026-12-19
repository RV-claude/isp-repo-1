"""Who is asking. Supabase sign-in tokens (HS256 JWT) are verified with the project's JWT secret.

The secret comes from the host's environment (SUPABASE_JWT_SECRET) and is never stored in the repo. With no
secret set, the API runs in open mode for one local user: fine on a laptop, not for a public site.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import time


class AuthError(Exception):
    pass


def _b64(part: str) -> bytes:
    return base64.urlsafe_b64decode(part + "=" * (-len(part) % 4))


def verify(token: str, secret: str, now: float | None = None, audience: str = "authenticated") -> dict:
    """Return the token's claims, or raise AuthError."""
    try:
        head_b64, body_b64, sig_b64 = token.split(".")
        head = json.loads(_b64(head_b64))
        claims = json.loads(_b64(body_b64))
        sig = _b64(sig_b64)
    except (ValueError, TypeError) as err:
        raise AuthError("Malformed token.") from err
    if head.get("alg") != "HS256":  # never accept "none" or a different algorithm than the one we verify
        raise AuthError("Unsupported token type.")
    good = hmac.new(secret.encode(), f"{head_b64}.{body_b64}".encode(), hashlib.sha256).digest()
    if not hmac.compare_digest(good, sig):
        raise AuthError("Bad signature.")
    t = time.time() if now is None else now
    if not isinstance(claims.get("exp"), (int, float)) or claims["exp"] <= t:
        raise AuthError("Token expired.")
    aud = claims.get("aud")
    if audience and aud != audience and audience not in (aud if isinstance(aud, list) else []):
        raise AuthError("Wrong audience.")
    if not isinstance(claims.get("sub"), str) or not claims["sub"]:
        raise AuthError("No user in token.")
    return claims
