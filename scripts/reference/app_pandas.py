import os
from pathlib import Path
import json

import pandas as pd

from tech_task.helpers import DATA_DIR


def load_file(file_path: Path) -> dict:
    with open(file_path, "r") as file:
        return json.load(file)


def find_files(folder: str) -> list[Path]:
    return [
        DATA_DIR / folder / x for x in os.listdir(DATA_DIR / folder) if x != "schema.py"
    ]


def create_dataframe(folder: str) -> pd.DataFrame:
    files = find_files(folder)
    data = [load_file(x) for x in files]
    return pd.DataFrame([x for x in data])


def load_customers() -> pd.DataFrame:
    return create_dataframe("customers")


def load_products() -> pd.DataFrame:
    return create_dataframe("products")


def load_transactions() -> pd.DataFrame:
    return create_dataframe("transactions")
