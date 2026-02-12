from typing import Any, Dict, Optional

from .models import AuditEvent
from .security import EventSigner
from .sinks import Sink, StdoutSink


class AuditLogger:
    """
    The main entry point for the audit system.
    """

    def __init__(self, sink: Optional[Sink] = None, signer: Optional[EventSigner] = None) -> None:
        """
        Args:
            sink: Where to send the logs. Defaults to StdoutSink.
            signer: Optional signer to cryptographically sign events.
        """
        self.sink = sink or StdoutSink()
        self.signer = signer

    def log(
        self,
        actor: str,
        action: str,
        subject: str,
        outcome: str,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> AuditEvent:
        """
        Creates, (optionally) signs, and emits an audit event.

        Returns:
            The created AuditEvent object.
        """
        event = AuditEvent(
            actor=actor,
            action=action,
            subject=subject,
            outcome=outcome,
            metadata=metadata or {},
        )

        if self.signer:
            event.signature = self.signer.sign(event)

        self.sink.emit(event)
        return event

    def close(self) -> None:
        """
        Closes the underlying sink.
        """
        self.sink.close()