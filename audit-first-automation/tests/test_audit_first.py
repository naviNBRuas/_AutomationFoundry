import json
import os
import tempfile
from datetime import datetime, timezone

import pytest
from pydantic import ValidationError

from audit_first_automation.logger import AuditLogger
from audit_first_automation.models import AuditEvent
from audit_first_automation.security import EventSigner
from audit_first_automation.sinks import CompositeSink, FileSink, StdoutSink


class TestAuditEvent:
    def test_creation_valid(self):
        event = AuditEvent(
            actor="user:1",
            action="login",
            subject="app:dashboard",
            outcome="success"
        )
        assert event.actor == "user:1"
        assert event.id is not None
        assert event.occurred_at is not None
        assert event.occurred_at.tzinfo == timezone.utc

    def test_validation_error(self):
        with pytest.raises(ValidationError):
            AuditEvent(actor="user:1")  # Missing required fields


class TestEventSigner:
    def test_sign_and_verify(self):
        signer = EventSigner("super-secret-key")
        event = AuditEvent(
            actor="user:1",
            action="update",
            subject="doc:1",
            outcome="success"
        )
        
        # Sign
        sig = signer.sign(event)
        assert sig is not None
        event.signature = sig
        
        # Verify
        assert signer.verify(event) is True

    def test_tamper_detection(self):
        signer = EventSigner("super-secret-key")
        event = AuditEvent(
            actor="user:1",
            action="update",
            subject="doc:1",
            outcome="success"
        )
        event.signature = signer.sign(event)
        
        # Tamper
        event.outcome = "failure"
        
        # Verify should fail
        assert signer.verify(event) is False


class TestSinks:
    def test_file_sink(self):
        with tempfile.NamedTemporaryFile(delete=False) as tmp:
            sink = FileSink(tmp.name)
            event = AuditEvent(
                actor="test", action="test", subject="test", outcome="test"
            )
            sink.emit(event)
            sink.close()
            
            with open(tmp.name, "r") as f:
                content = f.read()
                data = json.loads(content)
                assert data["actor"] == "test"
        
        os.remove(tmp.name)

    def test_composite_sink(self, capsys):
        with tempfile.NamedTemporaryFile(delete=False) as tmp:
            file_sink = FileSink(tmp.name)
            stdout_sink = StdoutSink()
            composite = CompositeSink([file_sink, stdout_sink])
            
            event = AuditEvent(
                actor="test", action="test", subject="test", outcome="test"
            )
            composite.emit(event)
            composite.close()
            
            # Check file
            with open(tmp.name, "r") as f:
                assert "test" in f.read()
            
            # Check stdout
            captured = capsys.readouterr()
            assert "test" in captured.out
            
        os.remove(tmp.name)


class TestAuditLogger:
    def test_logger_full_flow(self):
        signer = EventSigner("key")
        sink = StdoutSink()
        logger = AuditLogger(sink=sink, signer=signer)
        
        event = logger.log(
            actor="admin",
            action="delete",
            subject="db:prod",
            outcome="success"
        )
        
        assert event.signature is not None
        assert signer.verify(event)
