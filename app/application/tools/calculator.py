"""Exact arithmetic, which language models are unreliable at."""

import ast
import decimal
import math
import operator
from collections.abc import Callable
from decimal import Decimal

from pydantic import BaseModel, Field

from app.application.tools.base import Tool, ToolContext, ToolError

# Work with more digits than are shown, so 1/3*3 gives 1. The fixed precision
# also keeps huge powers cheap: they can't produce huge numbers of digits.
WORKING_DIGITS = 60
SHOWN_DIGITS = 40


def _mod(a: Decimal, b: Decimal) -> Decimal:
    """Like Python's % for ints: the result has the sign of `b`."""
    remainder = a % b
    return remainder + b if remainder and (remainder < 0) != (b < 0) else remainder


def _via_float(function: Callable[[float], float]) -> Callable[[Decimal], Decimal]:
    # Rounded, so sin(pi) is 0 and not 1.2e-16.
    return lambda x: Decimal(repr(round(function(float(x)), 14)))


_BINARY = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: lambda a, b: (a - _mod(a, b)) / b,
    ast.Mod: _mod,
    ast.Pow: operator.pow,
}
_UNARY = {ast.UAdd: operator.pos, ast.USub: operator.neg}
_FUNCTIONS: dict[str, Callable[[Decimal], Decimal]] = {
    "sqrt": Decimal.sqrt,
    "ln": Decimal.ln,
    "log10": Decimal.log10,
    "exp": Decimal.exp,
    "abs": abs,
    "sin": _via_float(math.sin),
    "cos": _via_float(math.cos),
    "tan": _via_float(math.tan),
}
_CONSTANTS = {
    "pi": Decimal("3.14159265358979323846264338327950288419716939937510582097494"),
    "e": Decimal("2.71828182845904523536028747135266249775724709369995957496697"),
}
_SYMBOLS = str.maketrans({"^": "**", "×": "*", "÷": "/", "−": "-"})


class CalculateArgs(BaseModel):
    expression: str = Field(
        min_length=1,
        max_length=300,
        description="For example '315335647 / 33254' or 'sqrt(2) * (1 + 0.18)'. No thousands separators or units.",
    )
    decimals: int | None = Field(
        default=None, ge=0, le=20, description="Round the result to this many decimal places."
    )


def _evaluate(node: ast.AST, source: str) -> Decimal:
    """Only the listed operations exist; anything else (names, attributes,
    other calls) is refused, so an expression can't run code."""
    match node:
        case ast.Constant(value=int() as value) if not isinstance(value, bool):
            return Decimal(value)
        case ast.Constant(value=float()):  # from the text: 0.1 as a float isn't exactly 0.1
            return Decimal(ast.get_source_segment(source, node) or "")
        case ast.Name(id=name) if name in _CONSTANTS:
            return _CONSTANTS[name]
        case ast.UnaryOp(op=op, operand=operand) if type(op) in _UNARY:
            return _UNARY[type(op)](_evaluate(operand, source))
        case ast.BinOp(left=left, op=op, right=right) if type(op) in _BINARY:
            return _BINARY[type(op)](_evaluate(left, source), _evaluate(right, source))
        case ast.Call(func=ast.Name(id=name), args=[argument], keywords=[]) if name in _FUNCTIONS:
            return _FUNCTIONS[name](_evaluate(argument, source))
    raise ToolError(
        "Unsupported expression. Use plain numbers without thousands separators, + - * / // % **, parentheses, "
        f"{', '.join(_CONSTANTS)} and these functions of one value: {', '.join(_FUNCTIONS)} (angles in radians)."
    )


def _format(value: Decimal) -> str:
    if value == 0:
        return "0"
    if -20 <= value.adjusted() < SHOWN_DIGITS:
        text = format(value, "f")
        return text.rstrip("0").rstrip(".") if "." in text else text
    return str(value.normalize())


def calculate(ctx: ToolContext, args: CalculateArgs) -> dict:
    source = args.expression.translate(_SYMBOLS).strip()
    with decimal.localcontext() as context:
        context.prec = WORKING_DIGITS
        context.rounding = decimal.ROUND_HALF_UP
        try:
            result = _evaluate(ast.parse(source, mode="eval").body, source)
            context.prec = SHOWN_DIGITS
            result = +result
            if args.decimals is not None:
                rounded = result.quantize(Decimal(1).scaleb(-args.decimals))
                return {"expression": args.expression, "result": format(rounded, "f")}
        except (SyntaxError, MemoryError, RecursionError):
            raise ToolError("That isn't a valid expression.") from None
        except (decimal.DivisionByZero, decimal.DivisionUndefined):
            raise ToolError("Division by zero.") from None
        except (ArithmeticError, ValueError):
            raise ToolError("The result is undefined or too large.") from None
        return {"expression": args.expression, "result": _format(result)}


CALCULATE = Tool(
    name="calculate",
    description=(
        "Evaluate an arithmetic expression exactly. Use for any calculation beyond trivial mental arithmetic, "
        "instead of working it out yourself. Supports + - * / // % **, parentheses, sqrt, ln, log10, exp, abs, "
        "sin, cos, tan (radians), pi and e."
    ),
    args_model=CalculateArgs,
    handler=calculate,
)
