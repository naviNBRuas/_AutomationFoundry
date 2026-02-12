import time
from datetime import timedelta
from secrets_identity_fabric.identity import CredentialIssuer, CredentialValidator

def test_issue_credential():
    issuer = CredentialIssuer(ttl_seconds=300)
    cred = issuer.issue("user:alice")
    
    assert cred.subject == "user:alice"
    assert cred.token is not None
    assert len(cred.token) > 10
    assert not cred.is_expired

def test_validate_valid_credential():
    issuer = CredentialIssuer(ttl_seconds=300)
    validator = CredentialValidator()
    
    cred = issuer.issue("service:db")
    assert validator.validate(cred)
    assert validator.validate(cred, expected_subject="service:db")

def test_validate_wrong_subject():
    issuer = CredentialIssuer()
    validator = CredentialValidator()
    
    cred = issuer.issue("service:db")
    assert not validator.validate(cred, expected_subject="service:web")

def test_credential_expiry():
    # Issue a credential with 1 second TTL
    issuer = CredentialIssuer(ttl_seconds=1)
    cred = issuer.issue("short-lived")
    
    assert not cred.is_expired
    
    # Wait for expiration
    time.sleep(1.1)
    
    assert cred.is_expired
    
    validator = CredentialValidator()
    assert not validator.validate(cred)
