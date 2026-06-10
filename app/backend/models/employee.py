from pydantic import BaseModel
from typing import Optional

class EmployeeBase(BaseModel):
    employee_id: str
    name: str
    role: str

class EmployeeCreate(EmployeeBase):
    password: str

class Employee(EmployeeBase):
    pass
