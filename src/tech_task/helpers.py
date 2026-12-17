from pathlib import Path
from typing import Literal

import duckdb
import pandas as pd
import polars as pl

DATA_DIR = Path(__file__).parent / "data"
QUERIES_DIR = Path(__file__).parent / "queries"


class Database:
    """An in-memory DuckDB database with each DataFrame registered as a table.

    The keys of `dataframes` become the table names, e.g.
    Database({"customers": customers_df}) lets SQL refer to `customers`.
    """

    def __init__(self, dataframes: dict[str, pl.DataFrame | pd.DataFrame]) -> None:
        self.dataframes = dataframes
        self.connection = duckdb.connect()
        for name, df in dataframes.items():
            self.connection.register(name, df)

    def _return_as(self) -> Literal["polars", "pandas"]:
        df = next(iter(self.dataframes.values()))
        return "polars" if isinstance(df, pl.DataFrame) else "pandas"

    def _read_sql(self, query_file_name: str) -> str:
        sql = (QUERIES_DIR / f"{query_file_name}.sql").read_text()
        if not duckdb.extract_statements(sql):
            raise ValueError(f"{query_file_name}.sql does not contain a query yet")
        return sql

    def create_view(self, query_file_name: str) -> None:
        """Create a view named <query_file_name> from the SELECT in its .sql file.

        Once created, later queries can select from it like any other table.
        """
        sql = self._read_sql(query_file_name)
        # Drop a trailing semicolon (and any comment after it) so the SELECT can
        # be embedded in CREATE VIEW. Semicolons inside strings are left alone.
        last_token = [
            position
            for position, kind in duckdb.tokenize(sql)
            if kind != duckdb.token_type.comment
        ][-1]
        if sql[last_token] == ";":
            sql = sql[:last_token]
        self.connection.execute(f"create view {query_file_name} as {sql}")

    def query(self, query_file_name: str) -> pl.DataFrame | pd.DataFrame:
        """Run QUERIES_DIR / "<query_file_name>.sql" and return its rows."""
        result = self.connection.sql(self._read_sql(query_file_name))
        if result is None:
            raise ValueError(f"{query_file_name}.sql does not end with a SELECT")

        match self._return_as():
            case "polars":
                return result.pl()
            case "pandas":
                return result.df()

    def close(self) -> None:
        self.connection.close()
