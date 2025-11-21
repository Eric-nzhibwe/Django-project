#!/usr/bin/env python
"""
Run migrations with automatic defaults
"""
import subprocess
import sys

# Run makemigrations
print("Creating migrations...")
result = subprocess.run(
    [sys.executable, "manage.py", "makemigrations"],
    input="1\n0\n1\n0\n1\n''\n1\n''\n1\n''\n1\n''\n1\n0\n",
    text=True,
    capture_output=True
)

print(result.stdout)
if result.stderr:
    print(result.stderr)

if result.returncode == 0:
    # Run migrate
    print("\nApplying migrations...")
    result = subprocess.run(
        [sys.executable, "manage.py", "migrate"],
        capture_output=True,
        text=True
    )
    print(result.stdout)
    if result.stderr:
        print(result.stderr)
    
    if result.returncode == 0:
        print("\n✅ Migrations completed successfully!")
    else:
        print("\n❌ Migration failed!")
        sys.exit(1)
else:
    print("\n❌ makemigrations failed!")
    sys.exit(1)
