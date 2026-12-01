"""MCP Server Evaluation Harness

Adapted by cece-agent-skills for cross-platform CLI use and read-only evaluation.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import re
import sys
import time
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from anthropic import Anthropic

MAX_MODEL_ROUNDS = 12

EVALUATION_PROMPT = """You are an AI assistant with access to tools.

When given a task, you MUST:
1. Use the available tools to complete the task
2. Provide summary of each step in your approach, wrapped in <summary> tags
3. Provide feedback on the tools provided, wrapped in <feedback> tags
4. Provide your final response, wrapped in <response> tags

Summary Requirements:
- In your <summary> tags, you must explain:
  - The steps you took to complete the task
  - Which tools you used, in what order, and why
  - The inputs you provided to each tool
  - The outputs you received from each tool
  - A summary for how you arrived at the response

Feedback Requirements:
- In your <feedback> tags, provide constructive feedback on the tools:
  - Comment on tool names: Are they clear and descriptive?
  - Comment on input parameters: Are they well-documented? Are required vs optional parameters clear?
  - Comment on descriptions: Do they accurately describe what the tool does?
  - Comment on any errors encountered during tool usage: Did the tool fail to execute? Did the tool return too many tokens?
  - Identify specific areas for improvement and explain WHY they would help
  - Be specific and actionable in your suggestions

Response Requirements:
- Your response should be concise and directly address what was asked
- Always wrap your final response in <response> tags
- If you cannot solve the task return <response>NOT_FOUND</response>
- For numeric responses, provide just the number
- For IDs, provide just the ID
- For names or text, provide the exact text requested
- Your response should go last"""


def parse_evaluation_file(file_path: Path) -> list[dict[str, Any]]:
    """Parse XML evaluation file with qa_pair elements."""
    try:
        root = ET.parse(file_path).getroot()
    except ET.ParseError as exc:
        raise ValueError(f"Invalid XML in {file_path}: {exc}") from exc
    if root.tag != "evaluation":
        raise ValueError(f"{file_path}: expected an <evaluation> root")
    evaluations = []
    for index, pair in enumerate(root.findall(".//qa_pair"), start=1):
        question = pair.findtext("question", "").strip()
        answer = pair.findtext("answer", "").strip()
        if not question or not answer:
            raise ValueError(f"{file_path}: question and answer required for pair {index}")
        evaluations.append({"question": question, "answer": answer})
    if not evaluations:
        raise ValueError(f"{file_path}: expected at least one <qa_pair>")
    return evaluations


def extract_xml_content(text: str, tag: str) -> str | None:
    """Extract content from XML tags."""
    pattern = rf"<{tag}>(.*?)</{tag}>"
    matches = re.findall(pattern, text, re.DOTALL)
    return matches[-1].strip() if matches else None


async def agent_loop(
    client: Anthropic,
    model: str,
    question: str,
    tools: list[dict[str, Any]],
    connection: Any,
) -> tuple[str, dict[str, Any]]:
    """Run the agent loop with MCP tools."""
    messages = [{"role": "user", "content": question}]

    allowed_names = {tool["name"] for tool in tools}
    tool_metrics = {}
    for round_number in range(1, MAX_MODEL_ROUNDS + 1):
        response = await asyncio.to_thread(
            client.messages.create, model=model, max_tokens=4096,
            system=EVALUATION_PROMPT, messages=messages, tools=tools,
        )
        if response.stop_reason != "tool_use":
            text = "\n".join(block.text for block in response.content if block.type == "text")
            return text, tool_metrics
        if round_number == MAX_MODEL_ROUNDS:
            break

        messages.append({"role": "assistant", "content": response.content})
        results = []
        for call in response.content:
            if call.type != "tool_use":
                continue
            tool_error = False
            started = time.monotonic()
            if call.name not in allowed_names:
                content = "This tool is outside the evaluation's read-only tool list."
                tool_error = True
            else:
                try:
                    result = await connection.call_tool(call.name, call.input)
                    content = json.dumps(result, ensure_ascii=False)
                    tool_error = isinstance(result, dict) and bool(result.get("isError"))
                except Exception as exc:
                    content = f"Error executing {call.name}: {exc}"
                    tool_error = True
                metrics = tool_metrics.setdefault(call.name, {"count": 0, "successful": 0, "durations": []})
                metrics["count"] += 1
                metrics["successful"] += int(not tool_error)
                metrics["durations"].append(time.monotonic() - started)
            results.append({"type": "tool_result", "tool_use_id": call.id,
                            "content": content, "is_error": tool_error})
        if not results:
            raise ValueError("The model requested tool use without supplying a tool call.")
        messages.append({"role": "user", "content": results})

    return f"<feedback>Incomplete: model round limit ({MAX_MODEL_ROUNDS}) reached.</feedback>", tool_metrics


async def evaluate_single_task(
    client: Anthropic,
    model: str,
    qa_pair: dict[str, Any],
    tools: list[dict[str, Any]],
    connection: Any,
    task_index: int,
) -> dict[str, Any]:
    """Evaluate a single QA pair with the given tools."""
    start_time = time.time()

    print(f"Task {task_index + 1}: Running task with question: {qa_pair['question']}")
    response, tool_metrics = await agent_loop(client, model, qa_pair["question"], tools, connection)

    response_value = extract_xml_content(response, "response")
    summary = extract_xml_content(response, "summary")
    feedback = extract_xml_content(response, "feedback")

    duration_seconds = time.time() - start_time
    successful_calls = sum(metrics["successful"] for metrics in tool_metrics.values())

    return {
        "question": qa_pair["question"],
        "expected": qa_pair["answer"],
        "actual": response_value,
        "score": int(response_value == qa_pair["answer"] and successful_calls > 0),
        "successful_calls": successful_calls,
        "total_duration": duration_seconds,
        "tool_calls": tool_metrics,
        "num_tool_calls": sum(len(metrics["durations"]) for metrics in tool_metrics.values()),
        "summary": summary,
        "feedback": feedback,
    }


REPORT_HEADER = """
# Evaluation Report

