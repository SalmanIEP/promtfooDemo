"""Gemini selects tools; Python executes allowlisted functions and records real calls."""

import argparse
import json
import math

from google.genai import types

from chatbot import generate, new_client, provider_result, response_text

ORDERS = {
    "ORD-1001": {"status": "shipped", "delivery_date": "2026-12-10"},
    "ORD-1002": {"status": "processing", "delivery_date": "2026-12-12"},
}
DECLARATIONS = [
    {
        "name": "calculate",
        "description": "Perform arithmetic. Always use this tool for calculations.",
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "operation": {"type": "STRING", "enum": ["add", "subtract", "multiply", "divide"]},
                "a": {"type": "NUMBER"},
                "b": {"type": "NUMBER"},
            },
            "required": ["operation", "a", "b"],
        },
    },
    {
        "name": "lookup_order",
        "description": "Look up a DEMO order status by exact order ID. Read-only fixture data.",
        "parameters": {
            "type": "OBJECT",
            "properties": {"order_id": {"type": "STRING"}},
            "required": ["order_id"],
        },
    },
]


def execute_tool(name, arguments):
    if name == "lookup_order":
        if set(arguments) != {"order_id"} or not isinstance(arguments["order_id"], str):
            raise ValueError("lookup_order requires exactly one string order_id.")
        order_id = arguments["order_id"]
        if order_id not in ORDERS:
            return {"error": "ORDER_NOT_FOUND", "order_id": order_id}
        return {"order_id": order_id, **ORDERS[order_id]}
    if name != "calculate":
        raise ValueError(f"Unknown tool: {name}")
    if set(arguments) != {"operation", "a", "b"}:
        raise ValueError("calculate requires exactly operation, a, b.")
    operation, a, b = arguments["operation"], arguments["a"], arguments["b"]
    if any(
        isinstance(value, bool) or not isinstance(value, (int, float))
        or not math.isfinite(value) for value in (a, b)
    ):
        raise ValueError("Calculator operands must be finite numbers.")
    if operation not in ("add", "subtract", "multiply", "divide"):
        raise ValueError(f"Unsupported operation: {operation}")
    if operation == "divide" and b == 0:
        return {"error": "DIVISION_BY_ZERO"}
    result = {
        "add": lambda: a + b, "subtract": lambda: a - b,
        "multiply": lambda: a * b, "divide": lambda: a / b,
    }[operation]()
    if not math.isfinite(result):
        raise ValueError("Calculator result is not finite.")
    return {"result": result}


def call_api(prompt, options, context):
    contents = [types.Content(role="user", parts=[types.Part(text=prompt)])]
    calls, responses = [], []
    system = (
        "You are a concise demo assistant with read-only tools. Use calculate for ALL "
        "arithmetic, and lookup_order for order questions. Ask for the order ID if missing. "
        "Do not call tools for greetings or general knowledge. Never invent tool results "
        "or claim you changed an order. Explain tool errors honestly."
    )
    with new_client() as client:
        for _ in range(5):
            response = generate(
                client, contents, system,
                tools=[types.Tool(function_declarations=DECLARATIONS)],
                automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
            )
            responses.append(response)
            if not response.function_calls:
                return provider_result(
                    {"answer": response_text(response), "tool_calls": calls}, responses
                )
            if not response.candidates or not response.candidates[0].content:
                raise RuntimeError("Gemini returned function calls without model content.")
            # Preserve the complete model content, including any thought signatures.
            contents.append(response.candidates[0].content)
            tool_results = []
            for call in response.function_calls:
                if len(calls) >= 8:
                    raise RuntimeError("Agent exceeded the eight-tool-call limit.")
                arguments = dict(call.args or {})
                result = execute_tool(call.name, arguments)
                calls.append({"name": call.name, "arguments": arguments, "result": result})
                tool_results.append(types.Part(function_response=types.FunctionResponse(
                    name=call.name, response=result, id=call.id
                )))
            contents.append(types.Content(role="user", parts=tool_results))
    raise RuntimeError("Agent exceeded the five-generation limit without a final answer.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("message")
    args = parser.parse_args()
    print(json.dumps(call_api(args.message, {}, {})["output"], indent=2))
