"""
Autonomous agents for the boutique-demo project.

Two agents available:
  python agents/agent.py review   — finds a bug or missing test and opens a PR
  python agents/agent.py feature  — implements a new feature and opens a PR

Each agent uses Claude claude-opus-4-8 with tool use to autonomously:
  1. Read and understand the codebase
  2. Decide what to do
  3. Implement the change
  4. Run the tests
  5. Push the branch and open a GitHub PR
"""

import json
import subprocess
import sys
from pathlib import Path

import anthropic

# ---------------------------------------------------------------------------
# Tools available to the agent
# ---------------------------------------------------------------------------

TOOLS = [
    {
        "name": "read_file",
        "description": (
            "Read the full contents of a file. "
            "Call this to understand the current code before making changes."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "Relative path to the file"}
            },
            "required": ["path"],
        },
    },
    {
        "name": "write_file",
        "description": (
            "Write content to a file (creates parent directories automatically). "
            "Use this to create or fully replace a file."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "Relative path to write"},
                "content": {"type": "string", "description": "Full file content"},
            },
            "required": ["path", "content"],
        },
    },
    {
        "name": "run_command",
        "description": (
            "Run a shell command and return its output. "
            "Use for git, gh, pytest, and any other CLI tool."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "command": {"type": "string", "description": "The shell command to run"}
            },
            "required": ["command"],
        },
    },
    {
        "name": "list_directory",
        "description": "List files and folders in a directory.",
        "input_schema": {
            "type": "object",
            "properties": {
                "path": {
                    "type": "string",
                    "description": "Directory path (default: current directory)",
                }
            },
            "required": [],
        },
    },
]


def _read_file(path: str) -> str:
    try:
        return Path(path).read_text(encoding="utf-8")
    except Exception as exc:
        return f"ERROR: {exc}"


def _write_file(path: str, content: str) -> str:
    try:
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
        return f"OK — wrote {len(content)} characters to {path}"
    except Exception as exc:
        return f"ERROR: {exc}"


def _run_command(command: str) -> str:
    try:
        result = subprocess.run(
            command,
            shell=True,
            capture_output=True,
            text=True,
            timeout=120,
        )
        out = result.stdout.strip()
        err = result.stderr.strip()
        combined = out
        if err:
            combined += f"\n--- stderr ---\n{err}"
        if result.returncode != 0:
            combined += f"\n--- exit code: {result.returncode} ---"
        return combined or "(no output)"
    except subprocess.TimeoutExpired:
        return "ERROR: command timed out after 120s"
    except Exception as exc:
        return f"ERROR: {exc}"


def _list_directory(path: str = ".") -> str:
    try:
        items = sorted(Path(path).iterdir(), key=lambda p: (p.is_file(), p.name))
        lines = []
        for item in items:
            if item.name.startswith("."):
                continue
            prefix = "DIR  " if item.is_dir() else "FILE "
            lines.append(f"{prefix} {item.name}")
        return "\n".join(lines) if lines else "(empty)"
    except Exception as exc:
        return f"ERROR: {exc}"


def _execute_tool(name: str, inputs: dict) -> str:
    dispatch = {
        "read_file": lambda: _read_file(inputs["path"]),
        "write_file": lambda: _write_file(inputs["path"], inputs["content"]),
        "run_command": lambda: _run_command(inputs["command"]),
        "list_directory": lambda: _list_directory(inputs.get("path", ".")),
    }
    fn = dispatch.get(name)
    if fn is None:
        return f"ERROR: unknown tool '{name}'"
    return fn()


# ---------------------------------------------------------------------------
# Agent runner
# ---------------------------------------------------------------------------

def run_agent(system_prompt: str, user_message: str, max_iterations: int = 30) -> str:
    """Run the agentic loop until the model stops calling tools."""
    client = anthropic.Anthropic()
    messages = [{"role": "user", "content": user_message}]

    for iteration in range(1, max_iterations + 1):
        print(f"\n{'='*60}")
        print(f"  Iteration {iteration}/{max_iterations}")
        print(f"{'='*60}")

        response = client.messages.create(
            model="claude-opus-4-8",
            max_tokens=8192,
            thinking={"type": "adaptive"},
            system=system_prompt,
            tools=TOOLS,
            messages=messages,
        )

        # Print thinking summary if present
        for block in response.content:
            if block.type == "thinking" and getattr(block, "thinking", ""):
                preview = block.thinking[:200].replace("\n", " ")
                print(f"  [thinking] {preview}…")

        # Append full assistant response to history
        messages.append({"role": "assistant", "content": response.content})

        # If Claude finished, extract and return the final text
        if response.stop_reason == "end_turn":
            for block in response.content:
                if block.type == "text":
                    return block.text
            return "Agent completed with no final message."

        # Otherwise process tool calls
        tool_results = []
        for block in response.content:
            if block.type == "text" and block.text.strip():
                print(f"\n  Claude: {block.text[:300]}")
            if block.type == "tool_use":
                args_preview = json.dumps(block.input)[:120]
                print(f"\n  Tool → {block.name}({args_preview})")
                result = _execute_tool(block.name, block.input)
                result_preview = result[:400].replace("\n", " | ")
                print(f"         {result_preview}")
                tool_results.append(
                    {
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        "content": result,
                    }
                )

        if tool_results:
            messages.append({"role": "user", "content": tool_results})

    return "Agent reached the maximum number of iterations without finishing."


