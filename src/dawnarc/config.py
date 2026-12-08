"""Configuración: variables de entorno, con `.env` como respaldo (sin dependencias extra)."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


def _read_dotenv(path: Path = Path(".env")) -> dict[str, str]:
    """Lee un `.env` sencillo (CLAVE=valor). Las variables del entorno real tienen prioridad."""
    values: dict[str, str] = {}
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError:
        return values
    for line in lines:
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        values[key.strip()] = value.strip().strip("'\"")
    return values


@dataclass
class Settings:
    db_url: str
    integration_key: str
    auto_confirm: bool
    telegram_bot: str
    seed: int
    default_heuristic: str
    visitor_account: str | None = None
    visitor_hash: str = ""
    panel_user: str | None = None
    panel_hash: str = ""
    session_secret: str = ""

    @classmethod
    def from_env(cls) -> Settings:
        env = {**_read_dotenv(), **os.environ}
        return cls(
            db_url=env.get("DAWNARC_DB_URL", "sqlite:///data/dawnarc.db"),
            integration_key=env.get("DAWNARC_INTEGRATION_KEY", ""),
            auto_confirm=env.get("DAWNARC_AUTO_CONFIRM", "true").lower() in {"1", "true", "yes"},
            telegram_bot=env.get("DAWNARC_TELEGRAM_BOT", "dawnarc_orders_bot").lstrip("@"),
            seed=int(env.get("DAWNARC_SEED", "42")),
            default_heuristic=env.get("DAWNARC_DEFAULT_HEURISTIC", "combined"),
            visitor_account=env.get("DAWNARC_VISITOR_USER") or None,
            visitor_hash=env.get("DAWNARC_VISITOR_HASH", ""),
            panel_user=env.get("DAWNARC_PANEL_USER") or None,
            panel_hash=env.get("DAWNARC_PANEL_HASH", ""),
            session_secret=env.get("DAWNARC_SESSION_SECRET", ""),
        )


settings = Settings.from_env()
