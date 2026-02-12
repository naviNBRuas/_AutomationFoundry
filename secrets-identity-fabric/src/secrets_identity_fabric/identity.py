from __future__ import annotations

import secrets
from datetime import datetime, timedelta, timezone
from typing import Optional

from .interfaces import Credential, CredentialIssuer as ICredentialIssuer, CredentialValidator as ICredentialValidator


class CredentialIssuer(ICredentialIssuer):
    """Issues short-lived credentials for workloads (demo-grade)."""

    def __init__(self, ttl_seconds: int = 300) -> None:
        self.ttl = ttl_seconds

    def issue(self, subject: str) -> Credential:
        now = datetime.now(timezone.utc)
        # Use cryptographically strong random token
        token = secrets.token_urlsafe(32)
        return Credential(subject=subject, token=token, expires_at=now + timedelta(seconds=self.ttl))


class CredentialValidator(ICredentialValidator):
    def validate(self, cred: Credential, expected_subject: Optional[str] = None) -> bool:
        if cred.is_expired:
            return False
        if expected_subject and cred.subject != expected_subject:
            return False
        return True
