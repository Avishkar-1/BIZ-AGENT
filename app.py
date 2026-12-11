import os
import requests
import streamlit as st
from datetime import date

API = os.getenv("BIZAGENT_API", "http://127.0.0.1:8000")

st.set_page_config(page_title="BizAgent | Business Operator", page_icon="🤖", layout="wide")

def api(method, path, **kwargs):
    try:
        response = requests.request(method, f"{API}{path}", timeout=8, **kwargs)
        response.raise_for_status()
        return response.json()
    except requests.RequestException as exc:
        st.error(f"Backend connection error: {exc}. Start the FastAPI server first.")
        st.stop()

def money(value):
    return f"₹{float(value):,.2f}"

st.sidebar.title("🤖 BizAgent")
st.sidebar.caption("Autonomous Business Operator")
page = st.sidebar.radio("Navigation", [
    "Dashboard", "Invoices", "Payments", "Customers", "Suppliers",
    "Tasks", "AI Agents", "AI Orchestrator", "Document Intelligence", "Business Memory",
    "Automation Center", "Approvals", "Activity Log"
])
st.sidebar.markdown("---")
st.sidebar.caption("Local demo • Human approval required for external actions")

if page == "Dashboard":
    st.title("Business Command Center")
    st.write("A single workspace to monitor invoices, payments, customers, suppliers and daily operations.")
    d = api("GET", "/dashboard")
    cols = st.columns(3)
    cols[0].metric("Invoices", d["invoice_count"])
    cols[1].metric("Invoice value", money(d["invoice_total"]))
    cols[2].metric("Unpaid amount", money(d["unpaid_total"]))
    cols = st.columns(3)
    cols[0].metric("Payments received", money(d["received_payments"]))
    cols[1].metric("Open tasks", d["open_tasks"])
    cols[2].metric("Open customer requests", d["open_customer_requests"])
    st.subheader("Quick actions")
    a, b, c = st.columns(3)
    if a.button("➕ Create invoice", use_container_width=True):
        st.session_state["page"] = "Invoices"
        st.info("Choose Invoices from the sidebar to create one.")
    if b.button("➕ Add task", use_container_width=True):
        st.info("Choose Tasks from the sidebar to add a task.")
    if c.button("🤖 Open AI agents", use_container_width=True):
        st.info("Choose AI Agents from the sidebar.")
    st.subheader("Recent activity")
    logs = api("GET", "/activity")
    st.dataframe(logs[:8], use_container_width=True, hide_index=True)

elif page == "Invoices":
    st.title("Invoice Management")
    with st.expander("Create new invoice", expanded=True):
        with st.form("invoice_form"):
            customer = st.text_input("Customer name")
            description = st.text_input("Description")
            amount = st.number_input("Amount (₹)", min_value=1.0, step=500.0)
            due = st.date_input("Due date", value=date.today())
            submitted = st.form_submit_button("Create invoice")
        if submitted:
            if not customer.strip() or not description.strip():
                st.warning("Enter customer and description.")
            else:
                st.success(api("POST", "/invoices", json={"customer": customer, "description": description,
                    "amount": amount, "due_date": due.isoformat()})["message"])
    data = api("GET", "/invoices")
    st.dataframe(data, use_container_width=True, hide_index=True)
    unpaid = [x for x in data if x["status"] != "Paid"]
    if unpaid:
        selected = st.selectbox("Mark invoice as paid", unpaid, format_func=lambda x: f'#{x["id"]} · {x["customer"]} · {money(x["amount"])}')
        if st.button("Mark as paid"):
            st.success(api("PATCH", f'/invoices/{selected["id"]}/paid')["message"])
            st.rerun()

elif page == "Payments":
    st.title("Payment Tracking")
    with st.expander("Record a payment"):
        invoices = api("GET", "/invoices")
        with st.form("payment_form"):
            payer = st.text_input("Payer")
            amount = st.number_input("Amount (₹)", min_value=1.0, step=100.0)
            method = st.selectbox("Method", ["Bank transfer", "UPI", "Cash", "Card", "Other"])
            invoice_options = [None] + invoices
            inv = st.selectbox("Related invoice (optional)", invoice_options,
                format_func=lambda x: "No linked invoice" if x is None else f'#{x["id"]} - {x["customer"]}')
            submit = st.form_submit_button("Record as pending")
        if submit:
            if not payer.strip():
                st.warning("Enter payer name.")
            else:
                payload = {"payer": payer, "amount": amount, "method": method,
                           "invoice_id": inv["id"] if inv else None}
                st.success(api("POST", "/payments", json=payload)["message"])
    st.dataframe(api("GET", "/payments"), use_container_width=True, hide_index=True)
    st.info("This demo records payments only. It does not connect to a bank or move money.")

