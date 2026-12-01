---
name: mcp-builder
description: "设计、实现或验收 MCP（Model Context Protocol）服务，把 API 或本地数据提供给 Agent 调用。Use to design MCP tools, build a Python or TypeScript MCP server, or verify tools/list and tools/call from a client."
license: Apache-2.0
---

# 设计、实现和验收 MCP 服务

本库改编自 Anthropic 的 MCP Builder，供业务同事、开发者和测试人员使用。[使用指南与案例](README.md) · [来源与改编说明](UPSTREAM.md)

先用一句话写出使用者要完成的任务。例如「现场同事报出 AP 资产编号后，Agent 能查到安装位置」。据此确定要交付工具设计、可运行的服务，还是一份现有服务的验收记录。沿用项目的工作语言、依赖版本和客户端。

| 手头的条件 | 可以交付什么 | 怎样核对 |
| --- | --- | --- |
| 只有对话、接口文档或几行样本 | 可复制的工具契约，包括用途、输入、返回值、权限和验收用例 | 让需求方用一条已知记录和一个反例核对预期，标为「设计已核对」 |
| 能读写项目和运行命令 | 服务代码、依赖、启动方式，以及本地调用记录 | 编译或导入后，用 MCP 客户端列出工具、实际调用并比对返回值 |
| 能使用现成的 MCP 客户端或测试环境 | 指定客户端、传输和数据范围内的验收结果 | 记录客户端实际发现的工具、调用参数和返回值。外部服务尚未连通时，保留用于复测的输入 |

## 1. 把一个任务写成工具契约

- 从用户会说的请求出发，为动作选稳定的工具名。说明谁会调用、数据来自哪里、返回哪些字段。查询工具写清筛选、分页或无记录的行为。写入工具还要说明副作用、所需权限，以及重试是否会重复写入。
- 用 JSON Schema 描述必填字段、类型和限制。给出一组输入和对应输出，区分格式错误、无记录和上游暂时不可用。给只显示文本的客户端提供可读结果，有结构化输出时让两者表达相同的值。
- 同事可以直接打开[合成 AP 清单与用例](examples/ap-inventory.json)演练。试着问「`AP-001` 安装在哪里？」先从清单独立查出预期，再对照用例。随后试一个合法但不存在的编号和一个格式错误的编号。填入的预期值可交给开发者用作验收依据。[工具设计参考](reference/mcp_best_practices.md)

只有对话时，把契约和用例直接交给用户。有本地文档就按其版本设计。能联网时可查项目所用版本的规范和 SDK。无法核实的接口、字段或版本写为待确认。[MCP 规范](https://modelcontextprotocol.io/specification)

## 2. 在项目里实现

先查看依赖清单和锁文件。Python 可按项目版本使用 FastMCP，TypeScript 根据实际包名和主版本选择指南。保留已有调用方使用的工具名、字段和传输。桌面客户端能启动本地进程时可选 stdio，只接受远程 URL 的客户端需要它支持的 HTTP 端点。[Python](reference/python_mcp_server.md) · [TypeScript v1](reference/node_mcp_server.md) · [TypeScript v2](reference/node_mcp_server_v2.md)

实现时把输入校验、调用上游和格式化结果分开。stdio 的标准输出用于协议消息，诊断信息写到标准错误。远程服务按预期调用方配置身份验证和访问范围。把可用工具限制在该任务确实需要的操作，工具注解只描述行为，权限由服务或凭据实际控制。

**用包里的只读示例试接一个客户端。** 这个示例从同目录的 JSON 读取合成数据，启动与调用均可离线。参考服务需要 Python 3.10 或更高版本。若环境还没有依赖，先用该环境的解释器安装 `python -m pip install "mcp>=1.12,<2"`。Windows 可用 `py -3`、macOS/Linux 可用 `python3` 选择解释器。安装和启动应使用同一个环境。

在支持 stdio 的客户端创建本地服务。启动命令填写该环境的 Python 可执行文件，参数列表只放一个元素，即解压目录内 [ap_inventory_server.py](examples/ap_inventory_server.py) 的完整路径。路径包含空格也作为一个参数传入。客户端负责启动子进程。直接在终端启动时进程会等待客户端消息。

## 3. 验收并交接

1. 用客户端的工具列表或协议方法 `tools/list` 查找工具，核对输入 schema。使用 AP 示例时应找到 `get_access_point`。
2. 用客户端的调用界面或 `tools/call` 传入 `{"asset_id":"AP-001"}`，预期返回二楼「东区会议室」。再查 `AP-999`，预期为 `not_found`。小写的 `ap-001` 应触发输入错误。在自己的服务上，用同样的方法替换为获准使用的测试记录。
3. 记录每项的**输入、预期、实际返回和状态**。仅讨论过的写「未运行」，执行并满足预期的写「通过」，不一致时附错误与复现输入。记录 SDK、客户端和测试数据来源，方便下一位同事复测。只在本地样本上通过时，单独列出目标客户端或真实 API 仍待验证的项目。

要评估模型能否自主选对工具，可让同事或任一支持 MCP 的 Agent 用相同的问题操作，比较答案与调用记录。也可以按[评估指南](reference/evaluation.md)使用可选的 Anthropic 脚本。后者需要网络、API 凭据和账户可用的模型，问题、工具描述和返回结果会发给该 API。设计、样本演练和本地 MCP 调用均可独立完成。

## English quick start

With chat alone, use the [sample inventory](examples/ap-inventory.json) to write a tool contract and predict the three outcomes. Mark them as a walkthrough. To run the same cases, configure a stdio client with your Python interpreter as the command and the absolute path to [ap_inventory_server.py](examples/ap_inventory_server.py) as its single argument. The example needs Python 3.10+ and `mcp>=1.12,<2`.

List the tools, then call `get_access_point` with `{"asset_id":"AP-001"}`. Expect floor 2 and location `东区会议室`. Compare the missing and invalid IDs in the fixture as well. Hand off the expected and observed results, client and SDK version. Record any case you could not run as untested.
