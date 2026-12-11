"""Idempotent reminder scan. It creates internal reminders only; it sends nothing."""
from datetime import date, timedelta
from backend.database import get_connection, log_activity


def run_daily_checks():
    today = date.today().isoformat()
    created = []
    with get_connection() as conn:
        invoices = conn.execute("SELECT id, customer, due_date FROM invoices WHERE status != 'Paid' AND due_date <= ?", (today,)).fetchall()
        tasks = conn.execute("SELECT id, title, due_date FROM tasks WHERE status != 'Completed' AND due_date <= ?", (today,)).fetchall()
        for row in invoices:
            cur = conn.execute("INSERT OR IGNORE INTO automation_reminders(source_type,source_id,title,due_date) VALUES (?,?,?,?)",
                ("invoice", row["id"], f"Follow up unpaid invoice for {row['customer']}", row["due_date"]))
            if cur.rowcount: created.append(f"invoice:{row['id']}")
        for row in tasks:
            cur = conn.execute("INSERT OR IGNORE INTO automation_reminders(source_type,source_id,title,due_date) VALUES (?,?,?,?)",
                ("task", row["id"], f"Review overdue task: {row['title']}", row["due_date"]))
            if cur.rowcount: created.append(f"task:{row['id']}")
        conn.commit()
    log_activity("Automation Scheduler", "Daily check completed", f"Created {len(created)} new internal reminders")
    return {"created_count": len(created), "created": created, "external_actions_executed": 0}


def list_reminders():
    with get_connection() as conn:
        return [dict(r) for r in conn.execute("SELECT * FROM automation_reminders ORDER BY due_date, id DESC").fetchall()]