elif page == "Customers":
    st.title("Customer Requests")
    with st.expander("Add customer request"):
        with st.form("customer_form"):
            name = st.text_input("Customer name")
            email = st.text_input("Email")
            request = st.text_area("Request")
            submit = st.form_submit_button("Add request")
        if submit:
            if not name.strip() or not request.strip():
                st.warning("Name and request are required.")
            else:
                st.success(api("POST", "/customers", json={"name": name, "email": email, "request": request})["message"])
    customers = api("GET", "/customers")
    st.dataframe(customers, use_container_width=True, hide_index=True)
    open_items = [x for x in customers if x["status"] == "Open"]
    if open_items:
        selected = st.selectbox("Resolve request", open_items, format_func=lambda x: f'#{x["id"]} · {x["name"]}')
        c1, c2 = st.columns(2)
        if c1.button("Mark resolved"):
            st.success(api("PATCH", f'/customers/{selected["id"]}/resolved')["message"])
            st.rerun()
        if c2.button("Generate reply draft"):
            result = api("POST", "/agent/customer-draft", json={"name": selected["name"], "request": selected["request"]})
            st.text_area("Review and copy this draft", result["draft"], height=180)

elif page == "Suppliers":
    st.title("Supplier Management")
    with st.expander("Add supplier"):
        with st.form("supplier_form"):
            name = st.text_input("Supplier name")
            email = st.text_input("Supplier email")
            product = st.text_input("Product / service")
            notes = st.text_area("Notes")
            submit = st.form_submit_button("Add supplier")
        if submit:
            if not name.strip() or not product.strip():
                st.warning("Supplier name and product are required.")
            else:
                st.success(api("POST", "/suppliers", json={"name": name, "email": email, "product": product, "notes": notes})["message"])
    suppliers = api("GET", "/suppliers")
    st.dataframe(suppliers, use_container_width=True, hide_index=True)
    if suppliers:
        selected = st.selectbox("Prepare supplier follow-up", suppliers, format_func=lambda x: x["name"])
        if st.button("Generate follow-up draft"):
            result = api("POST", "/agent/supplier-draft", json={"name": selected["name"], "product": selected["product"]})
            st.text_area("Review and copy this draft", result["draft"], height=180)

elif page == "Tasks":
    st.title("Task & Deadline Manager")
    with st.expander("Create task", expanded=True):
        with st.form("task_form"):
            title = st.text_input("Task title")
            description = st.text_area("Description")
            due = st.date_input("Due date", value=date.today())
            priority = st.selectbox("Priority", ["Low", "Medium", "High"])
            submit = st.form_submit_button("Create task")
        if submit:
            if not title.strip():
                st.warning("Task title is required.")
            else:
                st.success(api("POST", "/tasks", json={"title": title, "description": description,
                    "due_date": due.isoformat(), "priority": priority})["message"])
    tasks = api("GET", "/tasks")
    st.dataframe(tasks, use_container_width=True, hide_index=True)
    pending = [x for x in tasks if x["status"] != "Completed"]
    if pending:
        selected = st.selectbox("Complete task", pending, format_func=lambda x: f'#{x["id"]} · [{x["priority"]}] {x["title"]}')
        if st.button("Mark completed"):
            st.success(api("PATCH", f'/tasks/{selected["id"]}/complete')["message"])
            st.rerun()

elif page == "AI Agents":
    st.title("AI Agent Control Room")
    st.write("Choose an agent and describe the business task. The local agent router returns a suggested workflow.")
    agent = st.selectbox("Select agent", ["Business Coordinator", "Invoice Agent", "Payment Agent",
        "Customer Agent", "Supplier Agent", "Task Agent"])
    instruction = st.text_area("What should the agent handle?", placeholder="Example: Review unpaid invoices and suggest follow-up actions.")
    if st.button("Run agent", type="primary"):
        if not instruction.strip():
            st.warning("Enter an instruction first.")
        else:
            result = api("POST", "/agent/run", json={"agent": agent, "instruction": instruction})
            st.success(f'{result["agent"]} completed its review')
            st.write(result["response"])
    st.caption("The included agent engine is deterministic demo automation, not a connected autonomous LLM. Connect an approved model provider to add natural-language reasoning.")

elif page == "AI Orchestrator":
    st.title("Multi-Agent Business Orchestrator")
    st.write("Delegate one business objective to relevant specialist agents. Add an LLM key in your environment to enable model-assisted planning.")
    instruction = st.text_area("Business objective", placeholder="Review overdue invoices, prepare customer follow-ups and prioritize the team's next actions.", height=130)
    if st.button("Coordinate agents", type="primary"):
        if not instruction.strip():
            st.warning("Enter a business objective.")
        else:
            result = api("POST", "/agent/orchestrate", json={"instruction": instruction})
            st.success("Agents selected: " + ", ".join(result.get("agents", [])))
            st.info("LLM reasoning used" if result.get("llm_used") else "Local Python workflow mode")
            st.markdown(result["response"])
            with st.expander("Specialist agent outputs"):
                st.json(result.get("subresults", []))

