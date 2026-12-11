import os
import sqlite3
from pathlib import Path

DB_PATH = os.getenv("DATABASE_PATH", str(Path(__file__).resolve().parent.parent / "bizagent.db"))

def get_connection():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

def init_db():
    with get_connection() as conn:
        conn.executescript("""
        CREATE TABLE IF NOT EXISTS invoices (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer TEXT NOT NULL,
            description TEXT NOT NULL,
            amount REAL NOT NULL CHECK(amount >= 0),
            due_date TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'Unpaid',
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS payments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            invoice_id INTEGER,
            payer TEXT NOT NULL,
            amount REAL NOT NULL CHECK(amount >= 0),
            method TEXT NOT NULL DEFAULT 'Bank transfer',
            status TEXT NOT NULL DEFAULT 'Pending',
            paid_on TEXT,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(invoice_id) REFERENCES invoices(id) ON DELETE SET NULL
        );
        CREATE TABLE IF NOT EXISTS customers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT,
            request TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'Open',
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS suppliers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT,
            product TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'Active',
            notes TEXT DEFAULT '',
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            description TEXT DEFAULT '',
            due_date TEXT NOT NULL,
            priority TEXT NOT NULL DEFAULT 'Medium',
            status TEXT NOT NULL DEFAULT 'Pending',
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS approvals (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            action_type TEXT NOT NULL,
            description TEXT NOT NULL,
            payload TEXT DEFAULT '',
            status TEXT NOT NULL DEFAULT 'Awaiting approval',
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS activity_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            agent TEXT NOT NULL,
            action TEXT NOT NULL,
            details TEXT NOT NULL,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS business_memory (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            memory_key TEXT NOT NULL UNIQUE,
            memory_value TEXT NOT NULL,
            updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS automation_reminders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            source_type TEXT NOT NULL,
            source_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            due_date TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'Open',
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(source_type, source_id)
        );
        """)
        count = conn.execute("SELECT COUNT(*) FROM invoices").fetchone()[0]
        if count == 0:
            conn.execute("INSERT INTO invoices(customer,description,amount,due_date,status) VALUES (?,?,?,?,?)",
                         ("Aarav Traders", "Website development", 25000, "2026-12-20", "Unpaid"))
            conn.execute("INSERT INTO invoices(customer,description,amount,due_date,status) VALUES (?,?,?,?,?)",
                         ("BlueSky Cafe", "Monthly maintenance", 8500, "2026-12-15", "Paid"))
            conn.execute("INSERT INTO payments(invoice_id,payer,amount,method,status,paid_on) VALUES (?,?,?,?,?,?)",
                         (2, "BlueSky Cafe", 8500, "UPI", "Completed", "2026-12-05"))
            conn.execute("INSERT INTO customers(name,email,request,status) VALUES (?,?,?,?)",
                         ("Aarav Sharma", "aarav@example.com", "Please share the project delivery timeline.", "Open"))
            conn.execute("INSERT INTO suppliers(name,email,product,status,notes) VALUES (?,?,?,?,?)",
                         ("TechParts Supplies", "sales@example.com", "Computer accessories", "Active", "Usual delivery: 5 days"))
            conn.execute("INSERT INTO tasks(title,description,due_date,priority,status) VALUES (?,?,?,?,?)",
                         ("Follow up on unpaid invoice", "Contact Aarav Traders regarding invoice.", "2026-12-13", "High", "Pending"))
        conn.commit()

def log_activity(agent, action, details):
    with get_connection() as conn:
        conn.execute("INSERT INTO activity_logs(agent,action,details) VALUES (?,?,?)",
                     (agent, action, details))
        conn.commit()
