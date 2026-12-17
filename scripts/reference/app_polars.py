import os
from pathlib import Path
import json

import polars as pl

from tech_task.helpers import DATA_DIR


def load_file(file_path: Path) -> dict:
    with open(file_path, "r") as file:
        return json.load(file)


def find_files(folder: str) -> list[Path]:
    return [
        DATA_DIR / folder / x for x in os.listdir(DATA_DIR / folder) if x != "schema.py"
    ]


def create_dataframe(folder: str) -> pl.DataFrame:
    files = find_files(folder)
    data = [load_file(x) for x in files]
    return pl.DataFrame([x for x in data])


def load_customers() -> pl.DataFrame:
    return create_dataframe("customers")


def load_products() -> pl.DataFrame:
    return create_dataframe("products")


def load_transactions() -> pl.DataFrame:
    return create_dataframe("transactions")
