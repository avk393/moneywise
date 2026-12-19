"""Settings from environment variables and the .env file."""

import os
from collections.abc import Mapping
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation

from dotenv import dotenv_values

REQUIRED = ("NEON_URL", "TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID")


class ConfigError(Exception):
    """A setting is missing or invalid. Messages name settings, never values."""


@dataclass(frozen=True)
class Settings:
    # repr=False keeps secrets out of logs and tracebacks.
    database_url: str = field(repr=False)
    telegram_bot_token: str = field(repr=False)
    telegram_chat_id: str = field(repr=False)
    monthly_budget_cents: int


def load_settings(
    env_file: str = ".env", environ: Mapping[str, str] | None = None
) -> Settings:
    """Read settings. Real environment variables win over the .env file."""
    values = {
        **dotenv_values(env_file),
        **(os.environ if environ is None else environ),
    }

    missing = [name for name in REQUIRED if not values.get(name)]
    if missing:
        raise ConfigError(f"Missing settings: {', '.join(missing)}")

    return Settings(
        database_url=values["NEON_URL"],
        telegram_bot_token=values["TELEGRAM_BOT_TOKEN"],
        telegram_chat_id=values["TELEGRAM_CHAT_ID"],
        monthly_budget_cents=_dollars_to_cents(
            "MONTHLY_BUDGET", values.get("MONTHLY_BUDGET") or "3500"
        ),
    )


def _dollars_to_cents(name: str, value: str) -> int:
    try:
        cents = Decimal(value) * 100
        if cents > 0 and cents == cents.to_integral_value():
            return int(cents)
    except (InvalidOperation, OverflowError):
        pass
    raise ConfigError(f"{name} must be a positive dollar amount, such as 3500")
