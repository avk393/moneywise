import pytest

from moneywise.config import ConfigError, load_settings

ENV = {
    "NEON_URL": "postgresql://secret-url",
    "TELEGRAM_BOT_TOKEN": "secret-token",
    "TELEGRAM_CHAT_ID": "secret-chat",
}


def load(tmp_path, env):
    return load_settings(str(tmp_path / "missing.env"), env)


def test_reads_env_file_and_environment_wins(tmp_path):
    env_file = tmp_path / ".env"
    env_file.write_text("".join(f"{k}={v}\n" for k, v in ENV.items()))
    settings = load_settings(str(env_file), {"TELEGRAM_CHAT_ID": "override"})
    assert settings.database_url == ENV["NEON_URL"]
    assert settings.telegram_chat_id == "override"


def test_missing_settings_are_named(tmp_path):
    with pytest.raises(ConfigError, match="TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID"):
        load(tmp_path, {"NEON_URL": "x"})


def test_repr_hides_secrets(tmp_path):
    assert "secret" not in repr(load(tmp_path, ENV))


@pytest.mark.parametrize(
    ("value", "cents"), [("", 350000), ("2500", 250000), ("19.99", 1999)]
)
def test_budget(tmp_path, value, cents):
    settings = load(tmp_path, ENV | {"MONTHLY_BUDGET": value})
    assert settings.monthly_budget_cents == cents


@pytest.mark.parametrize("value", ["lots", "-5", "0", "1.005", "NaN", "Infinity"])
def test_bad_budget(tmp_path, value):
    with pytest.raises(ConfigError, match="MONTHLY_BUDGET"):
        load(tmp_path, ENV | {"MONTHLY_BUDGET": value})
