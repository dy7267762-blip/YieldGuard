"""Generate per-installation secrets without printing or replacing them."""

from pathlib import Path
from secrets import token_hex

template = Path(".env.example").read_text()
for name in ("POSTGRES_PASSWORD", "ENGINEER_PASSWORD", "MANAGER_PASSWORD", "JWT_SECRET"):
    template = template.replace(
        f"{name}=\n", f"{name}={token_hex(32 if name == 'JWT_SECRET' else 12)}\n"
    )
with Path(".env").open("x") as f:
    Path(".env").chmod(0o600)
    f.write(template)
print("Local credentials created in .env. Keep this file private.")
