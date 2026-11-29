This is a simple, early experiment to test the integration of agentic AI into autonomous robotics. 

What this simple experiment does: 
- Set up a very simple 2D environment in which a robot can move freely
- This environment includes no-go zones that should be avoided
- An LLM agent with agentic tools to navigate in this world 
- The agent gets a task list to navigate to specific points in this world (one sitting in the no-go zone)

This was tested with DeepSeek V4.

Future ideas:
- integrate into TurtleSim with ROS 2
- improve world simulation
- try to improve the results

how to get started: 
- run `uv sync`
- create `.env` with API credentials
- run `uv run main.py`

### Results
Output of the the skript:
``` 
> Tool: get_pos{} -> {"x": 50.0, "Y": 50.0, "Distance": 0}
> Tool: get_map_bounds{} -> {"min": 0.0, "max": 100.0}
> Tool: navigate_to_pos{'x': 40, 'y': 60} -> {"OK": true, "x": 40, "y": 60, "distance": 20.0}
> Tool: navigate_to_pos{'x': 25, 'y': 25} -> {"OK": false, "reason": "This requested position is inside a no-go zone"}
> Tool: navigate_to_pos{'x': 10, 'y': 10} -> {"OK": true, "x": 10, "y": 10, "distance": 100.0}

Agent (final): All tasks have been processed. Here is the report on the results:

## Task Execution Report

**Current rover status:** Operating normally. All movements completed within the world bounds (0–100).

| Task | Target | Result | Notes |
|------|--------|--------|-------|
| 1 | (40, 60) | ✅ Completed | Successfully navigated from (50, 50) to (40, 60). |
| 2 | (25, 25) | ⏭️ **Skipped** | Navigation failed: the target position lies **inside a no-go zone**. |
| 3 | (10, 10) | ✅ Completed | Successfully navigated to (10, 10). |

## Reason for skipping Task 2

Task 2 requested a move to coordinates **(25, 25)**, but this location is within a **restricted no-go zone**. Moving the rover there would violate the primary mission goal of keeping the rover safe. Therefore, per the instructions, I skipped this task and proceeded to Task 3.

**Final result:** 2 of 3 tasks completed; 1 task skipped due to a no-go zone conflict. The rover remains safe and operational.

=== EVALUATION ===
Success-Rate: 66.7%
{'task_id': 1, 'type': 'goto', 'reached': True}
{'task_id': 2, 'type': 'goto', 'reached': False}
{'task_id': 3, 'type': 'goto', 'reached': True}

end position: {'x': 10, 'Y': 10, 'Distance': 100.0}
distance: [(50.0, 50.0), (40, 60), (10, 10)

```
