"""Generate the JSON input files for the technical test.

Writes one record per JSON file, named with a uuid4, into the customers/,
products/ and transactions/ directories under src/tech_task/data/.

Output is deterministic for a given SEED (the uuid4 filenames come from the
seeded RNG as well), so the expected test answers stay the same on every run.

Usage:
    uv run python scripts/generate_data.py
"""

import random
import uuid
from datetime import date, timedelta
from pathlib import Path

from pydantic import BaseModel

from tech_task.data.customers.schema import Customer
from tech_task.data.products.schema import Product
from tech_task.data.transactions.schema import Transaction

SEED = 20261215
DATA_DIR = Path(__file__).resolve().parents[1] / "src" / "tech_task" / "data"

START = date(2026, 3, 1)
END = date(2026, 5, 31)

N_CUSTOMERS = 30
N_INACTIVE_CUSTOMERS = 2  # customers with no transactions (tests LEFT JOINs)
N_SALES = 180
N_REFUNDS = 18  # each one fully reverses a single sale
N_CROSS_MONTH_REFUNDS = 6  # refunds that land in a later month than their sale
N_DUPLICATES = 10  # transactions written out twice with identical content

FIRST_NAMES = [
    "Olivia",
    "Noah",
    "Amelia",
    "George",
    "Isla",
    "Arthur",
    "Ava",
    "Leo",
    "Mia",
    "Oscar",
    "Ivy",
    "Harry",
    "Freya",
    "Jack",
    "Lily",
    "Charlie",
    "Grace",
    "Theo",
    "Sophia",
    "Finley",
    "Ella",
    "Alfie",
    "Rosie",
    "Henry",
    "Evie",
    "Thomas",
    "Poppy",
    "James",
    "Ruby",
    "Samuel",
]
LAST_NAMES = [
    "Smith",
    "Jones",
    "Taylor",
    "Brown",
    "Williams",
    "Wilson",
    "Johnson",
    "Davies",
    "Patel",
    "Robinson",
    "Wright",
    "Thompson",
    "Evans",
    "Walker",
    "White",
    "Roberts",
    "Green",
    "Hall",
    "Wood",
    "Jackson",
    "Clarke",
    "Khan",
]
PRODUCTS = [  # (name, price in pence)
    ("Wireless Mouse", 1999),
    ("Mechanical Keyboard", 8999),
    ("USB-C Hub", 3499),
    ("27in Monitor", 22999),
    ("Laptop Stand", 2999),
    ("Webcam", 4999),
    ("Noise Cancelling Headphones", 17999),
    ("Desk Lamp", 2499),
    ("Ergonomic Chair", 34999),
    ("Mouse Mat", 899),
    ("HDMI Cable", 799),
    ("External SSD 1TB", 9999),
]


def write_record(rng: random.Random, directory: Path, record: BaseModel) -> None:
    filename = uuid.UUID(int=rng.getrandbits(128), version=4)
    (directory / f"{filename}.json").write_text(record.model_dump_json(indent=2))


def clear_json(directory: Path) -> None:
    for path in directory.glob("*.json"):
        path.unlink()


def month_end(d: date) -> date:
    next_month = d.replace(day=28) + timedelta(days=4)
    return next_month - timedelta(days=next_month.day)


def build_customers(rng: random.Random) -> list[Customer]:
    names = set()
    while len(names) < N_CUSTOMERS:
        names.add((rng.choice(FIRST_NAMES), rng.choice(LAST_NAMES)))
    # Sort first: set iteration order varies between runs (string hash randomisation).
    ordered = sorted(names)
    rng.shuffle(ordered)
    return [
        Customer(cust_id=f"{i:03d}", first_name=first, last_name=last)
        for i, (first, last) in enumerate(ordered, start=1)
    ]


def build_products() -> list[Product]:
    return [
        Product(prod_id=i, name=name, price=price)
        for i, (name, price) in enumerate(PRODUCTS, start=1)
    ]


