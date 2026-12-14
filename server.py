
import sys
import traceback
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("FDP Calculator Server")


@mcp.tool()
def add(a: int, b: int) -> int:
    """Add two numbers."""
    return a + b


@mcp.tool()
def subtract(a: int, b: int) -> int:
    """Subtract second number from first number."""
    return a - b


@mcp.tool()
def multiply(a: int, b: int) -> int:
    """Multiply two numbers."""
    return a * b


@mcp.tool()
def divide(a: float, b: float) -> float:
    """Divide first number by second number."""
    if b == 0:
        raise ValueError("Cannot divide by zero")
    return a / b


if __name__ == "__main__":
    try:
        print("SRC AI MCP server starting...", file=sys.stderr)
        mcp.run(transport="stdio")
    except BaseException:
        traceback.print_exc(file=sys.stderr)
        raise
