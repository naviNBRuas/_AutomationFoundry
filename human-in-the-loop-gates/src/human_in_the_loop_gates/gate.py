"""
Enterprise-grade approval gate management system.

Provides human-in-the-loop gates for critical automation decisions with:
- Quorum-based approval workflows
- Timeout enforcement with automatic expiration
- Role-based authorization
- Audit trail for all actions
- Notification hooks
- Metrics collection
"""
from __future__ import annotations

import logging
import time
import uuid
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Optional, Set, Callable, Any
from threading import Lock
from abc import ABC, abstractmethod

logger = logging.getLogger(__name__)


class GateStatus(str, Enum):
    """Status of an approval gate."""
    PENDING = "pending"
    APPROVED = "approved"
    DENIED = "denied"
    EXPIRED = "expired"
    CANCELLED = "cancelled"


class GateError(Exception):
    """Base exception for gate-related errors."""
    pass


class GateNotFoundError(GateError):
    """Raised when a gate is not found."""
    pass


class GateValidationError(GateError):
    """Raised when gate validation fails."""
    pass


class GateAuthorizationError(GateError):
    """Raised when actor is not authorized."""
    pass


@dataclass
class GateAction:
    """Record of a single action taken on a gate."""
    actor: str
    action: str  # "approve", "deny", "cancel", "create", "expire"
    timestamp: float = field(default_factory=time.time)
    reason: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None
    
    def to_dict(self) -> dict:
        """Convert to dictionary representation."""
        return {
            "actor": self.actor,
            "action": self.action,
            "timestamp": self.timestamp,
            "reason": self.reason,
            "metadata": self.metadata or {},
        }

    @classmethod
    def from_dict(cls, data: dict) -> GateAction:
        """Create GateAction from dictionary."""
        return cls(
            actor=data["actor"],
            action=data["action"],
            timestamp=data.get("timestamp", time.time()),
            reason=data.get("reason"),
            metadata=data.get("metadata"),
        )


