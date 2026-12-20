"""Who is asking. Supabase sign-in tokens are checked one of two ways.

- With SUPABASE_JWT_SECRET, an HS256 token is verified locally (older Supabase projects).
- With SUPABASE_URL and SUPABASE_ANON_KEY, Supabase itself is asked who the token belongs to. This works for
  every token type, including the newer asymmetric signing keys that the standard library cannot verify.

Secrets come from the host's environment and are never stored in the repo (the anon key is public by design).
With neither set, the API runs in open mode for one local user: fine on a laptop, not for a public site.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import time
import urllib.request
from collections.abc import Callable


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


def _fetch_user(url: str, anon_key: str, token: str) -> dict:
    hdrs = {"apikey": anon_key, "Authorization": f"Bearer {token}"}
    req = urllib.request.Request(f"{url}/auth/v1/user", headers=hdrs)
    with urllib.request.urlopen(req, timeout=8) as resp:  # noqa: S310 (operator-set https URL)
        return json.loads(resp.read())


# token hash -> (user, valid until): a short cache so each request is not a round trip to Supabase
_seen: dict[str, tuple[str, float]] = {}


def identify(token: str, *, secret: str = "", url: str = "", anon_key: str = "", now: float | None = None,
             fetch: Callable[[str, str, str], dict] = _fetch_user) -> str:
    """Return the user id for a token, or raise AuthError."""
    t = time.time() if now is None else now
    if secret:
        try:
            return verify(token, secret, t)["sub"]
        except AuthError as err:
            if not url or "Unsupported token type" not in str(err):
                raise
    if not (url and anon_key):
        raise AuthError("Login is not set up on this server.")
    key = hashlib.sha256(token.encode()).hexdigest()
    hit = _seen.get(key)
    if hit and hit[1] > t:
        return hit[0]
    try:
        user = fetch(url, anon_key, token).get("id")
    except Exception as err:  # noqa: BLE001 (any failure to confirm means no access)
        raise AuthError("Could not confirm this login.") from err
    if not isinstance(user, str) or not user:
        raise AuthError("Could not confirm this login.")
    if len(_seen) > 1000:
        _seen.clear()
    _seen[key] = (user, t + 60)
    return user