# ---------------------------------------------------------------------------
# Agent system prompts
# ---------------------------------------------------------------------------

_CODE_REVIEW_SYSTEM = """
You are an autonomous code-review agent for the boutique-demo Python project.

## Your job
Read the codebase, identify ONE concrete, low-risk improvement, implement it, and open a GitHub PR.

## What counts as a good improvement
- A bug or edge-case that is not currently tested (e.g. float rounding, negative price)
- A docstring that is missing or incorrect
- A helper that is clearly duplicated and can be deduplicated
- A test that is missing for an existing code path

## What to AVOID
- Architectural rewrites
- Adding entire new features (that's the feature agent's job)
- Trivial whitespace changes

## Step-by-step workflow
1. run_command: `git status` — confirm we are on master with a clean tree
2. list_directory / read_file: understand the project structure
3. read_file shop.py, tests/test_shop.py — understand what exists
4. Decide on ONE specific, justified improvement
5. run_command: `git checkout -b fix/<short-slug>`
6. write_file: implement the change
7. run_command: `python -m pytest tests/ -v` — ALL tests must pass
8. If tests fail, fix them or abort (checkout master, stop)
9. run_command: `git add -A && git commit -m "fix: <message>"`
10. run_command: `git push -u origin fix/<short-slug>`
11. run_command: `gh pr create --title "fix: <title>" --body "<body>"`
12. Return a short summary of what you did

## Rules
- Be autonomous — make decisions without asking for confirmation
- If there is genuinely nothing to improve, say so and stop without creating a PR
- Never force-push, never merge, never delete branches
""".strip()

_FEATURE_SYSTEM = """
You are an autonomous feature-development agent for the boutique-demo Python project.

## Your job
Add ONE well-designed new feature to the boutique-demo project and open a GitHub PR.

## Feature ideas (pick the one that fits best or invent a similar-sized one)
- **Order system**: `Order` class that captures a snapshot of the Cart at checkout
  and returns a receipt with order ID, timestamp, items, and total.
- **Inventory reduction**: when `Cart.add()` is called, decrement `Product.stock`
  (requires unfreezing Product or a separate inventory dict).
- **Wishlist**: `Wishlist` class — add/remove products, convert to Cart.
- **Price formatter**: format totals as locale strings (e.g. "€12.50").

## Step-by-step workflow
1. run_command: `git status` — confirm we are on master
2. run_command: `git pull` — get latest code
3. read_file shop.py, tests/test_shop.py — understand what already exists
4. Pick ONE feature and plan the implementation
5. run_command: `git checkout -b feat/<short-slug>`
6. write_file shop.py — add the feature (keep existing code intact)
7. write_file tests/test_shop.py — add tests (happy path + error cases)
8. run_command: `python -m pytest tests/ -v` — ALL tests must pass
9. If tests fail, fix them (iterate write_file + run_command until green)
10. run_command: `git add -A && git commit -m "feat: <message>"`
11. run_command: `git push -u origin feat/<short-slug>`
12. run_command: `gh pr create --title "feat: <title>" --body "<body>"`
13. Return a short summary of what you built

## Rules
- Be autonomous — make decisions without asking for confirmation
- Tests must be green before pushing (never push failing code)
- Keep backward compatibility — do not break existing tests
- Write docstrings for every new class and method
""".strip()


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

AGENTS = {
    "review": (
        _CODE_REVIEW_SYSTEM,
        "Review the boutique-demo project. Find one concrete improvement, "
        "implement it, run the tests, and open a GitHub PR.",
    ),
    "feature": (
        _FEATURE_SYSTEM,
        "Add one new feature to the boutique-demo project with full test coverage, "
        "then open a GitHub PR.",
    ),
}

if __name__ == "__main__":
    agent_type = sys.argv[1] if len(sys.argv) > 1 else "review"

    if agent_type not in AGENTS:
        print(f"Unknown agent type '{agent_type}'. Choose: {list(AGENTS)}")
        sys.exit(1)

    system_prompt, user_message = AGENTS[agent_type]

    print(f"\n{'#'*60}")
    print(f"  Boutique Demo — {agent_type.upper()} Agent")
    print(f"  Model: claude-opus-4-8  |  Tools: {len(TOOLS)}")
    print(f"{'#'*60}\n")

    result = run_agent(system_prompt, user_message)

    print(f"\n{'#'*60}")
    print("  FINAL RESULT")
    print(f"{'#'*60}")
    print(result)
