
from mcp.server import MCPServer

# Create MCP server
mcp = MCPServer("FDP Calculator Server")


# Tool 1: Addition
@mcp.tool()
def add(a: int, b: int) -> int:
    """Add two numbers."""
    return a + b


# Tool 2: Subtraction
@mcp.tool()
def subtract(a: int, b: int) -> int:
    """Subtract second number from first number."""
    return a - b


# Tool 3: Multiplication
@mcp.tool()
def multiply(a: int, b: int) -> int:
    """Multiply two numbers."""
    return a * b


# Tool 4: Division
@mcp.tool()
def divide(a: float, b: float) -> float:
    """Divide first number by second number."""
    if b == 0:
        raise ValueError("Cannot divide by zero")
    return a / b