elif page == "Document Intelligence":
    st.title("Document Intelligence")
    st.write("Upload a PDF, TXT or CSV document. BizAgent extracts possible invoice fields for review; it never creates an invoice automatically from an extraction.")
    uploaded = st.file_uploader("Choose a document", type=["pdf", "txt", "csv"])
    if uploaded is not None:
        try:
            raw = uploaded.getvalue()
            if uploaded.name.lower().endswith(".pdf"):
                from pypdf import PdfReader
                import io
                reader = PdfReader(io.BytesIO(raw))
                document_text = "\n".join(page.extract_text() or "" for page in reader.pages)
            else:
                document_text = raw.decode("utf-8", errors="replace")
            st.text_area("Extracted text preview", document_text[:12000], height=180)
            if st.button("Analyze document"):
                result = api("POST", "/documents/analyze", json={"document_name": uploaded.name, "text": document_text[:20000]})
                st.json(result)
                st.warning("Check every field against the original document before using it. Extraction may be incomplete or incorrect.")
        except Exception as exc:
            st.error(f"Could not read this file: {exc}")

elif page == "Business Memory":
    st.title("Persistent Business Memory")
    st.caption("Store non-sensitive business preferences and operating notes that the orchestrator can use as context.")
    with st.form("memory_form"):
        key = st.text_input("Memory key", placeholder="preferred_currency")
        value = st.text_area("Memory value", placeholder="Use INR for internal invoice examples")
        save = st.form_submit_button("Save business note")
    if save:
        if key.strip() and value.strip():
            st.success(api("POST", "/memory", json={"key": key, "value": value})["message"])
        else:
            st.warning("Enter both a key and a value.")
    memories = api("GET", "/memory")
    st.dataframe(memories, use_container_width=True, hide_index=True)
    if memories:
        chosen = st.selectbox("Delete a note", memories, format_func=lambda x: x["memory_key"])
        if st.button("Delete selected note"):
            api("DELETE", f'/memory/{chosen["memory_key"]}')
            st.rerun()

elif page == "Automation Center":
    st.title("Automation & Follow-up Center")
    st.write("Run a daily scan to create internal reminders for overdue invoices and tasks. This scan does not send notifications or contact anyone.")
    if st.button("Run daily business check", type="primary"):
        result = api("POST", "/automation/run-daily-check")
        st.success(f"Created {result['created_count']} new reminders.")
    reminders = api("GET", "/automation/reminders")
    st.dataframe(reminders, use_container_width=True, hide_index=True)
    st.caption("The scan is safe to repeat: duplicate reminders are prevented. A scheduled background runner can be enabled in a deployment after configuration.")

elif page == "Approvals":
    st.title("Human Approval Queue")
    st.warning("External actions are never executed automatically. Approval here records authorization for manual execution; it does not send messages, place orders or transfer money.")
    with st.expander("Prepare an email for approval"):
        with st.form("email_approval_form"):
            recipient = st.text_input("Recipient email")
            subject = st.text_input("Subject")
            body = st.text_area("Email body")
            prepare = st.form_submit_button("Queue email for approval")
        if prepare:
            result = api("POST", "/integrations/email/prepare", json={"recipient": recipient, "subject": subject, "body": body})
            st.success(f"Email draft queued as approval #{result['approval_id']}. It has not been sent.")
    items = api("GET", "/approvals")
    st.dataframe(items, use_container_width=True, hide_index=True)
    waiting = [x for x in items if x["status"] == "Awaiting approval"]
    if waiting:
        selected = st.selectbox("Review request", waiting, format_func=lambda x: f'#{x["id"]} · {x["action_type"]}')
        st.write(selected["description"])
        if st.button("Approve for manual execution"):
            st.success(api("PATCH", f'/approvals/{selected["id"]}/approve')["message"])
            st.rerun()
    approved_emails = [x for x in items if x["action_type"] == "email" and x["status"] == "Approved for manual execution"]
    if approved_emails:
        email_item = st.selectbox("Send an approved email (requires SMTP setup)", approved_emails, format_func=lambda x: f'#{x["id"]} · {x["description"]}')
        st.warning("This action sends a real email. Confirm the recipient and content before proceeding.")
        confirm = st.checkbox("I reviewed and authorize sending this email")
        if st.button("Send approved email", disabled=not confirm):
            result = api("POST", f'/integrations/email/send-approved/{email_item["id"]}')
            st.success(result["message"])
            st.rerun()

elif page == "Activity Log":
    st.title("Agent Activity Log")
    st.dataframe(api("GET", "/activity"), use_container_width=True, hide_index=True)
