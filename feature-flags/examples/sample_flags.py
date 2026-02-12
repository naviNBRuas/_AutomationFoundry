import logging
import sys
from feature_flags import FlagStore, Flag, Toggle, PercentageRollout

# Configure logging
logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")

def main():
    store = FlagStore()
    
    print("--- Setting up Flags ---")

    # 1. Simple Condition
    # Enable 'dark-mode' for users in 'US' region
    store.add_flag(Flag(
        name="dark-mode",
        condition=lambda ctx: ctx.get("region") == "US"
    ))

    # 2. Percentage Rollout
    # Enable 'canary-feature' for 10% of users
    store.add_flag(Flag(
        name="canary-feature",
        condition=PercentageRollout(percentage=10.0, stickiness_key="user_id")
    ))
    
    print("Flags registered: 'dark-mode', 'canary-feature'")

    # --- Evaluation ---
    print("\n--- Evaluating Flags ---")
    
    # User 1: US Region (Should have dark-mode)
    ctx1 = {"user_id": "user_123", "region": "US"}
    res1 = store.evaluate("dark-mode", ctx1)
    print(f"User 123 (US) - dark-mode: {res1.enabled} (Reason: {res1.reason})")

    # User 2: EU Region (Should NOT have dark-mode)
    ctx2 = {"user_id": "user_456", "region": "EU"}
    res2 = store.evaluate("dark-mode", ctx2)
    print(f"User 456 (EU) - dark-mode: {res2.enabled} (Reason: {res2.reason})")

    # Rollout Check
    # We check a few users to see variation
    print("\n--- Checking Rollout (10%)")
    for i in range(5):
        uid = f"user_{i}"
        res = store.evaluate("canary-feature", {"user_id": uid})
        print(f"User {uid} - canary-feature: {res.enabled}")

    # --- Override ---
    print("\n--- Applying Override ---")
    store.set_toggle(Toggle(name="dark-mode", enabled=False))
    res_override = store.evaluate("dark-mode", ctx1)
    print(f"User 123 (US) - dark-mode (after override): {res_override.enabled} (Reason: {res_override.reason})")

if __name__ == "__main__":
    main()