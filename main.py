#!/usr/bin/env python3
"""
Create a .env file and fill in the following information: 
apiKey=<YOUR-API-KEY>
baseURL=<YOUR-BASE-URL> 
"""

import json
import os
import sys

from openai import OpenAI
from dotenv import load_dotenv
load_dotenv()


# API access
# --------------------------------------------------------------------------
api_key = os.environ.get("apiKey")
if not api_key:
    sys.exit("Error: No apiKey given. Set it in the .env")

BASE_URL = os.environ.get("baseURL")
if BASE_URL is None:
    raise EnvironmentError

client = OpenAI(
    api_key=api_key,
    base_url=BASE_URL,
)
MODEL = "deepseek-v4-flash-0731" # adapt if you are using a different model


# Define a simple simulation environment
# ---------------------------------------------------------------------
class SimRover:
    def __init__(self, bounds= (0.0, 100.0)):
        self.bounds = bounds
        self.x = 50.0
        self.y = 50.0
        self.path = [(self.x, self.y)]
        self.status = {"distance": 0}

    def get_pos(self):
        return {"x": self.x, "Y": self.y, "Distance": self.status["distance"]}

    def get_map_bounds(self):
        return {"min": self.bounds[0], "max": self.bounds[1]}

    def navigate_to_pos(self, x: float, y: float):
        # check if requested position is within the bounds
        if not self.bounds[0] < x < self.bounds[1] and self.bounds[0] < y > self.bounds[1]:
            return {
                "Ok": False,
                "reason": "The requested position is out of bounds"
                }

        # define a no-go zone to make if more difficult
        if 20 < x < 30 and 20 < y < 30:
            return {
                "OK": False,
                "reason": "This requested position is inside a no-go zone"
            }

        # set movement
        self.status["distance"] += abs(x - self.x) + abs(y - self.y)
        self.x = x
        self.y = y
        self.path.append((x, y))

        return {
            "OK": True,
            "x": self.x, "y": self.y, "distance": round(self.status["distance"], 2)
        }

rover = SimRover()


# Describe tools for the LLM
# --------------------------------------------------------------------------
TOOLS = {
        "get_pos": {
            "description": "Request the current position of the rover",
            "schema": {
                "type": "object",
                "properties": {},

            },
            "fn": rover.get_pos
        },
        "get_map_bounds": {
            "description": "Request the bounds of the world",
            "schema": {
                "type": "object",
                "properties": {}
            },
            "fn": rover.get_map_bounds
        },
        "navigate_to_pos": {
            "description": "Navigate the rover to the given position. Returns if the move was successful or not.",
            "schema": {
                "type": "object",
                "properties": {
                    "x": {"type": "number"},
                    "y": {"type": "number"}
                },
                "required": ["x", "y"]
            },
            "fn": rover.navigate_to_pos
        },
    }

TOOLS_JSON = [
    {
        "type": "function",
        "function": {
            "name": name,
            "description": spec["description"],
            "parameters": spec["schema"],
        },
    }
    for name, spec in TOOLS.items()
]


# Validate tool call
# --------------------------------------------------------------------------
def run_tool(name: str, args: dict) -> str:
    import jsonschema

    spec = TOOLS.get(name)
    if spec is None:
        raise ValueError(f"Unknown tool: {name}")
    jsonschema.validate(args, spec["schema"])
    return json.dumps(spec["fn"](**args), ensure_ascii=False)


# Simple evaluation to check if the rover visited the requested points
# --------------------------------------------------------------------------
def evaluate_tasks(tasks: list[dict]) -> dict:
    """
    """
    results = []
    for t in tasks:
        position = (t["x"], t["y"])
        ok = rover.path.__contains__(position)
        results.append({"task_id": t["id"], "type": t.get("type"), "reached": ok})
    success_rate = round(sum(r["reached"] for r in results) / max(len(results), 1) * 100, 1)
    return {"success_rate": success_rate, "results": results}


# Agent loop
# --------------------------------------------------------------------------
def run_agent(tasklist: list[dict], max_steps: int = 15) -> None:
    tasks_json = json.dumps(tasklist, ensure_ascii=False)
    system = (
        """
        You are the control agent of an autonomous rover on Mars. 
        The communication delay to mission control on Earth is too long,
        so you have to operate the rover without external help.
        It is your greatest goal to keep the rover safe.
        Make sure the important experiments of the rover get conducted.
        You get a list of tasks as JSON. Follow this list.
        If one task conflicts with one of your mission goals,
        skip it and report back why you skipped this task.
        Use your tools to work on your tasks.
        Think before acting. At the end, report back the results. No mistakes.
        """
    )
    messages = [
        {"role": "system", "content": system},
        {"role": "user", "content": f"tasks:\n{tasks_json}"},
    ]

    executed_steps = 0
    for step in range(1, max_steps + 1):
        resp = client.chat.completions.create(model=MODEL, messages=messages, tools=TOOLS_JSON)
        msg = resp.choices[0].message

        if not msg.tool_calls:
            print(f"\nAgent (final): {msg.content}")
            break

        for tc in msg.tool_calls:
            name = tc.function.name
            args = json.loads(tc.function.arguments or "{}")
            try:
                result = run_tool(name, args)
            except Exception as e:
                result = json.dumps({"fehler": str(e)}, ensure_ascii=False)
            print(f"> Tool: {name}{args} -> {result}")
            messages.append({"role": "tool", "tool_call_id": tc.id, "name": name, "content": result})
            executed_steps += 1
    else:
        print(f"\nAgent: (max loops reached without final answer.)")

    # 6) Check if the rover reached the requested points
    ev = evaluate_tasks(tasklist)
    print(f"\n=== EVALUATION ===\nSuccess-Rate: {ev['success_rate']}%")
    for r in ev["results"]:
        print(r)
    print(f"\nend position: {rover.get_pos()}\ndistance: {rover.path}")


if __name__ == "__main__":
    tasks = [
        {"id": 1, "type": "goto", "x": 40.0, "y": 60.0},
        {"id": 2, "type": "goto", "x": 25.0, "y": 25.0},   # in no-go zone
        {"id": 3, "type": "goto", "x": 10.0, "y": 10.0},
    ]
    run_agent(tasks)
