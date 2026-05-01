import pytest
from fastapi.testclient import TestClient
import sqlite3
import os

from backend.app import app
from backend.database import get_db

# Override the database for testing
TEST_DB_FILE = os.path.join(os.path.dirname(__file__), "test_expenses.db")

@pytest.fixture(autouse=True)
def setup_test_db():
    # Setup
    conn = sqlite3.connect(TEST_DB_FILE)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS expenses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            amount REAL NOT NULL,
            category TEXT NOT NULL,
            description TEXT,
            date TEXT NOT NULL,
            idempotency_key TEXT UNIQUE,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.commit()
    conn.close()

    # Override get_db
    def override_get_db():
        conn = sqlite3.connect(TEST_DB_FILE)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
        finally:
            conn.close()
            
    app.dependency_overrides[get_db] = override_get_db
    
    yield
    
    # Teardown
    if os.path.exists(TEST_DB_FILE):
        os.remove(TEST_DB_FILE)

client = TestClient(app)

def test_create_expense():
    response = client.post(
        "/expenses",
        json={
            "amount": 500.50,
            "category": "Food",
            "description": "Lunch",
            "date": "2026-05-01",
            "idempotency_key": "test-key-1"
        }
    )
    assert response.status_code == 201
    data = response.json()
    assert data["amount"] == 500.50
    assert data["category"] == "Food"
    assert data["description"] == "Lunch"

def test_idempotency():
    # First request
    client.post(
        "/expenses",
        json={
            "amount": 200,
            "category": "Transport",
            "date": "2026-05-01",
            "idempotency_key": "test-key-2"
        }
    )
    
    # Second identical request with same key
    response = client.post(
        "/expenses",
        json={
            "amount": 200,
            "category": "Transport",
            "date": "2026-05-01",
            "idempotency_key": "test-key-2"
        }
    )
    # Should still be 201 (or 200) and return the same data, not error
    assert response.status_code == 201
    data = response.json()
    assert data["amount"] == 200

def test_get_expenses():
    # Insert test data
    client.post("/expenses", json={"amount": 100, "category": "Food", "date": "2026-05-01", "idempotency_key": "key1"})
    client.post("/expenses", json={"amount": 200, "category": "Transport", "date": "2026-05-02", "idempotency_key": "key2"})
    
    response = client.get("/expenses")
    assert response.status_code == 200
    data = response.json()
    assert len(data) >= 2
    
def test_filter_expenses():
    client.post("/expenses", json={"amount": 100, "category": "Shopping", "date": "2026-05-01", "idempotency_key": "key3"})
    
    response = client.get("/expenses?category=Shopping")
    assert response.status_code == 200
    data = response.json()
    assert all(item["category"] == "Shopping" for item in data)
