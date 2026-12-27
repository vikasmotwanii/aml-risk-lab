"""Generate synthetic customer profiles and payment records for AML monitoring."""

import random
from datetime import date, timedelta

import pandas as pd


DEFAULT_CUSTOMER_COUNT = 500
DEFAULT_TRANSACTION_COUNT = 10000


def generate_data(seed=42, customer_count=DEFAULT_CUSTOMER_COUNT, transaction_count=DEFAULT_TRANSACTION_COUNT):
    """Return customer and transaction DataFrames for the March 2027 simulation.

    The seed controls all random choices so identical inputs generate identical
    records. The data is fictional and must not be used as evidence of actual
    customer behaviour or financial crime.
    """
    random_generator = random.Random(seed)

    customers = []
    for number in range(1, customer_count + 1):
        customers.append({
            "customer_id": f"C{number:03}",
            "customer_type": random_generator.choice(["Retail", "Small business", "Corporate"]),
            "kyc_status": random_generator.choices(
                ["Verified", "Review required", "Pending"], weights=[90, 7, 3]
            )[0],
        })

    # Amounts have different typical ranges for different customer types.
    typical_amount = {"Retail": 300, "Small business": 1500, "Corporate": 6000}
    transactions = []
    for number in range(1, transaction_count + 1):
        customer = random_generator.choice(customers)
        amount = typical_amount[customer["customer_type"]]
        amount = round(amount * random_generator.lognormvariate(0, 0.65), 2)
        purpose_complete = random_generator.random() > 0.05
        counterparty_complete = random_generator.random() > (
            0.25 if not purpose_complete else 0.04
        )
        transactions.append({
            "transaction_id": f"T{number:05}",
            "customer_id": customer["customer_id"],
            "date": date(2027, 3, 1) + timedelta(days=random_generator.randrange(31)),
            "amount_eur": amount,
            "channel": random_generator.choice(["Transfer", "Card", "Digital wallet"]),
            "payment_purpose_complete": purpose_complete,
            "counterparty_complete": counterparty_complete,
        })

    return pd.DataFrame(customers), pd.DataFrame(transactions)


if __name__ == "__main__":
    customers, transactions = generate_data()
    print(f"Generated {len(customers)} fictional customers and {len(transactions)} transactions.")
    print(transactions.head().to_string(index=False))
