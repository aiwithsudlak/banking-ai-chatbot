from typing import Any

from langchain_core.tools import tool

from .database import DEFAULT_CUSTOMER_DATABASE, RetailBankingDatabase

retail_banking_database = RetailBankingDatabase(DEFAULT_CUSTOMER_DATABASE)
retail_banking_database.initialize()


@tool
def lookup_customer(customer_id: str = "", national_id: str = "") -> dict[str, Any]:
    """Look up a synthetic customer profile by customer_id or national_id."""
    customer_id = customer_id.strip()
    national_id = national_id.strip()
    if not customer_id and not national_id:
        return {"error": "Provide customer_id or national_id."}

    with retail_banking_database.connect() as connection:
        if customer_id:
            row = connection.execute(
                "SELECT * FROM customers WHERE customer_id = ?",
                (customer_id,),
            ).fetchone()
        else:
            row = connection.execute(
                "SELECT * FROM customers WHERE national_id = ?",
                (national_id,),
            ).fetchone()
    return dict(row) if row else {"found": False}


@tool
def find_customers(
    city: str = "",
    state: str = "",
    limit: int = 10,
) -> list[dict[str, Any]]:
    """Find synthetic customers by city or state."""
    city = city.strip()
    state = state.strip()
    limit = max(1, min(limit, 50))
    if not city and not state:
        return [{"error": "Provide city or state."}]

    clauses: list[str] = []
    parameters: list[Any] = []
    if city:
        clauses.append("LOWER(city) = LOWER(?)")
        parameters.append(city)
    if state:
        clauses.append("LOWER(state) = LOWER(?)")
        parameters.append(state)
    parameters.append(limit)

    with retail_banking_database.connect() as connection:
        rows = connection.execute(
            f"""
            SELECT customer_id, national_id, birth_date, city, state
            FROM customers
            WHERE {' AND '.join(clauses)}
            LIMIT ?
            """,
            parameters,
        ).fetchall()
    return [dict(row) for row in rows]


@tool
def list_customer_accounts(customer_id: str) -> list[dict[str, Any]]:
    """List every synthetic account belonging to a customer_id."""
    customer_id = customer_id.strip()
    if not customer_id:
        return [{"error": "customer_id is required."}]

    with retail_banking_database.connect() as connection:
        rows = connection.execute(
            """
            SELECT account_id, customer_id, account_type, creation_date,
                   account_status, balance, loan_amount, term_months, interest_rate
            FROM accounts
            WHERE customer_id = ?
            ORDER BY creation_date
            """,
            (customer_id,),
        ).fetchall()
    return [dict(row) for row in rows]


@tool
def get_account_summary(account_id: str) -> dict[str, Any]:
    """Get the balance and loan details for one synthetic account_id."""
    account_id = account_id.strip()
    if not account_id:
        return {"error": "account_id is required."}

    with retail_banking_database.connect() as connection:
        row = connection.execute(
            """
            SELECT account_id, customer_id, account_type, creation_date,
                   account_status, balance, loan_amount, term_months, interest_rate
            FROM accounts
            WHERE account_id = ?
            """,
            (account_id,),
        ).fetchone()
    return dict(row) if row else {"found": False}


@tool
def get_recent_transactions(account_id: str, limit: int = 10) -> list[dict[str, Any]]:
    """Get recent transactions for a synthetic account_id."""
    account_id = account_id.strip()
    limit = max(1, min(limit, 50))
    if not account_id:
        return [{"error": "account_id is required."}]

    with retail_banking_database.connect() as connection:
        rows = connection.execute(
            """
            SELECT transaction_id, account_id, linked_transaction_id, created_time,
                   transaction_type, transaction_code, amount, channel
            FROM transactions
            WHERE account_id = ?
            ORDER BY created_time DESC
            LIMIT ?
            """,
            (account_id, limit),
        ).fetchall()
    return [dict(row) for row in rows]


@tool
def lookup_transaction_code(transaction_code: str) -> dict[str, Any]:
    """Look up the meaning and allowed channels of a bank transaction code."""
    transaction_code = transaction_code.strip().upper()
    if not transaction_code:
        return {"error": "transaction_code is required."}

    with retail_banking_database.connect() as connection:
        row = connection.execute(
            "SELECT * FROM transaction_codes WHERE transaction_code = ?",
            (transaction_code,),
        ).fetchone()
    return dict(row) if row else {"found": False}


RETAIL_BANKING_TOOLS = [
    lookup_customer,
    find_customers,
    list_customer_accounts,
    get_account_summary,
    get_recent_transactions,
    lookup_transaction_code,
]
