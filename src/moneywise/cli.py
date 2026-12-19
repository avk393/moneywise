import argparse
import sys
from datetime import UTC, datetime

from moneywise import pipeline
from moneywise.config import ConfigError, Settings, load_settings
from moneywise.db import Database, DatabaseError
from moneywise.email_text import show_email
from moneywise.notifiers import NotifyError, TelegramNotifier
from moneywise.sources.json_file import InputError, JsonFileSource


def init_db(settings: Settings, args: argparse.Namespace) -> None:
    Database(settings.database_url).init_schema()
    print("Database tables are ready.")


def test_telegram(settings: Settings, args: argparse.Namespace) -> None:
    _telegram(settings).send(
        "MoneyWise is connected. Your spending alerts will arrive here."
    )
    print("Test message sent.")


def unprocessed(settings: Settings, args: argparse.Namespace) -> None:
    for message_id in Database(settings.database_url).unprocessed(args.message_ids):
        print(message_id)


def record(settings: Settings, args: argparse.Namespace) -> None:
    saved = pipeline.run(
        Database(settings.database_url),
        JsonFileSource(args.file),
        _telegram(settings),
        settings.monthly_budget_cents,
        datetime.now(UTC),
    )
    print(f"Saved {saved} new emails and sent the Telegram update.")


def print_email(settings: Settings, args: argparse.Namespace) -> None:
    try:
        print(show_email(args.file))
    except (OSError, ValueError) as error:
        raise InputError(f"Can't read the email: {error}") from None


def _telegram(settings: Settings) -> TelegramNotifier:
    return TelegramNotifier(settings.telegram_bot_token, settings.telegram_chat_id)


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="moneywise")
    commands = parser.add_subparsers(required=True)

    def add(name, function, help_text):
        command = commands.add_parser(name, help=help_text)
        command.set_defaults(function=function)
        return command

    add("init-db", init_db, "create the database tables if they don't exist")
    add("test-telegram", test_telegram, "send a test message to your Telegram chat")
    add(
        "unprocessed", unprocessed, "print which of these Gmail message IDs are new"
    ).add_argument("message_ids", nargs="*", metavar="ID")
    add(
        "record", record, "save charges from a JSON file and send the Telegram update"
    ).add_argument("file")
    add(
        "show-email", print_email, "print the visible text of a saved Gmail message"
    ).add_argument("file")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    try:
        args.function(load_settings(), args)
    except (ConfigError, DatabaseError, InputError, NotifyError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    return 0
