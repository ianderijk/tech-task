from pydantic import BaseModel


class Customer(BaseModel):
    cust_id: str
    first_name: str
    last_name: str
