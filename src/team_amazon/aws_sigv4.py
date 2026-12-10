"""Minimal AWS Signature Version 4 signing for Amazon SP-API requests.

The signer is intentionally dependency-free so the self-hosted deployment does
not need the AWS SDK just to authenticate SP-API calls.  It signs the request
already prepared by httpx and never logs credentials.
"""

from __future__ import annotations

import hashlib
import hmac
from datetime import datetime, timezone
from typing import MutableMapping
from urllib.parse import urlsplit


def _hmac(key: bytes, value: str) -> bytes:
    return hmac.new(key, value.encode("utf-8"), hashlib.sha256).digest()


def _canonical_query(query: str) -> str:
    # httpx has already encoded the query string.  Preserve its byte-level
    # representation, which is what the request will actually send.
    return query


def sign_request(request, *, access_key: str, secret_key: str, region: str,
                 service: str = "execute-api", session_token: str | None = None,
                 now: datetime | None = None) -> None:
    """Mutate an httpx request with AWS SigV4 headers.

    ``x-amz-access-token`` is deliberately included in the signed headers so
    a proxy cannot substitute a different Selling Partner access token.
    """
    if not access_key or not secret_key or not region or not service:
        raise ValueError("sigv4_credentials_required")
    now = now or datetime.now(timezone.utc)
    if now.tzinfo is None:
        now = now.replace(tzinfo=timezone.utc)
    now = now.astimezone(timezone.utc)
    amz_date = now.strftime("%Y%m%dT%H%M%SZ")
    date_stamp = now.strftime("%Y%m%d")

    parsed = urlsplit(str(request.url))
    host = parsed.netloc
    request.headers["host"] = host
    request.headers["x-amz-date"] = amz_date
    if session_token:
        request.headers["x-amz-security-token"] = session_token

    body = request.content or b""
    payload_hash = hashlib.sha256(body).hexdigest()
    request.headers["x-amz-content-sha256"] = payload_hash
    headers: MutableMapping[str, str] = {
        key.lower(): " ".join(str(value).strip().split())
        for key, value in request.headers.items()
        if key.lower() in {"host", "x-amz-date", "x-amz-content-sha256", "x-amz-access-token", "x-amz-security-token"}
    }
    signed_headers = ";".join(sorted(headers))
    canonical_headers = "".join(f"{key}:{headers[key]}\n" for key in sorted(headers))
    canonical_request = "\n".join([
        request.method.upper(), parsed.path or "/", _canonical_query(parsed.query),
        canonical_headers, signed_headers, payload_hash,
    ])
    credential_scope = f"{date_stamp}/{region}/{service}/aws4_request"
    string_to_sign = "\n".join([
        "AWS4-HMAC-SHA256", amz_date, credential_scope,
        hashlib.sha256(canonical_request.encode("utf-8")).hexdigest(),
    ])
    k_date = _hmac(("AWS4" + secret_key).encode("utf-8"), date_stamp)
    k_region = _hmac(k_date, region)
    k_service = _hmac(k_region, service)
    signing_key = _hmac(k_service, "aws4_request")
    signature = hmac.new(signing_key, string_to_sign.encode("utf-8"), hashlib.sha256).hexdigest()
    request.headers["authorization"] = (
        f"AWS4-HMAC-SHA256 Credential={access_key}/{credential_scope}, "
        f"SignedHeaders={signed_headers}, Signature={signature}"
    )


__all__ = ["sign_request"]
