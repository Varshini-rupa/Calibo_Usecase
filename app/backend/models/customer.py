from pydantic import BaseModel, EmailStr
from typing import Optional

class CustomerBase(BaseModel):
    customer_id: str
    name: str
    email: EmailStr

class CustomerCreate(CustomerBase):
    password: str

class Customer(CustomerBase):
    pass
