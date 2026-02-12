from audit_first_automation import AuditLogger, StdoutSink, EventSigner

def main() -> None:
    # Initialize with a signer for tamper-evident logs
    signer = EventSigner(secret_key="my-secure-key")
    
    # Use StdoutSink (or FileSink, or CompositeSink)
    logger = AuditLogger(sink=StdoutSink(), signer=signer)
    
    print("--- Emitting Audit Event ---")
    event = logger.log(
        actor="deploy-bot",
        action="deploy",
        subject="service:checkout",
        outcome="success",
        metadata={"commit": "abc123", "environment": "staging"},
    )
    
    print(f"Event ID: {event.id}")
    print(f"Signature: {event.signature}")

if __name__ == "__main__":
    main()