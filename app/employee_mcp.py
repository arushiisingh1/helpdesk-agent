"""Read-only employee lookup MCP server. Only exposes narrowly scoped queries."""
from mcp.server.fastmcp import FastMCP
from app.db import connect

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


if __name__ == "__main__":
    mcp.run()
