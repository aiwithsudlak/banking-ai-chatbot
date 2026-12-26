import json
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any
from uuid import uuid4

from ..paths import DATA_DIR

DEFAULT_DEMO_DATABASE = DATA_DIR / "demo_banking.db"

DEMO_PROFILES = {
    "alex": ("Alex Demo", "demo-customer-alex", "DEMO••1042"),
    "sam": ("Sam Demo", "demo-customer-sam", "DEMO••2086"),
}

_SEED_TRANSACTIONS = (
    ("alex", "txn-alex-001", "2026-12-21T10:15:00Z", "Grocery Store", -1450.00),
    ("alex", "txn-alex-002", "2026-12-20T08:30:00Z", "Salary Credit", 52000.00),
    ("alex", "txn-alex-003", "2026-12-18T17:45:00Z", "ATM Withdrawal", -2000.00),
    ("sam", "txn-sam-001", "2026-12-21T12:10:00Z", "Pharmacy", -780.00),
    ("sam", "txn-sam-002", "2026-12-19T09:00:00Z", "Salary Credit", 46500.00),
)


class DemoBankingStore:
    """SQLite-backed fake banking data for the local product demonstration."""

    def __init__(self, database_path: Path = DEFAULT_DEMO_DATABASE) -> None:
        self.database_path = Path(database_path)

    def _connect(self) -> sqlite3.Connection:
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        connection = sqlite3.connect(self.database_path, timeout=30)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("PRAGMA busy_timeout = 30000")
        return connection

    @contextmanager
    def _connection(self) -> Iterator[sqlite3.Connection]:
        connection = self._connect()
        try:
            yield connection
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    def initialize(self) -> None:
        with self._connection() as connection:
            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS demo_customers (
                    customer_id TEXT PRIMARY KEY,
                    profile_key TEXT NOT NULL UNIQUE,
                    display_name TEXT NOT NULL,
                    masked_account TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS demo_accounts (
                    account_id TEXT PRIMARY KEY,
                    customer_id TEXT NOT NULL REFERENCES demo_customers(customer_id),
                    balance REAL NOT NULL,
                    currency TEXT NOT NULL DEFAULT 'INR'
                );
                CREATE TABLE IF NOT EXISTS demo_transactions (
                    transaction_id TEXT PRIMARY KEY,
                    account_id TEXT NOT NULL REFERENCES demo_accounts(account_id),
                    occurred_at TEXT NOT NULL,
                    description TEXT NOT NULL,
                    amount REAL NOT NULL,
                    currency TEXT NOT NULL DEFAULT 'INR'
                );
                CREATE TABLE IF NOT EXISTS demo_cards (
                    card_id TEXT PRIMARY KEY,
                    customer_id TEXT NOT NULL REFERENCES demo_customers(customer_id),
                    masked_card TEXT NOT NULL,
                    status TEXT NOT NULL CHECK(status IN ('active', 'blocked'))
                );
                CREATE TABLE IF NOT EXISTS demo_sessions (
                    session_id TEXT PRIMARY KEY,
                    customer_id TEXT NOT NULL REFERENCES demo_customers(customer_id),
                    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
                );
                CREATE TABLE IF NOT EXISTS pending_actions (
                    action_id TEXT PRIMARY KEY,
                    session_id TEXT NOT NULL REFERENCES demo_sessions(session_id),
                    action_type TEXT NOT NULL CHECK(action_type IN ('card_block', 'dispute')),
                    details_json TEXT NOT NULL,
                    status TEXT NOT NULL CHECK(status IN ('pending', 'confirmed', 'cancelled')),
                    result TEXT
                );
                CREATE TABLE IF NOT EXISTS demo_disputes (
                    dispute_id TEXT PRIMARY KEY,
                    action_id TEXT NOT NULL UNIQUE REFERENCES pending_actions(action_id),
                    customer_id TEXT NOT NULL REFERENCES demo_customers(customer_id),
                    transaction_id TEXT NOT NULL REFERENCES demo_transactions(transaction_id),
                    status TEXT NOT NULL DEFAULT 'opened',
                    UNIQUE(transaction_id)
                );
                CREATE TABLE IF NOT EXISTS demo_action_audit (
                    action_id TEXT PRIMARY KEY REFERENCES pending_actions(action_id),
                    customer_id TEXT NOT NULL REFERENCES demo_customers(customer_id),
                    action_type TEXT NOT NULL,
                    outcome TEXT NOT NULL,
                    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
                );
                """
            )

            for profile_key, (display_name, customer_id, masked_account) in DEMO_PROFILES.items():
                connection.execute(
                    """
                    INSERT OR IGNORE INTO demo_customers
                        (customer_id, profile_key, display_name, masked_account)
                    VALUES (?, ?, ?, ?)
                    """,
                    (customer_id, profile_key, display_name, masked_account),
                )
                account_id = f"account-{profile_key}"
                balance = 84250.50 if profile_key == "alex" else 62780.00
                connection.execute(
                    """
                    INSERT OR IGNORE INTO demo_accounts (account_id, customer_id, balance)
                    VALUES (?, ?, ?)
                    """,
                    (account_id, customer_id, balance),
                )
                connection.execute(
                    """
                    INSERT OR IGNORE INTO demo_cards (card_id, customer_id, masked_card, status)
                    VALUES (?, ?, ?, 'active')
                    """,
                    (f"card-{profile_key}", customer_id, f"DEMO••••{1042 if profile_key == 'alex' else 2086}"),
                )

            for profile_key, transaction_id, occurred_at, description, amount in _SEED_TRANSACTIONS:
                connection.execute(
                    """
                    INSERT OR IGNORE INTO demo_transactions
                        (transaction_id, account_id, occurred_at, description, amount)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (transaction_id, f"account-{profile_key}", occurred_at, description, amount),
                )

    def create_session(self, profile_key: str = "alex") -> dict[str, str]:
        if profile_key not in DEMO_PROFILES:
            raise ValueError("Choose one of the available demo profiles.")

        self.initialize()
        session_id = str(uuid4())
        customer_id = DEMO_PROFILES[profile_key][1]
        with self._connection() as connection:
            connection.execute(
                "INSERT INTO demo_sessions (session_id, customer_id) VALUES (?, ?)",
                (session_id, customer_id),
            )
            customer = connection.execute(
                "SELECT display_name, masked_account FROM demo_customers WHERE customer_id = ?",
                (customer_id,),
            ).fetchone()

        return {
            "session_id": session_id,
            "display_name": customer["display_name"],
            "masked_account": customer["masked_account"],
            "profile": profile_key,
            "notice": "Synthetic demo identity and data; not a real bank account.",
        }

    def get_customer(self, session_id: str) -> sqlite3.Row | None:
        with self._connection() as connection:
            return connection.execute(
                """
                SELECT c.customer_id, c.display_name, c.masked_account, c.profile_key
                FROM demo_sessions s
                JOIN demo_customers c ON c.customer_id = s.customer_id
                WHERE s.session_id = ?
                """,
                (session_id,),
            ).fetchone()

    def get_balance(self, session_id: str) -> dict[str, Any]:
        with self._connection() as connection:
            row = connection.execute(
                """
                SELECT a.balance, a.currency, c.masked_account
                FROM demo_sessions s
                JOIN demo_customers c ON c.customer_id = s.customer_id
                JOIN demo_accounts a ON a.customer_id = c.customer_id
                WHERE s.session_id = ?
                """,
                (session_id,),
            ).fetchone()
        if row is None:
            raise ValueError("Demo session not found.")
        return dict(row)

    def get_recent_transactions(self, session_id: str, limit: int = 5) -> list[dict[str, Any]]:
        if not 1 <= limit <= 20:
            raise ValueError("Transaction limit must be between 1 and 20.")
        with self._connection() as connection:
            rows = connection.execute(
                """
                SELECT t.transaction_id, t.occurred_at, t.description, t.amount, t.currency
                FROM demo_sessions s
                JOIN demo_accounts a ON a.customer_id = s.customer_id
                JOIN demo_transactions t ON t.account_id = a.account_id
                WHERE s.session_id = ?
                ORDER BY t.occurred_at DESC
                LIMIT ?
                """,
                (session_id, limit),
            ).fetchall()
        if not rows and self.get_customer(session_id) is None:
            raise ValueError("Demo session not found.")
        return [dict(row) for row in rows]

    def propose_action(self, session_id: str, action_type: str) -> dict[str, Any]:
        if action_type not in {"card_block", "dispute"}:
            raise ValueError("Unsupported demo action.")
        with self._connection() as connection:
            customer = connection.execute(
                """
                SELECT c.customer_id
                FROM demo_sessions s
                JOIN demo_customers c ON c.customer_id = s.customer_id
                WHERE s.session_id = ?
                """,
                (session_id,),
            ).fetchone()
            if customer is None:
                raise ValueError("Demo session not found.")

            if action_type == "card_block":
                target = connection.execute(
                    "SELECT card_id, masked_card, status FROM demo_cards WHERE customer_id = ?",
                    (customer["customer_id"],),
                ).fetchone()
                if target is None:
                    raise ValueError("No demo card is available.")
                if target["status"] == "blocked":
                    raise ValueError("The synthetic demo card is already blocked.")
                details = dict(target)
                summary = f"Block demo card {target['masked_card']}"
            else:
                target = connection.execute(
                    """
                    SELECT transaction_id, occurred_at, description, amount, currency
                    FROM demo_transactions t
                    JOIN demo_accounts a ON a.account_id = t.account_id
                    WHERE a.customer_id = ?
                    ORDER BY t.occurred_at DESC
                    LIMIT 1
                    """,
                    (customer["customer_id"],),
                ).fetchone()
                if target is None:
                    raise ValueError("No demo transaction is available to dispute.")
                existing_dispute = connection.execute(
                    """
                    SELECT 1
                    FROM demo_disputes
                    WHERE transaction_id = ?
                    """,
                    (target["transaction_id"],),
                ).fetchone()
                if existing_dispute is not None:
                    raise ValueError("A demo dispute already exists for this transaction.")
                details = dict(target)
                summary = (
                    f"Open a simulated dispute for {target['description']} "
                    f"({target['currency']} {abs(target['amount']):.2f}, "
                    f"{target['transaction_id']})"
                )

            action_id = str(uuid4())
            connection.execute(
                """
                INSERT INTO pending_actions
                    (action_id, session_id, action_type, details_json, status)
                VALUES (?, ?, ?, ?, 'pending')
                """,
                (action_id, session_id, action_type, json.dumps(details)),
            )

        return {
            "action_id": action_id,
            "action_type": action_type,
            "summary": summary,
            "status": "pending",
        }

    def resolve_action(
        self,
        session_id: str,
        action_id: str,
        *,
        confirm: bool,
    ) -> dict[str, Any]:
        with self._connection() as connection:
            connection.execute("BEGIN IMMEDIATE")
            row = connection.execute(
                """
                SELECT p.*, s.customer_id
                FROM pending_actions p
                JOIN demo_sessions s ON s.session_id = p.session_id
                WHERE p.action_id = ? AND p.session_id = ?
                """,
                (action_id, session_id),
            ).fetchone()
            if row is None:
                raise ValueError("Pending action not found for this demo session.")

            if row["status"] != "pending":
                return {
                    "action_id": action_id,
                    "action_type": row["action_type"],
                    "status": row["status"],
                    "result": row["result"],
                    "duplicate": row["status"] == "confirmed",
                }

            if not confirm:
                result = "Action cancelled; no banking data was changed."
                connection.execute(
                    "UPDATE pending_actions SET status = 'cancelled', result = ? WHERE action_id = ?",
                    (result, action_id),
                )
                connection.execute(
                    """
                    INSERT INTO demo_action_audit (action_id, customer_id, action_type, outcome)
                    VALUES (?, ?, ?, 'cancelled')
                    """,
                    (action_id, row["customer_id"], row["action_type"]),
                )
                return {
                    "action_id": action_id,
                    "action_type": row["action_type"],
                    "status": "cancelled",
                    "result": result,
                }

            details = json.loads(row["details_json"])
            if row["action_type"] == "card_block":
                connection.execute(
                    """
                    UPDATE demo_cards SET status = 'blocked'
                    WHERE card_id = ? AND customer_id = ?
                    """,
                    (details["card_id"], row["customer_id"]),
                )
                result = f"Simulated card {details['masked_card']} is now blocked."
            else:
                existing_dispute = connection.execute(
                    """
                    SELECT 1
                    FROM demo_disputes
                    WHERE transaction_id = ?
                    """,
                    (details["transaction_id"],),
                ).fetchone()
                if existing_dispute is not None:
                    result = "A simulated dispute already exists for this transaction."
                    connection.execute(
                        """
                        UPDATE pending_actions
                        SET status = 'cancelled', result = ?
                        WHERE action_id = ? AND status = 'pending'
                        """,
                        (result, action_id),
                    )
                    connection.execute(
                        """
                        INSERT INTO demo_action_audit
                            (action_id, customer_id, action_type, outcome)
                        VALUES (?, ?, ?, 'duplicate')
                        """,
                        (action_id, row["customer_id"], row["action_type"]),
                    )
                    return {
                        "action_id": action_id,
                        "action_type": row["action_type"],
                        "status": "cancelled",
                        "result": result,
                    }

                dispute_id = str(uuid4())
                connection.execute(
                    """
                    INSERT INTO demo_disputes
                        (dispute_id, action_id, customer_id, transaction_id)
                    VALUES (?, ?, ?, ?)
                    """,
                    (
                        dispute_id,
                        action_id,
                        row["customer_id"],
                        details["transaction_id"],
                    ),
                )
                result = f"Simulated dispute {dispute_id} has been opened."

            connection.execute(
                """
                UPDATE pending_actions
                SET status = 'confirmed', result = ?
                WHERE action_id = ? AND status = 'pending'
                """,
                (result, action_id),
            )
            connection.execute(
                """
                INSERT INTO demo_action_audit (action_id, customer_id, action_type, outcome)
                VALUES (?, ?, ?, 'confirmed')
                """,
                (action_id, row["customer_id"], row["action_type"]),
            )
            return {
                "action_id": action_id,
                "action_type": row["action_type"],
                "status": "confirmed",
                "result": result,
            }

    def get_card_status(self, session_id: str) -> str:
        with self._connection() as connection:
            row = connection.execute(
                """
                SELECT c.status
                FROM demo_sessions s
                JOIN demo_cards c ON c.customer_id = s.customer_id
                WHERE s.session_id = ?
                """,
                (session_id,),
            ).fetchone()
        if row is None:
            raise ValueError("Demo session not found.")
        return row["status"]
