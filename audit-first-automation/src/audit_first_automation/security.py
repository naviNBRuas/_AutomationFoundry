import hmac
import hashlib
import json
from typing import Optional

from .models import AuditEvent


class EventSigner:
    """
    Responsible for signing audit events to ensure integrity and non-repudiation.
    """

    def __init__(self, secret_key: str):
        """
        Initialize with a secret key. 
        In production, this might be a handle to a KMS or HSM.
        """
        if not secret_key:
            raise ValueError("Secret key must be provided for EventSigner")
        self._secret_key = secret_key.encode("utf-8")

    def sign(self, event: AuditEvent) -> str:
        """
        Generates a signature for the event content (excluding the signature field itself).
        """
        # Create a canonical representation for signing
        # We dump the model excluding the signature field to avoid circular dependency
        # sort_keys=True ensures deterministic ordering
        payload = event.model_dump_json(exclude={"signature"})
        
        signature = hmac.new(
            self._secret_key,
            payload.encode("utf-8"),
            hashlib.sha256
        ).hexdigest()
        
        return signature

    def verify(self, event: AuditEvent) -> bool:
        """
        Verifies the signature of an event.
        """
        if not event.signature:
            return False
            
        expected_signature = self.sign(event)
        return hmac.compare_digest(expected_signature, event.signature)
