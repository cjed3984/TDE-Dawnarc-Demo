#!/usr/bin/env python3
"""Lee una contraseña de la entrada estándar y escribe su hash para DAWNARC_*_HASH (solo stdlib)."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from dawnarc.passwords import hash_password  # noqa: E402

password = sys.stdin.readline().rstrip("\n")
if not password:
    sys.exit("Escribe la contraseña por la entrada estándar.")
print(hash_password(password))
