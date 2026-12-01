# MCP Server Evaluation Guide

随包评估器每题最多调用模型 12 轮。如果最后一轮仍请求工具，该题记为未完成，报告保留已有调用记录，随后继续下一题。

本文由 cece-agent-skills 根据 Anthropic 原版改编。初次接入时，先用包里的两道 AP 查询题，各调用一次工具，用已知答案核对从请求到报告的流程。评估复杂服务时，可按实际工作流扩展到约 10 道独立题，覆盖分页、关联查询、歧义和错误处理。[两道示例题](../scripts/example_evaluation.xml)

## Overview

This document provides guidance on creating comprehensive evaluations for MCP servers. Evaluations test whether LLMs can effectively use your MCP server to answer realistic, complex questions using only the tools provided.

---

## Quick Reference

### Evaluation Requirements
- Start with the two bundled questions for a smoke test. For a broader evaluation, aim for about ten representative questions.
- Questions must be READ-ONLY, INDEPENDENT, NON-DESTRUCTIVE
- Include multi-tool questions when the workflow requires several lookups or an aggregation.
- Answers must be single, verifiable values
- Answers must be STABLE (won't change over time)

### Output Format
```xml
<evaluation>
   <qa_pair>
      <question>Your question here</question>
      <answer>Single verifiable answer</answer>
   </qa_pair>
</evaluation>
```

---

## Purpose of Evaluations

The measure of quality of an MCP server is NOT how well or comprehensively the server implements tools, but how well these implementations (input/output schemas, docstrings/descriptions, functionality) enable LLMs with no other context and access ONLY to the MCP servers to answer realistic and difficult questions.

## Evaluation Overview

Choose enough human-readable questions to cover the workflows being evaluated. Each question should be:
- Realistic
- Clear and concise
- Unambiguous
- Matched to the workflow, from one direct lookup to a multi-tool investigation
- Answerable with a single, verifiable value that you identify in advance

## Question Guidelines

### Core Requirements

1. **Questions MUST be independent**
   - Each question should NOT depend on the answer to any other question
   - Should not assume prior write operations from processing another question

2. **Questions MUST require ONLY READ-ONLY tool use**
   - Should not instruct or require modifying state to arrive at the correct answer

3. **Keep questions realistic, clear and concise**
   - Include multi-step cases when testing whether a model can plan across tools.

### Complexity and Depth

4. **Use deep exploration cases for research workflows**
   - Consider multi-hop questions requiring multiple sub-questions and sequential tool calls
   - Each step can use information found earlier in the same question

5. **Questions may require extensive paging**
   - May need paging through multiple pages of results
   - May require querying old data (1-2 years out-of-date) to find niche information
   - Include paging where the service returns fewer records than the workflow needs.

6. **Test understanding in multi-step cases**
   - Rather than surface-level knowledge
   - May pose complex ideas as True/False questions requiring evidence
   - May use multiple-choice format where LLM must search different hypotheses

7. **For a research task, go beyond one keyword lookup**
   - Do not include specific keywords from the target content
   - Use synonyms, related concepts, or paraphrases
   - Require multiple searches, analyzing multiple related items, extracting context, then deriving the answer

### Tool Testing

8. **Questions should stress-test tool return values**
   - May elicit tools returning large JSON objects or lists, overwhelming the LLM
   - Should require understanding multiple modalities of data:
     - IDs and names
     - Timestamps and datetimes (months, days, years, seconds)
     - File IDs, names, extensions, and mimetypes
     - URLs, GIDs, etc.
   - Should probe the tool's ability to return all useful forms of data

9. **Questions should MOSTLY reflect real human use cases**
   - The kinds of information retrieval tasks that HUMANS assisted by an LLM would care about

10. **Include enough calls to complete each workflow**
    - This challenges LLMs with limited context
    - Encourages MCP server tools to reduce information returned

11. **Include ambiguous questions**
    - May be ambiguous OR require difficult decisions on which tools to call
    - Force the LLM to potentially make mistakes or misinterpret
    - Ensure that despite AMBIGUITY, there is STILL A SINGLE VERIFIABLE ANSWER

### Stability

12. **Questions must be designed so the answer DOES NOT CHANGE**
    - Do not ask questions that rely on "current state" which is dynamic
    - For example, do not count:
      - Number of reactions to a post
      - Number of replies to a thread
      - Number of members in a channel

13. **DO NOT let the MCP server RESTRICT the kinds of questions you create**
    - Create challenging and complex questions
    - Some may not be solvable with the available MCP server tools
    - Questions may require specific output formats (datetime vs. epoch time, JSON vs. MARKDOWN)
    - Record how many calls each workflow actually takes.

## Answer Guidelines

### Verification

1. **Answers must be VERIFIABLE via direct string comparison**
   - If the answer can be re-written in many formats, clearly specify the output format in the QUESTION
   - Examples: "Use YYYY/MM/DD.", "Respond True or False.", "Answer A, B, C, or D and nothing else."
   - Answer should be a single VERIFIABLE value such as:
     - User ID, user name, display name, first name, last name
     - Channel ID, channel name
     - Message ID, string
     - URL, title
     - Numerical quantity
     - Timestamp, datetime
     - Boolean (for True/False questions)
     - Email address, phone number
     - File ID, file name, file extension
     - Multiple choice answer
   - Answers must not require special formatting or complex, structured output
   - Answer will be verified using DIRECT STRING COMPARISON

### Readability

2. **Answers should generally prefer HUMAN-READABLE formats**
   - Examples: names, first name, last name, datetime, file name, message string, URL, yes/no, true/false, a/b/c/d
   - Rather than opaque IDs (though IDs are acceptable)
   - The VAST MAJORITY of answers should be human-readable

### Stability

3. **Answers must be STABLE/STATIONARY**
   - Look at old content (e.g., conversations that have ended, projects that have launched, questions answered)
   - Create QUESTIONS based on "closed" concepts that will always return the same answer
   - Questions may ask to consider a fixed time window to insulate from non-stationary answers
   - Rely on context UNLIKELY to change
   - Example: if finding a paper name, be SPECIFIC enough so answer is not confused with papers published later

4. **Answers must be CLEAR and UNAMBIGUOUS**
   - Questions must be designed so there is a single, clear answer
   - Answer can be derived from using the MCP server tools

### Diversity

5. **Answers must be DIVERSE**
   - Answer should be a single VERIFIABLE value in diverse modalities and formats
   - User concept: user ID, user name, display name, first name, last name, email address, phone number
   - Channel concept: channel ID, channel name, channel topic
   - Message concept: message ID, message string, timestamp, month, day, year

6. **Answers must NOT be complex structures**
   - Not a list of values
   - Not a complex object
   - Not a list of IDs or strings
   - Not natural language text
   - UNLESS the answer can be straightforwardly verified using DIRECT STRING COMPARISON
   - And can be realistically reproduced
   - It should be unlikely that an LLM would return the same list in any other order or format

## Evaluation Process

### Step 1: Documentation Inspection

Read the documentation of the target API to understand:
- Available endpoints and functionality
- If ambiguity exists, fetch additional information from the web
- Read the API and SDK documentation available to the user. Saved documentation also works offline.

### Step 2: Tool Inspection

List the tools available in the MCP server:
- Inspect the MCP server directly
- Understand input/output schemas, docstrings, and descriptions
- WITHOUT calling the tools themselves at this stage

### Step 3: Developing Understanding

Repeat steps 1 & 2 until you have a good understanding:
- Iterate multiple times
- Think about the kinds of tasks you want to create
- Refine your understanding
- At NO stage should you READ the code of the MCP server implementation itself
- Use your intuition and understanding to create reasonable, realistic, but VERY challenging tasks

### Step 4: Read-Only Content Inspection

After understanding the API and tools, USE the MCP server tools:
- Inspect content using READ-ONLY and NON-DESTRUCTIVE operations ONLY
- Goal: identify specific content (e.g., users, channels, messages, projects, tasks) for creating realistic questions
- Should NOT call any tools that modify state
- Will NOT read the code of the MCP server implementation itself
- Work through independent questions in sequence or divide them among reviewers. Give each reviewer the same read-only permissions and test data.
- BE CAREFUL: SOME TOOLS may return LOTS OF DATA which would cause you to run out of CONTEXT
- Make INCREMENTAL, SMALL, AND TARGETED tool calls for exploration
- In all tool call requests, use the `limit` parameter to limit results (<10)
- Use pagination

### Step 5: Task Generation

After inspecting the content, write the questions for the chosen workflows:
- An LLM should be able to answer these with the MCP server
- Follow all question and answer guidelines above

## Output Format

Each QA pair consists of a question and an answer. The output should be an XML file with this structure:

```xml
<evaluation>
   <qa_pair>
      <question>Find the project created in Q2 2024 with the highest number of completed tasks. What is the project name?</question>
      <answer>Website Redesign</answer>
   </qa_pair>
   <qa_pair>
      <question>Search for issues labeled as "bug" that were closed in March 2024. Which user closed the most issues? Provide their username.</question>
      <answer>sarah_dev</answer>
   </qa_pair>
   <qa_pair>
      <question>Look for pull requests that modified files in the /api directory and were merged between January 1 and January 31, 2024. How many different contributors worked on these PRs?</question>
      <answer>7</answer>
   </qa_pair>
   <qa_pair>
      <question>Find the repository with the most stars that was created before 2023. What is the repository name?</question>
      <answer>data-pipeline</answer>
   </qa_pair>
</evaluation>
```

## Evaluation Examples

### Good Questions

**Example 1: Multi-hop question requiring deep exploration (GitHub MCP)**
```xml
<qa_pair>
   <question>Find the repository that was archived in Q3 2023 and had previously been the most forked project in the organization. What was the primary programming language used in that repository?</question>
   <answer>Python</answer>
</qa_pair>
```

This question is good because:
- Requires multiple searches to find archived repositories
- Needs to identify which had the most forks before archival
- Requires examining repository details for the language
- Answer is a simple, verifiable value
- Based on historical (closed) data that won't change

**Example 2: Requires understanding context without keyword matching (Project Management MCP)**
```xml
<qa_pair>
   <question>Locate the initiative focused on improving customer onboarding that was completed in late 2023. The project lead created a retrospective document after completion. What was the lead's role title at that time?</question>
   <answer>Product Manager</answer>
</qa_pair>
```

This question is good because:
- Doesn't use specific project name ("initiative focused on improving customer onboarding")
- Requires finding completed projects from specific timeframe
- Needs to identify the project lead and their role
- Requires understanding context from retrospective documents
- Answer is human-readable and stable
- Based on completed work (won't change)

**Example 3: Complex aggregation requiring multiple steps (Issue Tracker MCP)**
```xml
<qa_pair>
   <question>Among all bugs reported in January 2024 that were marked as critical priority, which assignee resolved the highest percentage of their assigned bugs within 48 hours? Provide the assignee's username.</question>
   <answer>alex_eng</answer>
</qa_pair>
```

This question is good because:
- Requires filtering bugs by date, priority, and status
- Needs to group by assignee and calculate resolution rates
- Requires understanding timestamps to determine 48-hour windows
- Tests pagination (potentially many bugs to process)
- Answer is a single username
- Based on historical data from specific time period

**Example 4: Requires synthesis across multiple data types (CRM MCP)**
```xml
<qa_pair>
   <question>Find the account that upgraded from the Starter to Enterprise plan in Q4 2023 and had the highest annual contract value. What industry does this account operate in?</question>
   <answer>Healthcare</answer>
</qa_pair>
```

This question is good because:
- Requires understanding subscription tier changes
- Needs to identify upgrade events in specific timeframe
- Requires comparing contract values
- Must access account industry information
- Answer is simple and verifiable
- Based on completed historical transactions

### Poor Questions

**Example 1: Answer changes over time**
```xml
<qa_pair>
   <question>How many open issues are currently assigned to the engineering team?</question>
   <answer>47</answer>
</qa_pair>
```

This question is poor because:
- The answer will change as issues are created, closed, or reassigned
- Not based on stable/stationary data
- Relies on "current state" which is dynamic

**Example 2: Too easy with keyword search**
```xml
<qa_pair>
   <question>Find the pull request with title "Add authentication feature" and tell me who created it.</question>
   <answer>developer123</answer>
</qa_pair>
```

This question is poor because:
- Can be solved with a straightforward keyword search for exact title
- Doesn't require deep exploration or understanding
- No synthesis or analysis needed

**Example 3: Ambiguous answer format**
```xml
<qa_pair>
   <question>List all the repositories that have Python as their primary language.</question>
   <answer>repo1, repo2, repo3, data-pipeline, ml-tools</answer>
</qa_pair>
```

This question is poor because:
- Answer is a list that could be returned in any order
- Difficult to verify with direct string comparison
- LLM might format differently (JSON array, comma-separated, newline-separated)
- Better to ask for a specific aggregate (count) or superlative (most stars)

## Verification Process

After creating evaluations:

1. **Examine the XML file** to understand the schema
2. **Run each task** with the available read-only tools and independently check the expected answer.
3. **Flag any operations** that require WRITE or DESTRUCTIVE operations
4. **Accumulate all CORRECT answers** and replace any incorrect answers in the document
5. **Remove any `<qa_pair>`** that require WRITE or DESTRUCTIVE operations

Record the observed results next to the expected answers. A walkthrough based on a fixture can establish an expected answer. A live pass requires a recorded tool call.

## Tips for Creating Quality Evaluations

1. **Think Hard and Plan Ahead** before generating tasks
2. **Keep questions independent** so a single reviewer or several reviewers can reproduce them
3. **Focus on Realistic Use Cases** that humans would actually want to accomplish
4. **Create Challenging Questions** that test the limits of the MCP server's capabilities
5. **Ensure Stability** by using historical data and closed concepts
6. **Verify Answers** by solving the questions yourself using the MCP server tools
7. **Iterate and Refine** based on what you learn during the process

---

# 运行评估

用同一份题目分别交给人工或支持 MCP 的 Agent，记录工具名、实参、返回值和最终答案，即可对比结果。离线时可以先用[合成 AP 清单](../examples/ap-inventory.json)推演预期值。运行中的 MCP 客户端可以实际调用并核对同一份数据。[技能入口](../SKILL.md)

## 可选的 Anthropic 自动评估器

[评估脚本](../scripts/evaluation.py)通过 Anthropic Messages API 让模型调用你指定的 MCP 测试服务，再逐题按字符串比对答案。调用会将问题、已选工具的描述和参数定义、工具返回及错误信息发送给 Anthropic API。请用只读凭据和允许发送到该 API 的测试数据。工具上的只读标记由服务提供，实际权限由服务和凭据决定。

以下命令从解压或安装后的 **mcp-builder 技能目录**执行。评估器使用 Python 3.10+。如果使用虚拟环境，请在该环境内执行命令，或将示例中的两个 `python` 都替换为同一个解释器的完整路径。Windows 可用 `py -3`，macOS/Linux 可用 `python3` 选择解释器。对于本地服务的 `-c` 参数，填写单一可执行文件路径。运行 `python -c "import sys; print(sys.executable)"` 可取得该路径。PowerShell 中，若完整路径含空格，用调用运算符启动，例如 `& "C:\My Env\Scripts\python.exe" scripts/evaluation.py --help`。同一路径作为 `-c` 的值时只需加引号。

1. 为在线评估安装[依赖](../scripts/requirements.txt)。

   ```sh
   python -m pip install -r scripts/requirements.txt
   ```

2. 通过当前环境的凭据管理方式提供 `ANTHROPIC_API_KEY`。将命令里的 `YOUR_MODEL_ID` 替换为账户可调用且支持工具使用的模型 ID。也可设置环境变量 `ANTHROPIC_MODEL`，命令行 `--model` 优先。工具列表和评估数据可由服务或同事在本地查验，运行 `python scripts/evaluation.py --help` 可查看 CLI 参数。

3. 本地使用 **stdio** 时，评估器会自行启动服务。下面的例子会运行包内的[只读 AP 示例](../examples/ap_inventory_server.py)，按[两道测试题](../scripts/example_evaluation.xml)查询位置和楼层，再写入 UTF-8 Markdown 报告。

   ```sh
   python scripts/evaluation.py scripts/example_evaluation.xml --model YOUR_MODEL_ID --allow-tool get_access_point -c python --arg examples/ap_inventory_server.py -o "AP 评估.md"
   ```

   每个服务参数可以单独重复 `--arg`，带空格的路径作为一个参数加引号，以短横线开头的服务参数写成 `--arg=--config`。原有多值选项 `-a/--args`、`-e/--env` 和 `-H/--header` 仍可用，XML 路径放在这些选项之前。使用 `-e` 配置子进程需要的环境变量，各操作系统均支持 `-e "KEY=value"`。

4. 远程服务先由维护者启动。将 URL 和工具名替换为测试端点的值。使用 Streamable HTTP 时执行下列命令，已有 SSE 服务将 `-t http` 换为 `-t sse`。如服务需要请求头，使用 `-H "Header-Name: value"`。

   ```sh
   python scripts/evaluation.py cases.xml --model YOUR_MODEL_ID -t http -u "https://example.com/mcp" --allow-tool list_records -o report.md
   ```

### 工具范围与结果

默认选取服务明确声明 `readOnlyHint: true` 的工具。指定一个或多个 `--allow-tool NAME` 会将可用工具限定为这些名称，也适合经人工确认仅供读取、但缺少标记的旧服务。未知名称、声明 `readOnlyHint: false` 或 `destructiveHint: true` 的工具会使选择失败。脚本会校验模型每次请求的工具是否在选定范围内。

报告列出每道题的期望值、实际值、通过状态、耗时及成功调用次数。通过要求答案逐字相符，且至少实际成功调用过一个选定工具。XML 需要一个 `<evaluation>` 根元素，且每个 `<qa_pair>` 都有非空的 `<question>` 与 `<answer>`。请使用稳定的样本和能逐字核对的答案。遇到模型权限错误时，核对凭据和模型 ID。工具不可用时，核对实际服务返回的名称、只读标记和测试账号权限。
