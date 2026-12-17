from pydantic import BaseModel
from datetime import date


class Transaction(BaseModel):
    tran_id: int
    tran_date: date
    cust_id: str
    prod_id: int
    reversal: int | None
