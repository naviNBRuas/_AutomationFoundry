from secrets_identity_fabric import (
    InMemorySecretStore,
    CredentialIssuer,
    CredentialValidator,
)


def main() -> None:
    secrets = InMemorySecretStore()
    secrets.put("db/password", "s3cr3t")
    print("secret fetched:", secrets.get("db/password"))

    issuer = CredentialIssuer(ttl_seconds=60)
    cred = issuer.issue("service:payments")
    validator = CredentialValidator()
    print("credential valid:", validator.validate(cred, expected_subject="service:payments"))


if __name__ == "__main__":
    main()