@dataclass
class GateRequest:
    """
    Approval gate request with quorum rules and timeout.
    
    Attributes:
        gate_id: Unique identifier for the gate
        subject: Description of what is being approved
        required_approvers: Number of approvals needed (quorum)
        required_deniers: Number of denials to auto-deny (default: 1)
        allowed_approvers: Set of actors allowed to approve (empty = any)
        timeout_seconds: Seconds until gate expires (0 = no timeout)
        created_at: Creation timestamp
        expires_at: Expiration timestamp (if timeout set)
        metadata: Additional context data
        approvals: Set of actors who approved
        rejections: Set of actors who denied
        status: Current gate status
        history: Audit trail of all actions
    """
    gate_id: str
    subject: str
    required_approvers: int = 1
    required_deniers: int = 1
    allowed_approvers: Optional[Set[str]] = None
    timeout_seconds: float = 0.0
    created_at: float = field(default_factory=time.time)
    expires_at: Optional[float] = None
    metadata: Optional[Dict[str, Any]] = None
    approvals: Set[str] = field(default_factory=set)
    rejections: Set[str] = field(default_factory=set)
    status: GateStatus = GateStatus.PENDING
    history: List[GateAction] = field(default_factory=list)
    
    def __post_init__(self):
        """Validate gate configuration."""
        if self.required_approvers < 1:
            raise GateValidationError(
                f"required_approvers must be >= 1, got {self.required_approvers}"
            )
        
        if self.required_deniers < 1:
            raise GateValidationError(
                f"required_deniers must be >= 1, got {self.required_deniers}"
            )
        
        if self.timeout_seconds < 0:
            raise GateValidationError(
                f"timeout_seconds must be >= 0, got {self.timeout_seconds}"
            )
        
        # Calculate expiration time
        if self.timeout_seconds > 0 and self.expires_at is None:
            self.expires_at = self.created_at + self.timeout_seconds
        
        # Record creation if history is empty
        if not self.history:
            self.history.append(GateAction(
                actor="system",
                action="create",
                timestamp=self.created_at,
                metadata={"required_approvers": self.required_approvers},
            ))
            logger.info(
                f"Gate created: {self.gate_id}, subject={self.subject}, "
                f"required_approvers={self.required_approvers}, "
                f"timeout_seconds={self.timeout_seconds}"
            )
    
    def is_expired(self) -> bool:
        """Check if gate has expired."""
        if self.expires_at is None:
            return False
        return time.time() >= self.expires_at
    
    def time_remaining(self) -> Optional[float]:
        """Get seconds remaining until expiration."""
        if self.expires_at is None:
            return None
        remaining = self.expires_at - time.time()
        return max(0.0, remaining)
    
    def is_authorized(self, actor: str) -> bool:
        """Check if actor is authorized to approve/deny."""
        if self.allowed_approvers is None or len(self.allowed_approvers) == 0:
            return True  # Any actor allowed
        return actor in self.allowed_approvers
    
    def to_dict(self) -> dict:
        """Convert to dictionary representation."""
        return {
            "gate_id": self.gate_id,
            "subject": self.subject,
            "required_approvers": self.required_approvers,
            "required_deniers": self.required_deniers,
            "allowed_approvers": list(self.allowed_approvers) if self.allowed_approvers else None,
            "timeout_seconds": self.timeout_seconds,
            "created_at": self.created_at,
            "expires_at": self.expires_at,
            "time_remaining": self.time_remaining(),
            "metadata": self.metadata or {},
            "approvals": list(self.approvals),
            "rejections": list(self.rejections),
            "status": self.status.value,
            "history": [a.to_dict() for a in self.history],
        }

    @classmethod
    def from_dict(cls, data: dict) -> GateRequest:
        """Create GateRequest from dictionary."""
        # Handle status enum conversion
        status = data.get("status")
        if isinstance(status, str):
            status = GateStatus(status)
        elif status is None:
            status = GateStatus.PENDING
            
        # Handle history conversion
        history_data = data.get("history", [])
        history = [GateAction.from_dict(h) for h in history_data]
        
        # Handle sets conversion
        allowed_approvers = data.get("allowed_approvers")
        if allowed_approvers is not None:
            allowed_approvers = set(allowed_approvers)
            
        approvals = set(data.get("approvals", []))
        rejections = set(data.get("rejections", []))
        
        # Create instance bypassing __init__ to avoid re-triggering creation logic/validation
        # if we are just loading from storage. 
        # However, calling constructor is safer for validation.
        # But `__post_init__` adds "create" action if history is empty.
        # Since we populate history, it won't add it again.
        
        return cls(
            gate_id=data["gate_id"],
            subject=data["subject"],
            required_approvers=data.get("required_approvers", 1),
            required_deniers=data.get("required_deniers", 1),
            allowed_approvers=allowed_approvers,
            timeout_seconds=data.get("timeout_seconds", 0.0),
            created_at=data.get("created_at", time.time()),
            expires_at=data.get("expires_at"),
            metadata=data.get("metadata"),
            approvals=approvals,
            rejections=rejections,
            status=status,
            history=history,
        )


class GateStorage(ABC):
    """Abstract base class for gate storage backend."""
    
    @abstractmethod
    def create(self, gate: GateRequest) -> None:
        """Store a new gate."""
        pass
    
    @abstractmethod
    def get(self, gate_id: str) -> Optional[GateRequest]:
        """Retrieve a gate by ID."""
        pass
    
    @abstractmethod
    def update(self, gate: GateRequest) -> None:
        """Update an existing gate."""
        pass
    
    @abstractmethod
    def delete(self, gate_id: str) -> None:
        """Delete a gate."""
        pass
    
    @abstractmethod
    def list_all(self) -> List[GateRequest]:
        """List all gates."""
        pass


