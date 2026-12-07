#!/usr/bin/env python3
"""Create the two demo users (Ekta, Abhiram) with fresh personal interests.

    python3 scripts/seed_demo_users.py

Archives the previous shared data/interests.xlsx, writes per-user settings under
data/users/<id>/, and writes data/users.json (PIN: demo).
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
import users  # noqa: E402


def main():
    payload = users.seed_demo()
    print(f"PIN: {payload['pin']}")
    for u in payload["users"]:
        print(f"  {u['id']}: {u['name']} — {u['role']}")
        print(f"    -> data/users/{u['id']}/interests.xlsx")
    print("Shared radar/scans/papers kept. Old shared interests archived under data/settings_backups/.")


if __name__ == "__main__":
    main()
