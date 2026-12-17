import pandas as pd
import polars as pl
import pytest

from tech_task.app import load_customers, load_products, load_transactions
from tech_task.helpers import Database


@pytest.fixture
def database():
    db = Database(
        {
            "customers": load_customers(),
            "products": load_products(),
            "transactions": load_transactions(),
        }
    )
    yield db
    db.close()


@pytest.fixture
def database_with_views(database):
    database.create_view("deduplicated_transactions")
    database.create_view("sales")
    return database


def rows(df):
    """Return a DataFrame's rows as a list of tuples, with None for missing values."""
    if isinstance(df, pl.DataFrame):
        return df.rows()
    return [
        tuple(None if pd.isna(value) else value for value in row)
        for row in df.itertuples(index=False)
    ]


def view_columns(database, view):
    return set(database.connection.sql(f"select * from {view} limit 0").columns)


@pytest.mark.parametrize(
    ("loader", "expected_rows", "expected_columns"),
    [
        (load_customers, 30, {"cust_id", "first_name", "last_name"}),
        (load_products, 12, {"prod_id", "name", "price"}),
        (
            load_transactions,
            208,
            {"tran_id", "tran_date", "cust_id", "prod_id", "reversal"},
        ),
    ],
    ids=["customers", "products", "transactions"],
)
def test_load_data(loader, expected_rows, expected_columns):
    df = loader()

    assert isinstance(df, (pd.DataFrame, pl.DataFrame)), (
        f"expected a pandas or polars DataFrame, got {type(df).__name__}"
    )
    assert expected_columns <= set(df.columns), (
        f"missing columns: {sorted(expected_columns - set(df.columns))}"
    )
    assert len(df) == expected_rows

    if "cust_id" in expected_columns:
        cust_ids = set(df["cust_id"].to_list())
        assert all(isinstance(c, str) and len(c) == 3 for c in cust_ids), (
            'cust_id values should be 3-character strings, e.g. "001"'
        )
        assert "001" in cust_ids


def test_deduplicated_transactions(database):
    database.create_view("deduplicated_transactions")

    missing = {"tran_id", "tran_date", "cust_id", "prod_id", "reversal"} - view_columns(
        database, "deduplicated_transactions"
    )
    assert not missing, f"missing columns: {sorted(missing)}"

    [(row_count, unique_ids)] = database.connection.sql(
        "select count(*), count(distinct tran_id) from deduplicated_transactions"
    ).fetchall()
    assert unique_ids == row_count, "some transactions still appear more than once"
    assert row_count == 198


def test_customers_without_purchases(database):
    result = database.query("customers_without_purchases")

    assert rows(result) == [("029",), ("030",)]


def test_sales(database):
    database.create_view("deduplicated_transactions")
    database.create_view("sales")

    missing = {"tran_id", "tran_date", "cust_id", "prod_id", "refund_date"} - view_columns(
        database, "sales"
    )
    assert not missing, f"missing columns: {sorted(missing)}"

    [(row_count, unique_ids, refunded, refunded_next_month, refunded_before_sale)] = (
        database.connection.sql(
            """
            select
                count(*),
                count(distinct tran_id),
                count(refund_date),
                count(*) filter (
                    date_trunc('month', refund_date::date)
                    > date_trunc('month', tran_date::date)
                ),
                count(*) filter (refund_date::date < tran_date::date)
            from sales
            """
        ).fetchall()
    )
    assert unique_ids == row_count, "each sale should appear exactly once"
    assert row_count == 180, "sales should not include refunds"
    assert refunded == 18, "expected 18 sales to have a refund_date"
    assert refunded_next_month == 6, "expected 6 sales to be refunded in a later month"
    assert refunded_before_sale == 0, "no sale can be refunded before it took place"


def test_top_customer(database_with_views):
    result = database_with_views.query("top_customer")

    assert rows(result) == [("015", "£1323.90")]


def test_monthly_revenue(database_with_views):
    result = database_with_views.query("monthly_revenue")

    assert rows(result) == [
        ("2026-03", 544540, None),
        ("2026-04", 389651, -154889),
        ("2026-05", 497347, 107696),
    ]


def test_top_products_per_month(database_with_views):
    result = database_with_views.query("top_products_per_month")

    assert rows(result) == [
        ("2026-03", "Mechanical Keyboard", 10),
        ("2026-03", "Desk Lamp", 6),
        ("2026-03", "HDMI Cable", 6),
        ("2026-03", "USB-C Hub", 6),
        ("2026-04", "Webcam", 9),
        ("2026-04", "HDMI Cable", 6),
        ("2026-05", "Wireless Mouse", 10),
        ("2026-05", "Noise Cancelling Headphones", 6),
        ("2026-05", "Webcam", 6),
    ]


def test_customers_every_month(database_with_views):
    result = database_with_views.query("customers_every_month")

    assert rows(result) == [
        (cust_id,)
        for cust_id in [
            "002", "005", "006", "008", "009", "010", "011", "012", "013", "014",
            "015", "017", "018", "019", "022", "023", "024", "026", "027", "028",
        ]
    ]
