import json
import sys
from abc import ABC, abstractmethod
from typing import TextIO

from .models import AuditEvent


class Sink(ABC):
    """
    Abstract base class for audit log destinations.
    """

    @abstractmethod
    def emit(self, event: AuditEvent) -> None:
        """
        Emit a single audit event to the sink.
        """
        pass

    def close(self) -> None:
        """
        Cleanup resources if necessary.
        """
        pass


class StdoutSink(Sink):
    """
    Writes audit events to standard output (useful for containerized apps).
    """

    def emit(self, event: AuditEvent) -> None:
        print(event.serialize())


class FileSink(Sink):
    """
    Writes audit events to a file (JSONL format).
    """

    def __init__(self, path: str):
        self.path = path
        self._file: TextIO | None = None

    def _get_file(self) -> TextIO:
        if self._file is None or self._file.closed:
            self._file = open(self.path, "a", encoding="utf-8")
        return self._file

    def emit(self, event: AuditEvent) -> None:
        f = self._get_file()
        f.write(event.serialize() + "\n")
        f.flush()

    def close(self) -> None:
        if self._file and not self._file.closed:
            self._file.close()


class CompositeSink(Sink):
    """
    Broadcats events to multiple sinks.
    """

    def __init__(self, sinks: list[Sink]):
        self.sinks = sinks

    def emit(self, event: AuditEvent) -> None:
        for sink in self.sinks:
            try:
                sink.emit(event)
            except Exception as e:
                # We don't want one sink failing to stop others or crash the app
                # In a real system, we might want a fallback or error reporting mechanism
                print(f"Error emitting to sink {sink}: {e}", file=sys.stderr)

    def close(self) -> None:
        for sink in self.sinks:
            sink.close()
