from __future__ import annotations

from typing import Protocol, Optional
from datetime import datetime
from dataclasses import dataclass

@dataclass
class Credential:
    subject: str
    token: str
    expires_at: datetime
    
    @property
    def is_expired(self) -> bool:
        # Implementation depends on timezone awareness of expires_at
        # Assuming UTC for now as per implementation
        from datetime import timezone
        return datetime.now(timezone.utc) >= self.expires_at

class SecretStore(Protocol):
    def put(self, key: str, value: str) -> None:
        ...

    def get(self, key: str) -> str:
        ...

    def delete(self, key: str) -> None:
        ...

class CredentialIssuer(Protocol):
    def issue(self, subject: str) -> Credential:
        ...

class CredentialValidator(Protocol):
    def validate(self, cred: Credential, expected_subject: Optional[str] = None) -> bool:
        ...
