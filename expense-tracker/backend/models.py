from pydantic import BaseModel, Field
from typing import Optional

class ExpenseCreate(BaseModel):
    amount: float = Field(..., gt=0, description="Amount must be positive")
    category: str = Field(..., min_length=1)
    description: Optional[str] = ""
    date: str = Field(..., description="Date in YYYY-MM-DD format")
    idempotency_key: Optional[str] = Field(None, description="Client-generated unique ID for safe retries")

class Expense(BaseModel):
    id: int
    amount: float
    category: str
    description: Optional[str]
    date: str
    idempotency_key: Optional[str]
    created_at: str
