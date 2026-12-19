"""Storage in Neon Postgres, over HTTPS.

Neon accepts SQL over HTTPS as well as normal Postgres connections. Claude's
cloud sessions only allow web traffic out, so HTTPS works everywhere this runs.
"""

from datetime import datetime
from importlib.resources import files
from urllib.parse import urlsplit

import requests

from moneywise.models import UNKNOWN_MERCHANT, Kind, Transaction
from moneywise.sources.base import SourceItem


class DatabaseError(Exception):
    """A query failed. Messages never include connection details."""


class Database:
    def __init__(self, url: str, schema: str = "public") -> None:
        self._url = url
        self._endpoint = f"https://{urlsplit(url).hostname}/sql"
        self._schema = schema

    def execute(self, query: str, *params: object) -> list[dict]:
        """Run one statement in its own transaction. Values come back as text."""
        set_schema = {
            "query": "SELECT set_config('search_path', $1, true)",
            "params": [self._schema],
        }
        statement = {"query": query, "params": [_to_param(p) for p in params]}
        try:
            response = requests.post(
                self._endpoint,
                headers={"Neon-Connection-String": self._url},
                json={"queries": [set_schema, statement]},
                timeout=30,
                allow_redirects=False,
            )
            body = response.json()
        except requests.RequestException as error:
            problem = type(error).__name__
        else:
            if response.status_code == 200:
                return body["results"][1]["rows"]
            problem = f"HTTP {response.status_code}, Postgres code {body.get('code')}"
        raise DatabaseError(f"Database request failed: {problem}")

    def init_schema(self) -> None:
        """Create any missing tables."""
        script = files("moneywise").joinpath("schema.sql").read_text()
        for statement in script.split(";"):
            if statement.strip():
                self.execute(statement)

    def unprocessed(self, message_ids: list[str]) -> list[str]:
        """Return the emails that haven't been handled yet, in the same order."""
        rows = self.execute("SELECT message_id FROM processed_emails")
        done = {row["message_id"] for row in rows}
        return [message_id for message_id in message_ids if message_id not in done]

    def save_email(self, item: SourceItem) -> bool:
        """Record an email and its transaction together.

        Returns False, changing nothing, if the email was already recorded.
        """
        record_email = """
            INSERT INTO processed_emails (message_id, parse_ok, error)
            VALUES ($1, $2::boolean, $3)
            ON CONFLICT (message_id) DO NOTHING
            RETURNING message_id
        """
        email = (item.source_id, item.error is None, item.error)
        txn = item.transaction
        if txn is None:
            return bool(self.execute(record_email, *email))

        rows = self.execute(
            f"""
            WITH new_email AS ({record_email})
            INSERT INTO transactions (
                source, source_id, bank, card_last4, merchant, amount_cents,
                currency, kind, txn_datetime, status, category, raw_subject
            )
            SELECT $4, $5, $6, $7, $8, $9::bigint, $10, $11, $12::timestamptz,
                   $13, $14, $15
            FROM new_email
            ON CONFLICT (source, source_id) DO NOTHING
            RETURNING id
            """,
            *email,
            txn.source,
            txn.source_id,
            txn.bank,
            txn.card_last4,
            txn.merchant,
            txn.amount_cents,
            txn.currency,
            txn.kind.value,
            txn.txn_datetime,
            txn.status.value,
            txn.category,
            txn.raw_subject,
        )
        return bool(rows)

    def unnotified(self) -> list[tuple[int, Transaction]]:
        """Return (row id, transaction) for charges not yet sent to the user."""
        rows = self.execute(
            """
            SELECT id, source, source_id, bank, merchant, amount_cents, card_last4,
                   kind, to_char(txn_datetime AT TIME ZONE 'UTC',
                                 'YYYY-MM-DD"T"HH24:MI:SS"+00:00"') AS txn_datetime
            FROM transactions WHERE notified_at IS NULL ORDER BY txn_datetime, id
            """
        )
        return [
            (
                int(row["id"]),
                Transaction(
                    source=row["source"],
                    source_id=row["source_id"],
                    bank=row["bank"],
                    merchant=row["merchant"],
                    amount_cents=int(row["amount_cents"]),
                    card_last4=row["card_last4"],
                    kind=Kind(row["kind"]),
                    txn_datetime=datetime.fromisoformat(row["txn_datetime"]),
                ),
            )
            for row in rows
        ]

    def mark_notified(self, row_ids: list[int]) -> None:
        self.execute(
            "UPDATE transactions SET notified_at = now() WHERE id = ANY($1::bigint[])",
            "{" + ",".join(map(str, row_ids)) + "}",
        )

    def spent_cents(self, start: datetime, end: datetime) -> int:
        """Total purchases minus refunds from start up to, not including, end."""
        rows = self.execute(
            """
            SELECT coalesce(sum(
                CASE kind WHEN 'refund' THEN -amount_cents ELSE amount_cents END
            ), 0) AS total
            FROM transactions
            WHERE txn_datetime >= $1::timestamptz AND txn_datetime < $2::timestamptz
            """,
            start,
            end,
        )
        return int(rows[0]["total"])

    def top_merchants(
        self, start: datetime, end: datetime, limit: int = 3
    ) -> list[tuple[str, int]]:
        rows = self.execute(
            """
            SELECT merchant, sum(amount_cents) AS total
            FROM transactions
            WHERE kind = 'purchase' AND merchant <> $4
              AND txn_datetime >= $1::timestamptz AND txn_datetime < $2::timestamptz
            GROUP BY merchant ORDER BY total DESC, merchant LIMIT $3::int
            """,
            start,
            end,
            limit,
            UNKNOWN_MERCHANT,
        )
        return [(row["merchant"], int(row["total"])) for row in rows]

    def recent_errors(self, since: datetime) -> list[str]:
        rows = self.execute(
            """
            SELECT error FROM processed_emails
            WHERE NOT parse_ok AND processed_at >= $1::timestamptz
            ORDER BY processed_at
            """,
            since,
        )
        return [row["error"] for row in rows]


def _to_param(value: object) -> str | None:
    if value is None:
        return None
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, datetime):
        return value.isoformat()
    return str(value)
