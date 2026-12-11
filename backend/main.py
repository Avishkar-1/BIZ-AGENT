from datetime import date
from contextlib import asynccontextmanager
import os
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from backend.database import init_db, get_connection, log_activity
from agents.engine import business_summary, run_agent, draft_customer_reply, draft_supplier_followup
from agents.orchestrator import orchestrate
from agents.documents import extract_invoice_fields
from backend.automation import run_daily_checks, list_reminders
import json
import re

@asynccontextmanager
async def lifespan(app):
    init_db()
    scheduler_enabled = os.getenv("BIZAGENT_ENABLE_SCHEDULER", "false").lower() == "true"
    if scheduler_enabled:
        from backend.scheduler import start_scheduler
        start_scheduler()
    try:
        yield
    finally:
        if scheduler_enabled:
            from backend.scheduler import stop_scheduler
            stop_scheduler()

app = FastAPI(title="BizAgent API", version="1.0.0",
              description="Python-based autonomous business operations demo API",
              lifespan=lifespan)

class InvoiceIn(BaseModel):
    customer: str = Field(min_length=1, max_length=120)
    description: str = Field(min_length=1, max_length=300)
    amount: float = Field(gt=0)
    due_date: str

class PaymentIn(BaseModel):
    invoice_id: int | None = None
    payer: str = Field(min_length=1, max_length=120)
    amount: float = Field(gt=0)
    method: str = "Bank transfer"

