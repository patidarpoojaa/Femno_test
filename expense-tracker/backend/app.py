from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from typing import List, Optional
import sqlite3
from contextlib import asynccontextmanager

from .database import init_db, get_db
from .models import ExpenseCreate, Expense

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Initialize database on startup
    init_db()
    yield

app = FastAPI(title="Expense Tracker API", lifespan=lifespan)

# Allow CORS for the frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # In production, restrict to actual frontend origin
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.post("/expenses", response_model=Expense, status_code=201)
def create_expense(expense: ExpenseCreate):
    with get_db() as conn:
        cursor = conn.cursor()
        
        # If idempotency_key is provided, try to fetch the existing record first
        if expense.idempotency_key:
            cursor.execute("SELECT * FROM expenses WHERE idempotency_key = ?", (expense.idempotency_key,))
            existing = cursor.fetchone()
            if existing:
                return dict(existing)
                
        try:
            cursor.execute("""
                INSERT INTO expenses (amount, category, description, date, idempotency_key)
                VALUES (?, ?, ?, ?, ?)
            """, (expense.amount, expense.category, expense.description, expense.date, expense.idempotency_key))
            
            expense_id = cursor.lastrowid
            conn.commit()
            
            cursor.execute("SELECT * FROM expenses WHERE id = ?", (expense_id,))
            new_expense = cursor.fetchone()
            return dict(new_expense)
            
        except sqlite3.IntegrityError:
            # Fallback for uniqueness constraint on idempotency_key (just in case of race conditions)
            if expense.idempotency_key:
                cursor.execute("SELECT * FROM expenses WHERE idempotency_key = ?", (expense.idempotency_key,))
                existing = cursor.fetchone()
                if existing:
                    return dict(existing)
            raise HTTPException(status_code=400, detail="Error creating expense")

@app.get("/expenses", response_model=List[Expense])
def get_expenses(
    category: Optional[str] = Query(None, description="Filter by category"),
    sort: Optional[str] = Query(None, description="Sort order, e.g., 'date_desc'")
):
    with get_db() as conn:
        cursor = conn.cursor()
        
        query = "SELECT * FROM expenses"
        params = []
        
        if category:
            query += " WHERE category = ?"
            params.append(category)
            
        if sort == "date_desc":
            query += " ORDER BY date DESC, id DESC"
        elif sort == "date_asc":
            query += " ORDER BY date ASC, id ASC"
        else:
            query += " ORDER BY id DESC" # Default sort
            
        cursor.execute(query, params)
        expenses = cursor.fetchall()
        
        return [dict(row) for row in expenses]

@app.get("/expenses/summary")
def get_expenses_summary():
    # Nice to have: Summary view
    with get_db() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT category, SUM(amount) as total
            FROM expenses
            GROUP BY category
            ORDER BY total DESC
        """)
        summary = cursor.fetchall()
        return [{"category": row["category"], "total": row["total"]} for row in summary]
