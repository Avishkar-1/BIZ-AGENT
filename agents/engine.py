from datetime import date
from backend.database import get_connection, log_activity

def business_summary():
    with get_connection() as conn:
        invoices = conn.execute("SELECT COUNT(*) n, COALESCE(SUM(amount),0) total FROM invoices").fetchone()
        unpaid = conn.execute("SELECT COALESCE(SUM(amount),0) total FROM invoices WHERE status != 'Paid'").fetchone()
        tasks = conn.execute("SELECT COUNT(*) n FROM tasks WHERE status != 'Completed'").fetchone()
        customers = conn.execute("SELECT COUNT(*) n FROM customers WHERE status = 'Open'").fetchone()
        payments = conn.execute("SELECT COALESCE(SUM(amount),0) total FROM payments WHERE status = 'Completed'").fetchone()
    return {
        "invoice_count": invoices["n"], "invoice_total": invoices["total"],
        "unpaid_total": unpaid["total"], "open_tasks": tasks["n"],
        "open_customer_requests": customers["n"], "received_payments": payments["total"]
    }

def run_agent(agent_name: str, instruction: str):
    """Safe, local agent router. It suggests/records work; it never sends money or messages."""
    text = (instruction or "").strip()
    if not text:
        return {"agent": agent_name, "response": "Please enter a task for the agent."}
    lower = text.lower()
    if agent_name == "Invoice Agent":
        response = "I can organize invoice details and identify unpaid invoices. Create or update invoices from the Invoices page."
    elif agent_name == "Payment Agent":
        response = "I checked the payment workflow. I can track payment status, but I will not initiate or transfer funds."
    elif agent_name == "Customer Agent":
        response = "I can classify customer requests and prepare a response draft. A team member should review it before sending."
    elif agent_name == "Supplier Agent":
        response = "I can prepare supplier follow-ups and track supplier information. External messages require human approval."
    elif agent_name == "Task Agent":
        response = "I can help prioritize work. High-priority and overdue tasks should be reviewed first."
    else:
        response = "I reviewed your instruction and prepared a safe next step. Please review before taking external action."

    if any(word in lower for word in ("send email", "send message", "pay ", "transfer", "place order")):
        with get_connection() as conn:
            conn.execute("INSERT INTO approvals(action_type,description,payload) VALUES (?,?,?)",
                         ("External action", text, "Requires human review; no action has been executed."))
            conn.commit()
        response += " I created an approval request because this involves an external action. Nothing was sent or paid."
    log_activity(agent_name, "Processed instruction", text)
    return {"agent": agent_name, "response": response}

def draft_customer_reply(customer_name: str, request: str):
    draft = (f"Hello {customer_name},\n\nThank you for contacting us. We have received your request: "
             f"'{request}'. Our team is reviewing it and will get back to you with an update shortly.\n\n"
             "Regards,\nBusiness Support Team")
    log_activity("Customer Agent", "Generated reply draft", f"Draft prepared for {customer_name}")
    return draft

def draft_supplier_followup(supplier_name: str, product: str):
    draft = (f"Subject: Update on {product}\n\nHello {supplier_name},\n\n"
             f"Could you please share the latest availability and expected delivery timeline for {product}?\n\n"
             "Thank you,\nProcurement Team")
    log_activity("Supplier Agent", "Generated supplier draft", f"Draft prepared for {supplier_name}")
    return draft
