# moneywise
A personal tool that tracks my credit and debit card spending, sends Telegram alerts close to real time, and sends a daily summary of how much I've spent this month.

It reads the alert emails your banks send to a Gmail account. It never connects to the banks.

**Status:** for now, a Claude cloud task reads Gmail once a day, following [cloud/daily-task.md](cloud/daily-task.md), and sends one Telegram update. Later, MoneyWise will read Gmail itself every 4 hours with a parser for each bank.

## Setup

Needs Python 3.11+, a Neon Postgres database and a Telegram bot.

```bash
python3 -m venv .venv
.venv/bin/pip install -e '.[dev]'
cp .env.example .env   # then fill it in; skip this if you already have a .env
.venv/bin/moneywise init-db
.venv/bin/moneywise test-telegram
```

Run commands from the project folder, where `.env` is.

## Tests

```bash
.venv/bin/pytest
MONEYWISE_DB_TESTS=1 .venv/bin/pytest   # also test against the database in .env
```

The database tests use a temporary schema and delete it afterward.

## Layout

- `src/moneywise/sources/`: where transactions come from
- `src/moneywise/parsers/`: one file per bank; a new file that defines `PARSER` is picked up automatically
- `src/moneywise/notifiers/`: where messages go
- `src/moneywise/pipeline.py`: saves new charges and sends the update
- `src/moneywise/schema.sql`: database tables

Save sample emails in `tests/fixtures/<bank>/`, with account details removed first.