## Summary

- **Accuracy**: {correct}/{total} ({accuracy:.1f}%)
- **Average Task Duration**: {average_duration_s:.2f}s
- **Average Tool Calls per Task**: {average_tool_calls:.2f}
- **Total Tool Calls**: {total_tool_calls}

---
"""

TASK_TEMPLATE = """
### Task {task_num}

**Question**: {question}
**Ground Truth Answer**: `{expected_answer}`
**Actual Answer**: `{actual_answer}`
**Answer matches and a tool call succeeded**: {correct_indicator}
**Successful Tool Calls**: {successful_calls}
**Duration**: {total_duration:.2f}s
**Tool Calls**: {tool_calls}

**Summary**
{summary}

**Feedback**
{feedback}

---
"""


async def run_evaluation(
    client: Anthropic,
    qa_pairs: list[dict[str, Any]],
    connection: Any,
    model: str,
    allowed_names: list[str] | None = None,
) -> str:
    """Run evaluation with MCP server tools."""
    print("🚀 Starting Evaluation")

    tools = await connection.list_tools(allowed_names)
    print(f"📋 Loaded {len(tools)} tools from MCP server")

    print(f"📋 Loaded {len(qa_pairs)} evaluation tasks")

    results = []
    for i, qa_pair in enumerate(qa_pairs):
        print(f"Processing task {i + 1}/{len(qa_pairs)}")
        result = await evaluate_single_task(client, model, qa_pair, tools, connection, i)
        results.append(result)

    correct = sum(r["score"] for r in results)
    accuracy = (correct / len(results)) * 100 if results else 0
    average_duration_s = sum(r["total_duration"] for r in results) / len(results) if results else 0
    average_tool_calls = sum(r["num_tool_calls"] for r in results) / len(results) if results else 0
    total_tool_calls = sum(r["num_tool_calls"] for r in results)

    report = REPORT_HEADER.format(
        correct=correct,
        total=len(results),
        accuracy=accuracy,
        average_duration_s=average_duration_s,
        average_tool_calls=average_tool_calls,
        total_tool_calls=total_tool_calls,
    )

    report += "".join([
        TASK_TEMPLATE.format(
            task_num=i + 1,
            question=qa_pair["question"],
            expected_answer=qa_pair["answer"],
            actual_answer=result["actual"] or "N/A",
            correct_indicator="✅" if result["score"] else "❌",
            successful_calls=result["successful_calls"],
            total_duration=result["total_duration"],
            tool_calls=json.dumps(result["tool_calls"], indent=2),
            summary=result["summary"] or "N/A",
            feedback=result["feedback"] or "N/A",
        )
        for i, (qa_pair, result) in enumerate(zip(qa_pairs, results))
    ])

    return report


def parse_headers(header_list: list[str]) -> dict[str, str]:
    """Parse header strings in format 'Key: Value' into a dictionary."""
    headers = {}
    for header in header_list:
        name, separator, value = header.partition(":")
        if not separator or not name.strip():
            raise ValueError("Invalid --header (expected Key: Value)")
        headers[name.strip()] = value.strip()
    return headers


def parse_env_vars(env_list: list[str]) -> dict[str, str]:
    """Parse environment variable strings in format 'KEY=VALUE' into a dictionary."""
    env = {}
    for env_var in env_list:
        name, separator, value = env_var.partition("=")
        if not separator or not name.strip():
            raise ValueError("Invalid --env (expected KEY=VALUE)")
        env[name.strip()] = value
    return env


async def main(argv=None):
    parser = argparse.ArgumentParser(description="Evaluate read-only MCP tools with Claude")
    parser.add_argument("eval_file", type=Path, help="Path to the evaluation XML (place before -a/-e/-H)")
    parser.add_argument("-t", "--transport", choices=["stdio", "sse", "http"], default="stdio")
    parser.add_argument("-m", "--model", default=os.getenv("ANTHROPIC_MODEL"),
                        help="Model available to your account (default: ANTHROPIC_MODEL)")
    parser.add_argument("--allow-tool", action="append", metavar="NAME",
                        help="Select a reviewed read-only tool by exact name; repeat for more tools")

    stdio_group = parser.add_argument_group("stdio options")
    stdio_group.add_argument("-c", "--command", help="Command to run MCP server (stdio only)")
    stdio_group.add_argument("-a", "--args", nargs="+", action="extend", help="Arguments for the command (stdio only)")
    stdio_group.add_argument("--arg", action="append", dest="args", metavar="ARG",
                             help="One server argument; repeat in order, use --arg=--flag for flags")
    stdio_group.add_argument("-e", "--env", nargs="+", action="extend", help="Environment variables in KEY=VALUE format (stdio only)")

    remote_group = parser.add_argument_group("sse/http options")
    remote_group.add_argument("-u", "--url", help="MCP server URL (sse/http only)")
    remote_group.add_argument("-H", "--header", nargs="+", action="extend", dest="headers", help="HTTP headers in 'Key: Value' format (sse/http only)")

    parser.add_argument("-o", "--output", type=Path, help="Output file for evaluation report (default: stdout)")

    args = parser.parse_args(argv)
    try:
        qa_pairs = parse_evaluation_file(args.eval_file)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    if not args.model:
        parser.error("Choose an available model with --model or ANTHROPIC_MODEL")
    try:
        from anthropic import Anthropic
        from connections import create_connection
    except ImportError as exc:
        parser.error(f"Install the optional packages in scripts/requirements.txt ({exc})")

    try:
        headers = parse_headers(args.headers or [])
        env_vars = parse_env_vars(args.env) if args.env else None
        connection = create_connection(
            transport=args.transport,
            command=args.command,
            args=args.args,
            env=env_vars,
            url=args.url,
            headers=headers,
        )
    except ValueError as e:
        parser.error(str(e))

    client = Anthropic()
    print(f"🔗 Connecting to MCP server via {args.transport}...")

    async with connection:
        print("✅ Connected successfully")
        try:
            report = await run_evaluation(client, qa_pairs, connection, args.model, args.allow_tool)
        except ValueError as exc:
            parser.error(str(exc))

    if args.output:
        args.output.write_text(report, encoding="utf-8")
        print(f"\n✅ Report saved to {args.output}")
    else:
        print("\n" + report)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    asyncio.run(main())
