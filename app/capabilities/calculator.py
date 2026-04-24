from __future__ import annotations

import ast
import operator
import re
from typing import Any

from .base import Capability, CapabilityMeta

_SAFE_OPS: dict[type, Any] = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
    ast.USub: operator.neg,
    ast.Mod: operator.mod,
}


def _eval_node(node: ast.AST) -> float:
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return float(node.value)
    if isinstance(node, ast.BinOp) and type(node.op) in _SAFE_OPS:
        return _SAFE_OPS[type(node.op)](_eval_node(node.left), _eval_node(node.right))
    if isinstance(node, ast.UnaryOp) and type(node.op) in _SAFE_OPS:
        return _SAFE_OPS[type(node.op)](_eval_node(node.operand))
    raise ValueError(f"Unsupported operation: {ast.dump(node)}")


def _safe_eval(expr: str) -> float:
    try:
        tree = ast.parse(expr, mode="eval")
        return _eval_node(tree.body)
    except Exception as exc:
        raise ValueError(f"Cannot evaluate expression: {expr!r}") from exc


def _extract_expression(query: str) -> str:
    match = re.search(r"(?:calculate|compute|what\s+is|eval(?:uate)?|solve)?\s*([\d\s\.\+\-\*\/\^\(\)%]+)", query, re.I)
    if match:
        expr = match.group(1).strip().replace("^", "**")
        if expr:
            return expr
    raise ValueError("No numeric expression found in the query.")


class CalculatorCapability(Capability):
    meta = CapabilityMeta(
        name="calculator",
        description="Evaluate mathematical expressions and arithmetic calculations.",
        actions=("calculate",),
    )

    def execute(self, query: str) -> dict[str, Any]:
        expression = _extract_expression(query)
        result = _safe_eval(expression)
        return {
            "expression": expression,
            "result": round(result, 10),
        }
