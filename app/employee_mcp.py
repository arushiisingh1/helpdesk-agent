"""Read-only employee lookup MCP server. Only exposes narrowly scoped queries."""
from mcp.server.fastmcp import FastMCP
from app.db import connect
from app.guardrails import redact_pii

mcp = FastMCP("employee-directory")


@mcp.tool()
def get_leave_balance(employee_id: str) -> dict:
    """Get remaining annual leave days for an employee ID such as E102."""
    if len(employee_id) > 12 or not employee_id.replace("-", "").isalnum():
        return {"error": "Invalid employee ID format."}
    with connect() as conn:
        row = conn.execute("SELECT employee_id, leave_days FROM employees WHERE employee_id = %s", (employee_id.upper(),)).fetchone()
    if not row:
        return {"error": "No employee record found for that ID."}
    return {"employee_id": row[0], "leave_days_remaining": float(row[1])}


@mcp.tool()
def get_manager(employee_id: str) -> dict:
    """Get the manager name for an employee ID such as E102."""
    if len(employee_id) > 12 or not employee_id.replace("-", "").isalnum():
        return {"error": "Invalid employee ID format."}
    with connect() as conn:
        row = conn.execute("SELECT employee_id, manager FROM employees WHERE employee_id = %s", (employee_id.upper(),)).fetchone()
    if not row:
        return {"error": "No employee record found for that ID."}
    return {"employee_id": row[0], "manager": row[1]}


@mcp.tool()
def create_ticket(category: str, summary: str, employee_id: str = "") -> dict:
    """Create a mock HR or IT helpdesk ticket when a user explicitly asks to open one."""
    category = category.strip().upper()
    summary = redact_pii(summary.strip())[:500]
    employee_id = employee_id.strip().upper()
    if category not in {"HR", "IT"}:
        return {"error": "Ticket category must be HR or IT."}
    if not summary:
        return {"error": "A short issue summary is required."}
    if employee_id and (len(employee_id) > 12 or not employee_id.replace("-", "").isalnum()):
        return {"error": "Invalid employee ID format."}
    with connect() as conn:
        row = conn.execute(
            "INSERT INTO tickets(category, summary, employee_id) VALUES (%s, %s, %s) RETURNING ticket_id, created_at",
            (category, summary, employee_id or None),
        ).fetchone()
    return {"ticket_id": f"HD-{row[0]:05d}", "category": category, "summary": summary, "created_at": row[1].isoformat(), "status": "open"}


if __name__ == "__main__":
    mcp.run()
