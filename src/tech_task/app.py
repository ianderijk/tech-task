import polars as pl
import pandas as pd

from tech_task.helpers import DATA_DIR


def load_customers() -> pl.DataFrame | pd.DataFrame:
    """Load every JSON file in DATA_DIR / "customers" into a single DataFrame.

    Expected columns: cust_id, first_name, last_name
    """
    raise NotImplementedError


def load_products() -> pl.DataFrame | pd.DataFrame:
    """Load every JSON file in DATA_DIR / "products" into a single DataFrame.

    Expected columns: prod_id, name, price
    """
    raise NotImplementedError


def load_transactions() -> pl.DataFrame | pd.DataFrame:
    """Load every JSON file in DATA_DIR / "transactions" into a single DataFrame.

    Expected columns: tran_id, tran_date, cust_id, prod_id, reversal
    """
    raise NotImplementedError