def build_transactions(
    rng: random.Random, customers: list[Customer], products: list[Product]
) -> list[Transaction]:
    active = [c.cust_id for c in customers[: N_CUSTOMERS - N_INACTIVE_CUSTOMERS]]
    prod_ids = [p.prod_id for p in products]
    n_days = (END - START).days

    # Sales are drafted without ids; ids are assigned after sorting by date.
    sales = []
    for _ in range(N_SALES):
        sales.append(
            {
                "tran_date": START + timedelta(days=rng.randint(0, n_days)),
                "cust_id": rng.choice(active),
                "prod_id": rng.choice(prod_ids),
            }
        )

    # Cross-month refunds: sale in the last week of March/April, refund early next month.
    late_in_month = [
        s
        for s in sales
        if s["tran_date"].month in (3, 4)
        and s["tran_date"].day >= month_end(s["tran_date"]).day - 7
    ]
    cross = rng.sample(late_in_month, k=N_CROSS_MONTH_REFUNDS)
    # Same-month refunds: sale and refund fall within the same month.
    cross_ids = {id(s) for s in cross}
    same_pool = [
        s
        for s in sales
        if id(s) not in cross_ids
        and month_end(s["tran_date"]).day - s["tran_date"].day >= 3
    ]
    same = rng.sample(same_pool, k=N_REFUNDS - N_CROSS_MONTH_REFUNDS)

    refunds = []
    for sale in cross:
        next_month_start = month_end(sale["tran_date"]) + timedelta(days=1)
        refund_date = next_month_start + timedelta(days=rng.randint(0, 9))
        refunds.append({**sale, "tran_date": refund_date, "original": sale})
    for sale in same:
        max_gap = (month_end(sale["tran_date"]) - sale["tran_date"]).days
        refund_date = sale["tran_date"] + timedelta(
            days=rng.randint(1, min(max_gap, 10))
        )
        refunds.append({**sale, "tran_date": refund_date, "original": sale})

    # Assign incrementing ids in date order; on the same day, sales before refunds.
    events = sorted(
        [(s["tran_date"], 0, i, s) for i, s in enumerate(sales)]
        + [(r["tran_date"], 1, i, r) for i, r in enumerate(refunds)],
        key=lambda e: e[:3],
    )
    for tran_id, (*_, event) in enumerate(events, start=1):
        event["tran_id"] = tran_id

    transactions = []
    for *_, event in events:
        original = event.get("original")
        transactions.append(
            Transaction(
                tran_id=event["tran_id"],
                tran_date=event["tran_date"],
                cust_id=event["cust_id"],
                prod_id=event["prod_id"],
                reversal=original["tran_id"] if original else None,
            )
        )
    return transactions


def main() -> None:
    rng = random.Random(SEED)
    customers = build_customers(rng)
    products = build_products()
    transactions = build_transactions(rng, customers, products)

    # Exact duplicates: include at least one refund so dedup must happen before netting.
    refunds = [t for t in transactions if t.reversal is not None]
    sales = [t for t in transactions if t.reversal is None]
    duplicates = [rng.choice(refunds)] + rng.sample(sales, k=N_DUPLICATES - 1)

    for name, records in [
        ("customers", customers),
        ("products", products),
        ("transactions", transactions + duplicates),
    ]:
        directory = DATA_DIR / name
        clear_json(directory)
        for record in records:
            write_record(rng, directory, record)

    by_id = {t.tran_id: t for t in transactions}
    cross_month = [
        t for t in refunds if t.tran_date.month != by_id[t.reversal].tran_date.month
    ]
    print(
        f"customers:    {len(customers)} ({N_INACTIVE_CUSTOMERS} with no transactions)"
    )
    print(f"products:     {len(products)}")
    print(
        f"transactions: {len(transactions)} unique "
        f"({len(sales)} sales, {len(refunds)} refunds, {len(cross_month)} cross-month), "
        f"{len(duplicates)} exact duplicates -> {len(transactions) + len(duplicates)} files"
    )


if __name__ == "__main__":
    main()
