from pydantic import BaseModel


class Product(BaseModel):
    prod_id: int
    name: str
    price: int
