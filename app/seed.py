from __future__ import annotations

import random
import sqlite3
from datetime import datetime, timedelta

from app.db import DB_PATH, execute_script, fetch_one, get_connection


CATEGORIES_TO_MERCHANTS = {
    "food": ["Swiggy", "Zomato", "Cafe Delhi", "Fresh Bites"],
    "travel": ["Uber", "Ola", "IRCTC", "IndiGo"],
    "shopping": ["Amazon", "Flipkart", "Myntra", "Local Store"],
    "bills": ["Airtel", "Jio", "BESCOM", "Water Board"],
    "entertainment": ["Netflix", "BookMyShow", "Spotify", "PVR"],
    "health": ["Apollo Pharmacy", "Practo", "MedPlus", "HealthKart"],
}


def ensure_database() -> None:
    execute_script(
        """
        CREATE TABLE IF NOT EXISTS transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            amount REAL NOT NULL CHECK(amount >= 0),
            category TEXT NOT NULL,
            merchant TEXT NOT NULL,
            transaction_date TIMESTAMP NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_transactions_user_date
            ON transactions (user_id, transaction_date);
        CREATE INDEX IF NOT EXISTS idx_transactions_user_category_date
            ON transactions (user_id, category, transaction_date);
        CREATE INDEX IF NOT EXISTS idx_transactions_user_merchant_date
            ON transactions (user_id, merchant, transaction_date);
        """
    )

    existing = fetch_one("SELECT COUNT(*) AS row_count FROM transactions")
    if existing and existing["row_count"] > 0:
        return

    with get_connection() as connection:
        _seed_transactions(connection)
        connection.commit()


def _seed_transactions(connection: sqlite3.Connection) -> None:
    rng = random.Random(7)
    now = datetime.now()

    for user_id in (1, 2, 3):
        for day_offset in range(90):
            current_date = now - timedelta(days=day_offset)
            daily_transaction_count = rng.randint(1, 4)
            for _ in range(daily_transaction_count):
                category = rng.choice(list(CATEGORIES_TO_MERCHANTS.keys()))
                merchant = rng.choice(CATEGORIES_TO_MERCHANTS[category])
                amount = round(rng.uniform(8.0, 220.0), 2)
                connection.execute(
                    """
                    INSERT INTO transactions (user_id, amount, category, merchant, transaction_date)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (
                        user_id,
                        amount,
                        category,
                        merchant,
                        current_date.replace(
                            hour=rng.randint(8, 22),
                            minute=rng.randint(0, 59),
                            second=rng.randint(0, 59),
                            microsecond=0,
                        ).isoformat(sep=" "),
                    ),
                )
