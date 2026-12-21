"""Add missing local Docker passwords without printing or replacing secrets."""
import secrets
from pathlib import Path

import re

path = Path(__file__).resolve().parents[1] / ".env"
path.touch(exist_ok=True)
values = {}
for line in path.read_text(encoding="utf-8-sig").splitlines():
    match = re.match(r"\s*(?:export\s+)?([A-Za-z_][A-Za-z_0-9]*)\s*=(.*)", line)
    if match:
        values[match[1]] = match[2].strip().strip("\"'")
names = ("SECRET_KEY", "MYSQL_ROOT_PASSWORD", "MYSQL_PASSWORD", "MONGO_ROOT_PASSWORD",
         "MONGO_PASSWORD", "REDIS_PASSWORD")
for name in names:
    if name in values and not values[name]:
        raise SystemExit(f"Empty {name} in .env. Fill it or remove the empty line and retry.")
missing = [name for name in names if name not in values]
if missing:
    with path.open("a", encoding="utf-8") as file:
        file.write("\n" + "".join(f"{name}={secrets.token_hex(32)}\n" for name in missing))
print(f"Added {len(missing)} passwords. Existing values unchanged.")