class InMemoryGateStorage(GateStorage):
    """In-memory implementation of gate storage."""
    
    def __init__(self):
        self._gates: Dict[str, GateRequest] = {}
        
    def create(self, gate: GateRequest) -> None:
        if gate.gate_id in self._gates:
            raise GateValidationError(f"Gate '{gate.gate_id}' already exists")
        self._gates[gate.gate_id] = gate
        
    def get(self, gate_id: str) -> Optional[GateRequest]:
        return self._gates.get(gate_id)
        
    def update(self, gate: GateRequest) -> None:
        if gate.gate_id not in self._gates:
             raise GateNotFoundError(f"Gate '{gate.gate_id}' not found")
        self._gates[gate.gate_id] = gate
        
    def delete(self, gate_id: str) -> None:
        if gate_id in self._gates:
            del self._gates[gate_id]
            
    def list_all(self) -> List[GateRequest]:
        return list(self._gates.values())


class GateManager:
    """
    Enterprise-grade approval gate manager.
    
    Features:
    - Quorum-based approval workflows
    - Automatic expiration with timeout
    - Authorization checks
    - Complete audit trail
    - Notification hooks
    - Metrics collection
    - Thread-safe operations
    - Pluggable storage backend
    """

    def __init__(
        self,
        enable_metrics: bool = True,
        on_approval: Optional[Callable[[GateRequest], None]] = None,
        on_denial: Optional[Callable[[GateRequest], None]] = None,
        on_expiration: Optional[Callable[[GateRequest], None]] = None,
        storage: Optional[GateStorage] = None,
    ) -> None:
        """
        Initialize gate manager.
        
        Args:
            enable_metrics: Whether to collect metrics
            on_approval: Callback when gate is approved
            on_denial: Callback when gate is denied
            on_expiration: Callback when gate expires
            storage: Storage backend (default: InMemoryGateStorage)
        """
        self.storage = storage or InMemoryGateStorage()
        self._lock = Lock()
        self.enable_metrics = enable_metrics
        self._metrics = {
            "gates_created": 0,
            "gates_approved": 0,
            "gates_denied": 0,
            "gates_expired": 0,
            "gates_cancelled": 0,
        }
        
        self.on_approval = on_approval
        self.on_denial = on_denial
        self.on_expiration = on_expiration
        
        logger.info("GateManager initialized")

    def create(self, gate: GateRequest) -> GateRequest:
        """
        Create a new approval gate.
        
        Args:
            gate: Gate request to create
            
        Returns:
            The created gate
            
        Raises:
            GateValidationError: If gate with same ID exists
        """
        with self._lock:
            # Check if exists (storage might raise or we check get)
            existing = self.storage.get(gate.gate_id)
            if existing:
                raise GateValidationError(f"Gate '{gate.gate_id}' already exists")
            
            self.storage.create(gate)
            
            if self.enable_metrics:
                self._metrics["gates_created"] += 1
            
            logger.info(f"Gate created: {gate.gate_id}")
            return gate
    
    def create_simple(
        self,
        gate_id: Optional[str] = None,
        subject: str = "",
        required_approvers: int = 1,
        timeout_seconds: float = 0.0,
        **kwargs,
    ) -> GateRequest:
        """
        Convenience method to create a gate with minimal parameters.
        
        Args:
            gate_id: Gate ID (auto-generated if not provided)
            subject: What is being approved
            required_approvers: Number of approvals needed
            timeout_seconds: Seconds until expiration
            **kwargs: Additional gate parameters
            
        Returns:
            The created gate
        """
        if gate_id is None:
            gate_id = f"gate-{uuid.uuid4().hex[:8]}"
        
        gate = GateRequest(
            gate_id=gate_id,
            subject=subject,
            required_approvers=required_approvers,
            timeout_seconds=timeout_seconds,
            **kwargs,
        )
        
        return self.create(gate)

    def approve(
        self,
        gate_id: str,
        actor: str,
        reason: Optional[str] = None,
    ) -> GateRequest:
        """
        Record an approval for a gate.
        
        Args:
            gate_id: ID of gate to approve
            actor: Identity of approver
            reason: Optional reason for approval
            
        Returns:
            Updated gate
            
        Raises:
            GateNotFoundError: If gate not found
            GateAuthorizationError: If actor not authorized
        """
        with self._lock:
            gate = self._get_gate(gate_id)
            
            # Check if gate expired
            self._check_and_expire_gate(gate)
            
            # Check authorization
            if not gate.is_authorized(actor):
                raise GateAuthorizationError(
                    f"Actor '{actor}' not authorized to approve gate {gate_id}"
                )
            
            # Can only approve pending gates
            if gate.status != GateStatus.PENDING:
                logger.warning(
                    f"Cannot approve gate {gate_id} in status {gate.status}"
                )
                return gate
            
            # Record approval
            gate.approvals.add(actor)
            gate.rejections.discard(actor)  # Remove any previous denial
            
            action = GateAction(
                actor=actor,
                action="approve",
                reason=reason,
            )
            gate.history.append(action)
            
            # Check if quorum reached
            if len(gate.approvals) >= gate.required_approvers:
                gate.status = GateStatus.APPROVED
                
                if self.enable_metrics:
                    self._metrics["gates_approved"] += 1
                
                logger.info(
                    f"Gate approved: {gate_id} by {actor} "
                    f"({len(gate.approvals)}/{gate.required_approvers})"
                )
                
                # Trigger callback
                if self.on_approval:
                    try:
                        self.on_approval(gate)
                    except Exception as e:
                        logger.error(f"Approval callback failed: {e}")
            else:
                logger.info(
                    f"Gate approval recorded: {gate_id} by {actor} "
                    f"({len(gate.approvals)}/{gate.required_approvers})"
                )
            
            self.storage.update(gate)
            return gate

    def deny(
        self,
        gate_id: str,
        actor: str,
        reason: Optional[str] = None,
    ) -> GateRequest:
        """
        Record a denial for a gate.
        
        Args:
            gate_id: ID of gate to deny
            actor: Identity of denier
            reason: Optional reason for denial
            
        Returns:
            Updated gate
            
        Raises:
            GateNotFoundError: If gate not found
            GateAuthorizationError: If actor not authorized
        """
        with self._lock:
            gate = self._get_gate(gate_id)
            
            # Check if gate expired
            self._check_and_expire_gate(gate)
            
            # Can only deny pending gates
            if gate.status != GateStatus.PENDING:
                logger.warning(
                    f"Cannot deny gate {gate_id} in status {gate.status}"
                )
                return gate
            
            # Check authorization
            if not gate.is_authorized(actor):
                raise GateAuthorizationError(
                    f"Actor '{actor}' not authorized to deny gate {gate_id}"
                )
            
            # Record denial
            gate.rejections.add(actor)
            gate.approvals.discard(actor)  # Remove any previous approval
            
            action = GateAction(
                actor=actor,
                action="deny",
                reason=reason,
            )
            gate.history.append(action)
            
            # Check if enough denials to auto-deny
            if len(gate.rejections) >= gate.required_deniers:
                gate.status = GateStatus.DENIED
                
                if self.enable_metrics:
                    self._metrics["gates_denied"] += 1
                
                logger.info(
                    f"Gate denied: {gate_id} by {actor} "
                    f"({len(gate.rejections)}/{gate.required_deniers})"
                )
                
                # Trigger callback
                if self.on_denial:
                    try:
                        self.on_denial(gate)
                    except Exception as e:
                        logger.error(f"Denial callback failed: {e}")
            else:
                logger.info(
                    f"Gate denial recorded: {gate_id} by {actor} "
                    f"({len(gate.rejections)}/{gate.required_deniers})"
                )
            
            self.storage.update(gate)
            return gate
    
    def cancel(
        self,
        gate_id: str,
        actor: str,
        reason: Optional[str] = None,
    ) -> GateRequest:
        """
        Cancel a pending gate.
        
        Args:
            gate_id: ID of gate to cancel
            actor: Identity of canceller
            reason: Optional reason for cancellation
            
        Returns:
            Updated gate
            
        Raises:
            GateNotFoundError: If gate not found
        """
        with self._lock:
            gate = self._get_gate(gate_id)
            
            if gate.status != GateStatus.PENDING:
                logger.warning(
                    f"Cannot cancel gate {gate_id} in status {gate.status}"
                )
                return gate
            
            gate.status = GateStatus.CANCELLED
            
            action = GateAction(
                actor=actor,
                action="cancel",
                reason=reason,
            )
            gate.history.append(action)
            
            if self.enable_metrics:
                self._metrics["gates_cancelled"] += 1
            
            logger.info(f"Gate cancelled: {gate_id} by {actor}")
            
            self.storage.update(gate)
            return gate

    def get(self, gate_id: str) -> GateRequest:
        """
        Get gate by ID, checking for expiration.
        
        Args:
            gate_id: ID of gate to retrieve
            
        Returns:
            The gate
            
        Raises:
            GateNotFoundError: If gate not found
        """
        with self._lock:
            gate = self._get_gate(gate_id)
            self._check_and_expire_gate(gate)
            return gate

    def list_pending(self) -> List[GateRequest]:
        """
        List all pending gates, expiring any that have timed out.
        
        Returns:
            List of pending gates
        """
        with self._lock:
            # Check all gates for expiration
            gates = self.storage.list_all()
            for gate in gates:
                self._check_and_expire_gate(gate)
            
            # Re-fetch or filter in place (modified in check_and_expire)
            # Since update is called in check_and_expire, the objects in `gates` list are mutated.
            return [g for g in gates if g.status == GateStatus.PENDING]
    
    def list_by_status(self, status: GateStatus) -> List[GateRequest]:
        """
        List gates by status.
        
        Args:
            status: Status to filter by
            
        Returns:
            List of gates with given status
        """
        with self._lock:
            # Check for expirations first
            gates = self.storage.list_all()
            for gate in gates:
                self._check_and_expire_gate(gate)
            
            return [g for g in gates if g.status == status]
    
    def delete(self, gate_id: str) -> None:
        """
        Delete a gate (for cleanup).
        
        Args:
            gate_id: ID of gate to delete
            
        Raises:
            GateNotFoundError: If gate not found
        """
        with self._lock:
            if not self.storage.get(gate_id):
                raise GateNotFoundError(f"Gate '{gate_id}' not found")
            
            self.storage.delete(gate_id)
            logger.info(f"Gate deleted: {gate_id}")
    
    def get_metrics(self) -> dict:
        """
        Get gate metrics.
        
        Returns:
            Dictionary of metrics
        """
        with self._lock:
            all_gates = self.storage.list_all()
            return {
                **self._metrics,
                "gates_total": len(all_gates),
                "gates_pending": len([g for g in all_gates if g.status == GateStatus.PENDING]),
            }

    def _get_gate(self, gate_id: str) -> GateRequest:
        """Get gate without locking (internal use)."""
        gate = self.storage.get(gate_id)
        if not gate:
            raise GateNotFoundError(f"Gate '{gate_id}' not found")
        return gate
    
    def _check_and_expire_gate(self, gate: GateRequest) -> None:
        """Check if gate has expired and update status if needed."""
        if gate.status == GateStatus.PENDING and gate.is_expired():
            gate.status = GateStatus.EXPIRED
            
            gate.history.append(GateAction(
                actor="system",
                action="expire",
                reason="Timeout reached",
            ))
            
            if self.enable_metrics:
                self._metrics["gates_expired"] += 1
            
            logger.info(f"Gate expired: {gate.gate_id}")
            
            # Trigger callback
            if self.on_expiration:
                try:
                    self.on_expiration(gate)
                except Exception as e:
                    logger.error(f"Expiration callback failed: {e}")
            
            # Persist the change
            self.storage.update(gate)
