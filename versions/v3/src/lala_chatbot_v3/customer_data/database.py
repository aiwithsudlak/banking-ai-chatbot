import csv
import sqlite3
from collections.abc import Iterable, Iterator
from contextlib import contextmanager
from pathlib import Path

from ..paths import DATA_DIR

DEFAULT_CUSTOMER_DATABASE = DATA_DIR / "retail_banking.db"
DEFAULT_CSV_DIRECTORY = DATA_DIR / "Retail Banking Dataset kaagle"


class RetailBankingDatabase:
    """SQLite-backed access to the synthetic retail banking CSV data."""

    def __init__(self, database_path: Path = DEFAULT_CUSTOMER_DATABASE) -> None:
        self.database_path = Path(database_path)

    @contextmanager
    def connect(self) -> Iterator[sqlite3.Connection]:
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        connection = sqlite3.connect(self.database_path, timeout=60)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("PRAGMA busy_timeout = 60000")
        connection.execute("PRAGMA journal_mode = WAL")
        try:
            yield connection
        finally:
            connection.close()

    def initialize(self) -> None:
        with self.connect() as connection:
            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS customers (
                    customer_id TEXT PRIMARY KEY,
                    national_id TEXT NOT NULL UNIQUE,
                    birth_date TEXT,
                    city TEXT,
                    state TEXT
                );

                CREATE TABLE IF NOT EXISTS accounts (
                    account_id TEXT PRIMARY KEY,
                    customer_id TEXT NOT NULL REFERENCES customers(customer_id),
                    account_type TEXT,
                    creation_date TEXT,
                    account_status TEXT,
                    balance REAL,
                    loan_amount REAL,
                    term_months REAL,
                    interest_rate REAL
                );

                CREATE TABLE IF NOT EXISTS transactions (
                    transaction_id TEXT PRIMARY KEY,
                    account_id TEXT NOT NULL REFERENCES accounts(account_id),
                    linked_transaction_id TEXT,
                    created_time TEXT,
                    transaction_type TEXT,
                    transaction_code TEXT,
                    amount REAL,
                    channel TEXT
                );

                CREATE TABLE IF NOT EXISTS transaction_codes (
                    transaction_code TEXT PRIMARY KEY,
                    label TEXT,
                    account_type TEXT,
                    transaction_type TEXT,
                    channel TEXT
                );

                CREATE INDEX IF NOT EXISTS idx_accounts_customer
                    ON accounts(customer_id);
                CREATE INDEX IF NOT EXISTS idx_transactions_account_time
                    ON transactions(account_id, created_time DESC);
                CREATE INDEX IF NOT EXISTS idx_transactions_code
                    ON transactions(transaction_code);
                CREATE INDEX IF NOT EXISTS idx_customers_location
                    ON customers(state, city);
                """
            )

    def ingest_csv_directory(self, csv_directory: Path = DEFAULT_CSV_DIRECTORY) -> dict[str, int]:
        csv_directory = Path(csv_directory)
        required = {
            "customer_profiles.csv",
            "bank_accounts.csv",
            "account_transactions.csv",
            "transaction_codes.csv",
        }
        missing = sorted(name for name in required if not (csv_directory / name).is_file())
        if missing:
            raise FileNotFoundError(
                f"Missing retail banking CSV files: {', '.join(missing)}"
            )

        self.initialize()
        with self.connect() as connection:
            connection.execute("DELETE FROM transactions")
            connection.execute("DELETE FROM accounts")
            connection.execute("DELETE FROM customers")
            connection.execute("DELETE FROM transaction_codes")
            connection.commit()

        counts = {
            "customers": self._ingest_customers(csv_directory / "customer_profiles.csv"),
            "accounts": self._ingest_accounts(csv_directory / "bank_accounts.csv"),
            "transaction_codes": self._ingest_transaction_codes(
                csv_directory / "transaction_codes.csv"
            ),
            "transactions": self._ingest_transactions(
                csv_directory / "account_transactions.csv"
            ),
        }
        return counts

    @staticmethod
    def _float(value: str) -> float | None:
        value = value.strip()
        return float(value) if value else None

    def _replace_table(
        self,
        table: str,
        columns: tuple[str, ...],
        rows: Iterable[tuple],
        clear: bool = True,
    ) -> int:
        placeholders = ", ".join("?" for _ in columns)
        column_sql = ", ".join(columns)
        count = 0
        with self.connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            if clear:
                connection.execute(f"DELETE FROM {table}")
            cursor = connection.cursor()
            batch: list[tuple] = []
            for row in rows:
                batch.append(row)
                if len(batch) >= 10_000:
                    cursor.executemany(
                        f"INSERT INTO {table} ({column_sql}) VALUES ({placeholders})",
                        batch,
                    )
                    count += len(batch)
                    batch.clear()
            if batch:
                cursor.executemany(
                    f"INSERT INTO {table} ({column_sql}) VALUES ({placeholders})",
                    batch,
                )
                count += len(batch)
            connection.commit()
        return count

    def _ingest_customers(self, path: Path) -> int:
        def rows() -> Iterable[tuple]:
            with path.open("r", newline="", encoding="utf-8") as source:
                for row in csv.DictReader(source):
                    yield (
                        row["customer_id"],
                        row["national_id"],
                        row["birth_date"] or None,
                        row["city"] or None,
                        row["state"] or None,
                    )

        return self._replace_table(
            "customers",
            ("customer_id", "national_id", "birth_date", "city", "state"),
            rows(),
            clear=False,
        )

    def _ingest_accounts(self, path: Path) -> int:
        def rows() -> Iterable[tuple]:
            with path.open("r", newline="", encoding="utf-8") as source:
                for row in csv.DictReader(source):
                    yield (
                        row["account_id"],
                        row["customer_id"],
                        row["account_type"] or None,
                        row["creation_date"] or None,
                        row["account_status"] or None,
                        self._float(row["balance"]),
                        self._float(row["loan_amount"]),
                        self._float(row["term_months"]),
                        self._float(row["interest_rate"]),
                    )

        return self._replace_table(
            "accounts",
            (
                "account_id",
                "customer_id",
                "account_type",
                "creation_date",
                "account_status",
                "balance",
                "loan_amount",
                "term_months",
                "interest_rate",
            ),
            rows(),
            clear=False,
        )

    def _ingest_transactions(self, path: Path) -> int:
        def rows() -> Iterable[tuple]:
            with path.open("r", newline="", encoding="utf-8") as source:
                for row in csv.DictReader(source):
                    yield (
                        row["transaction_id"],
                        row["account_id"],
                        row["linked_transaction_id"] or None,
                        row["created_time"] or None,
                        row["transaction_type"] or None,
                        row["transaction_code"] or None,
                        self._float(row["amount"]),
                        row["channel"] or None,
                    )

        return self._replace_table(
            "transactions",
            (
                "transaction_id",
                "account_id",
                "linked_transaction_id",
                "created_time",
                "transaction_type",
                "transaction_code",
                "amount",
                "channel",
            ),
            rows(),
            clear=False,
        )

    def _ingest_transaction_codes(self, path: Path) -> int:
        def rows() -> Iterable[tuple]:
            with path.open("r", newline="", encoding="utf-8") as source:
                for row in csv.DictReader(source):
                    yield (
                        row["transaction_code"],
                        row["label"] or None,
                        row["account_type"] or None,
                        row["transaction_type"] or None,
                        row["channel"] or None,
                    )

        return self._replace_table(
            "transaction_codes",
            (
                "transaction_code",
                "label",
                "account_type",
                "transaction_type",
                "channel",
            ),
            rows(),
            clear=False,
        )