class CustomerIn(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    email: str = ""
    request: str = Field(min_length=1, max_length=1000)

class SupplierIn(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    email: str = ""
    product: str = Field(min_length=1, max_length=200)
    notes: str = ""

class TaskIn(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    description: str = ""
    due_date: str
    priority: str = "Medium"

class AgentIn(BaseModel):
    agent: str
    instruction: str

def rows(query, params=()):
    with get_connection() as conn:
        return [dict(r) for r in conn.execute(query, params).fetchall()]

@app.get("/health")
def health():
    return {"status": "ok", "app": "BizAgent"}

@app.get("/dashboard")
def dashboard():
    return business_summary()

@app.get("/invoices")
def list_invoices():
    return rows("SELECT * FROM invoices ORDER BY id DESC")

@app.post("/invoices")
def create_invoice(item: InvoiceIn):
    with get_connection() as conn:
        cur = conn.execute("INSERT INTO invoices(customer,description,amount,due_date) VALUES (?,?,?,?)",
                           (item.customer, item.description, item.amount, item.due_date))
        conn.commit()
        new_id = cur.lastrowid
    log_activity("Invoice Agent", "Created invoice", f"Invoice #{new_id} for {item.customer}")
    return {"id": new_id, "message": "Invoice created"}

@app.patch("/invoices/{invoice_id}/paid")
def mark_invoice_paid(invoice_id: int):
    with get_connection() as conn:
        cur = conn.execute("UPDATE invoices SET status='Paid' WHERE id=?", (invoice_id,))
        if cur.rowcount == 0:
            raise HTTPException(404, "Invoice not found")
        conn.commit()
    log_activity("Payment Agent", "Marked invoice paid", f"Invoice #{invoice_id}")
    return {"message": "Invoice marked as paid"}

@app.get("/payments")
def list_payments():
    return rows("SELECT * FROM payments ORDER BY id DESC")

@app.post("/payments")
def create_payment(item: PaymentIn):
    with get_connection() as conn:
        if item.invoice_id is not None:
            exists = conn.execute("SELECT id FROM invoices WHERE id=?", (item.invoice_id,)).fetchone()
            if not exists:
                raise HTTPException(404, "Invoice not found")
        cur = conn.execute("INSERT INTO payments(invoice_id,payer,amount,method) VALUES (?,?,?,?)",
                           (item.invoice_id, item.payer, item.amount, item.method))
        conn.commit()
        pid = cur.lastrowid
    log_activity("Payment Agent", "Recorded payment", f"Payment #{pid} recorded as Pending")
    return {"id": pid, "message": "Payment recorded as pending"}

@app.get("/customers")
def list_customers():
    return rows("SELECT * FROM customers ORDER BY id DESC")

@app.post("/customers")
def create_customer(item: CustomerIn):
    with get_connection() as conn:
        cur = conn.execute("INSERT INTO customers(name,email,request) VALUES (?,?,?)",
                           (item.name, item.email, item.request))
        conn.commit()
        cid = cur.lastrowid
    log_activity("Customer Agent", "Added customer request", f"Request #{cid} from {item.name}")
    return {"id": cid, "message": "Customer request added"}

@app.patch("/customers/{customer_id}/resolved")
def resolve_customer(customer_id: int):
    with get_connection() as conn:
        cur = conn.execute("UPDATE customers SET status='Resolved' WHERE id=?", (customer_id,))
        if not cur.rowcount:
            raise HTTPException(404, "Customer request not found")
        conn.commit()
    log_activity("Customer Agent", "Resolved request", f"Request #{customer_id}")
    return {"message": "Request resolved"}

@app.get("/suppliers")
def list_suppliers():
    return rows("SELECT * FROM suppliers ORDER BY id DESC")

@app.post("/suppliers")
def create_supplier(item: SupplierIn):
    with get_connection() as conn:
        cur = conn.execute("INSERT INTO suppliers(name,email,product,notes) VALUES (?,?,?,?)",
                           (item.name, item.email, item.product, item.notes))
        conn.commit()
        sid = cur.lastrowid
    log_activity("Supplier Agent", "Added supplier", f"Supplier #{sid}: {item.name}")
    return {"id": sid, "message": "Supplier added"}

@app.get("/tasks")
def list_tasks():
    return rows("SELECT * FROM tasks ORDER BY CASE priority WHEN 'High' THEN 1 WHEN 'Medium' THEN 2 ELSE 3 END, due_date")

@app.post("/tasks")
def create_task(item: TaskIn):
    if item.priority not in ("Low", "Medium", "High"):
        raise HTTPException(400, "Priority must be Low, Medium, or High")
    with get_connection() as conn:
        cur = conn.execute("INSERT INTO tasks(title,description,due_date,priority) VALUES (?,?,?,?)",
                           (item.title, item.description, item.due_date, item.priority))
        conn.commit()
        tid = cur.lastrowid
    log_activity("Task Agent", "Created task", f"Task #{tid}: {item.title}")
    return {"id": tid, "message": "Task created"}

@app.patch("/tasks/{task_id}/complete")
def complete_task(task_id: int):
    with get_connection() as conn:
        cur = conn.execute("UPDATE tasks SET status='Completed' WHERE id=?", (task_id,))
        if not cur.rowcount:
            raise HTTPException(404, "Task not found")
        conn.commit()
    log_activity("Task Agent", "Completed task", f"Task #{task_id}")
    return {"message": "Task completed"}

@app.get("/approvals")
def list_approvals():
    return rows("SELECT * FROM approvals ORDER BY id DESC")

@app.patch("/approvals/{approval_id}/approve")
def approve_item(approval_id: int):
    with get_connection() as conn:
        row = conn.execute("SELECT status FROM approvals WHERE id=?", (approval_id,)).fetchone()
        if not row:
            raise HTTPException(404, "Approval request not found")
        if row["status"] != "Awaiting approval":
            raise HTTPException(409, "This approval request is no longer awaiting review")
        conn.execute("UPDATE approvals SET status='Approved for manual execution' WHERE id=?", (approval_id,))
        conn.commit()
    log_activity("Human Review", "Approved request", f"Approval #{approval_id}; no external action executed")
    return {"message": "Approved for manual execution only"}

@app.get("/activity")
def activity():
    return rows("SELECT * FROM activity_logs ORDER BY id DESC LIMIT 100")

@app.post("/agent/run")
def agent_run(item: AgentIn):
    return run_agent(item.agent, item.instruction)

@app.post("/agent/customer-draft")
def customer_draft(payload: dict):
    return {"draft": draft_customer_reply(payload.get("name", "Customer"), payload.get("request", ""))}

@app.post("/agent/supplier-draft")
def supplier_draft(payload: dict):
    return {"draft": draft_supplier_followup(payload.get("name", "Supplier"), payload.get("product", "product"))}


class MemoryIn(BaseModel):
    key: str = Field(min_length=1, max_length=100)
    value: str = Field(min_length=1, max_length=2000)

class OrchestrateIn(BaseModel):
    instruction: str = Field(min_length=1, max_length=4000)

class DocumentIn(BaseModel):
    document_name: str = Field(default="uploaded-document", max_length=200)
    text: str = Field(min_length=10, max_length=20000)

class EmailApprovalIn(BaseModel):
    recipient: str = Field(min_length=5, max_length=254)
    subject: str = Field(min_length=1, max_length=200)
    body: str = Field(min_length=1, max_length=10000)

@app.post("/agent/orchestrate")
def agent_orchestrate(item: OrchestrateIn):
    return orchestrate(item.instruction)

@app.get("/memory")
def memory_list():
    with get_connection() as conn:
        return [dict(r) for r in conn.execute("SELECT * FROM business_memory ORDER BY updated_at DESC").fetchall()]

@app.post("/memory")
def memory_save(item: MemoryIn):
    with get_connection() as conn:
        conn.execute("INSERT INTO business_memory(memory_key,memory_value,updated_at) VALUES (?,?,CURRENT_TIMESTAMP) "
                     "ON CONFLICT(memory_key) DO UPDATE SET memory_value=excluded.memory_value, updated_at=CURRENT_TIMESTAMP",
                     (item.key.strip(), item.value.strip()))
        conn.commit()
    log_activity("Business Memory", "Saved business note", item.key)
    return {"message": "Business note saved", "key": item.key}

@app.delete("/memory/{key}")
def memory_delete(key: str):
    with get_connection() as conn:
        cur = conn.execute("DELETE FROM business_memory WHERE memory_key=?", (key,))
        conn.commit()
    if not cur.rowcount:
        raise HTTPException(404, "Memory key not found")
    log_activity("Business Memory", "Deleted business note", key)
    return {"message": "Business note deleted"}

@app.post("/documents/analyze")
def document_analyze(item: DocumentIn):
    result = extract_invoice_fields(item.text)
    result["document_name"] = item.document_name
    log_activity("Document Agent", "Analyzed document", item.document_name)
    return result

@app.post("/automation/run-daily-check")
def automation_run():
    return run_daily_checks()

@app.get("/automation/reminders")
def automation_reminders():
    return list_reminders()

@app.post("/integrations/email/prepare")
def prepare_email_approval(item: EmailApprovalIn):
    if not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", item.recipient):
        raise HTTPException(400, "Enter a valid recipient email address")
    payload = json.dumps({"recipient": item.recipient, "subject": item.subject, "body": item.body})
    with get_connection() as conn:
        cur = conn.execute("INSERT INTO approvals(action_type,description,payload) VALUES (?,?,?)",
            ("email", f"Email to {item.recipient}: {item.subject}", payload))
        conn.commit()
        approval_id = cur.lastrowid
    log_activity("Email Integration", "Prepared email approval", f"Approval #{approval_id}; not sent")
    return {"approval_id": approval_id, "status": "Awaiting approval", "message": "Email draft queued. It has not been sent."}

@app.post("/integrations/email/send-approved/{approval_id}")
def send_approved_email(approval_id: int):
    """Send only after approval and only when SMTP credentials are configured."""
    import os, smtplib
    from email.message import EmailMessage
    with get_connection() as conn:
        row = conn.execute("SELECT * FROM approvals WHERE id=?", (approval_id,)).fetchone()
        if not row:
            raise HTTPException(404, "Approval not found")
        if row["status"] != "Approved for manual execution":
            raise HTTPException(409, "Approve this email in the approval queue before sending")
        if row["action_type"] != "email":
            raise HTTPException(400, "This approval is not an email")
        try:
            payload = json.loads(row["payload"] or "{}")
        except ValueError:
            raise HTTPException(400, "Email approval payload is invalid")
    host=os.getenv("BIZAGENT_SMTP_HOST", "").strip()
    user=os.getenv("BIZAGENT_SMTP_USERNAME", "").strip()
    password=os.getenv("BIZAGENT_SMTP_PASSWORD", "")
    sender=os.getenv("BIZAGENT_SMTP_FROM", user).strip()
    if not all([host,user,password,sender]):
        raise HTTPException(503, "SMTP is not configured. Set BIZAGENT_SMTP_HOST, BIZAGENT_SMTP_USERNAME, BIZAGENT_SMTP_PASSWORD and BIZAGENT_SMTP_FROM.")
    msg=EmailMessage(); msg["From"]=sender; msg["To"]=payload["recipient"]; msg["Subject"]=payload["subject"]; msg.set_content(payload["body"])
    try:
        with smtplib.SMTP(host, int(os.getenv("BIZAGENT_SMTP_PORT", "587")), timeout=20) as server:
            server.starttls(); server.login(user,password); server.send_message(msg)
    except (OSError, smtplib.SMTPException) as exc:
        raise HTTPException(502, f"Email provider error: {type(exc).__name__}")
    with get_connection() as conn:
        conn.execute("UPDATE approvals SET status='Executed' WHERE id=?", (approval_id,)); conn.commit()
    log_activity("Email Integration", "Sent approved email", f"Approval #{approval_id}; recipient {payload['recipient']}")
    return {"message": "Approved email sent", "approval_id": approval_id}
