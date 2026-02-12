import argparse

MODULES = [
    "workflow-engine",
    "event-driven-automation",
    "rollback-aware-automation",
    "human-in-the-loop-gates",
    "audit-first-automation",
    "policy-as-code",
    "secrets-identity-fabric",
    "observability-pack",
    "persistence-adapters",
    "task-runner",
    "feature-flags",
    "simulation-toolkit",
    "playbooks-blueprints",
    "reference-ui-stubs",
    "connectors-library",
    "schemas-validators",
    "security-guardrails",
]


def cmd_list(args: argparse.Namespace) -> int:
    for m in MODULES:
        print(m)
    return 0
