# 华为割接方案与前后状态比对

[技能指令](SKILL.md) · [来源与改编说明](UPSTREAM.md)

## 介绍

用维护窗口、影响范围和回退条件起草割接方案，或用同一设备变更前后的 `display` 采集文件检查接口、路由、邻居、高可用状态及 ARP/MAC 数量。工具读取本地日志，报告中的等级用于工程复核。正式放行、回退、配置下发和重启由变更授权人员决定并操作。

## 如何使用

首次用本地工具或切换环境时，在技能目录运行 `python3 scripts/check_env.py`。纯问答可跳过。没有终端或 Python 时标明未检测，先做人工复核。

1. 点名 `huawei-cutover-and-diff`，说明要方案还是差异报告。做方案时给出设备角色、维护窗口、已知影响与可恢复基线；做比对时提供有权使用的脱敏 Pre/Post 本地副本、需要覆盖的设备及命令、计划内变化。无需提供登录凭据、客户原始配置或现场连接。
2. 提供变更前后各一份[采集清单](references/capture-manifests.md)。脚本按稳定设备代号核对身份、阶段、采集时间和文件摘要，两个批次的文件名可以不同。旧日志仍可用于初筛，缺少配对证据时结论保持待复核。输入按 UTF-8 保存，每段保留原始完整命令头和实际数据行。
3. 核对报告所列已比对命令和覆盖缺口，再结合窗口内业务验证、阈值与计划变更向授权负责人提交建议。未采集的命令无法从报告推断。只有聊天环境时，可将最少量的脱敏命令头和结果粘贴到对话，由人员按同一规则核对。

## 使用案例

```text
使用 huawei-cutover-and-diff 人工复核以下合成快照。采集单上已核对二者来自同一台训练设备，前后顺序有效。GE0/0/1 上联应一直为 up。
割接前：
display interface brief
GE0/0/1 up up
割接后：
display interface brief
GE0/0/1 down down
请列出接口差异、等级和需要谁进一步核对，只给离线建议。
```

人工复核应识别同一接口由 up/up 变为 down/down，列为 P0 并提示负责人评估。脚本需要成对清单才给出可用于工程复核的设备比对结论。换成只有命令头的割接后快照，应提示补采，再判断接口状态。

---

## 目录结构

```text
huawei-cutover-and-diff/
├── SKILL.md                                     # Agent 技能主规范（双模式路由、红线与端到端流程）
├── README.md                                    # 人类阅读版安装与使用说明
├── scripts/
│   ├── check_env.py                             # 零依赖 Python 本地环境与 Pre/Post 采集路径预检
│   └── diff_cutover.py                          # 零依赖 Python 割接前后现网 display 状态自动比对引擎
├── references/
│   ├── cutover-sop-and-rollback.md              # T-7d 至 T+1d 标准割接 SOP、采集命令清单与止损回退红线
│   ├── capture-manifests.md                     # 配对同一设备的采集清单格式
│   └── diff-rules-and-thresholds.md             # 分协议（接口/路由/OSPF/BGP/Eth-Trunk/VRRP/HRP/M-LAG/ARP/MAC）比对阈值
└── assets/
    ├── cutover-plan-template.md                 # 交付物模板：《华为网络割接实施方案与应急回退预案》
    └── cutover-diff-summary-template.md         # 交付物模板：《割接前后现网状态比对与放行结论报告》
```

---

## 安装与部署

将单技能 ZIP 解压到普通资料目录并检查文件，按客户端的导入方式使用整个同名目录。文中命令从技能目录运行；Python 3.8 或以上即可。Windows 可将 `python3` 换为 `py -3`。

### 本地预检

```bash
python3 scripts/check_env.py
```

---

## 独立使用内置 Pre/Post 比对脚本

可以输入单台设备的两个文件，或输入两个批次的解包目录。加入前后采集清单后，脚本会用清单中的设备代号配对。

```bash
# 对比单台设备割接前后日志
python3 scripts/diff_cutover.py \
  --pre /path/to/SW-Core-pre.log \
  --post /path/to/SW-Core-post.log \
  --pre-manifest pre_manifest.csv --post-manifest post_manifest.csv

# 批量对比整网目录并输出 Markdown 报告（自定义 ARP/MAC 掉量告警阈值为 10%）
python3 scripts/diff_cutover.py \
  --pre /path/to/pre_logs/ \
  --post /path/to/post_logs/ \
  --pre-manifest pre_manifest.csv --post-manifest post_manifest.csv \
  --arp-drop-pct 10 \
  --mac-drop-pct 10 \
  -o cutover_diff_report.md

# 没有采集清单时可输出 JSON 初筛，结果仍需核实设备身份和时间
python3 scripts/diff_cutover.py \
  --pre pre.log --post post.log --json
```

`PASS` 表示成对证据已核实，且已比对范围内未发现 P0/P1。`WARN` 需要补证或复核，`ROLLBACK_RECOMMENDED` 由负责人评估。用可重复的 `--require-command "display interface brief"` 声明每台设备需覆盖的命令。采集缺口仍需复核。报告包含设备代号、接口和下一跳等信息，请保存到获准位置，`-o` 使用新文件。退出码 0、1、2、3 分别表示已比对项通过、输入或 I/O 错误、待核或参数错误、可核实比对中的 P0。正式放行和回退由授权人员决定。

---

## 支持自动解析比对的华为 `display` 维度

1. **接口状态**：`display interface brief` / `display ip interface brief`（秒级捕获 `UP -> DOWN` 与丢失接口）；
2. **三层路由表**：`display ip routing-table`（检测路由条目丢失、新增与下一跳漂移）；
3. **动态路由邻居**：`display ospf peer brief` / `display bgp peer`（检测 `Full` / `Established` 邻居掉线或前缀锐减）；
4. **链路聚合**：`display eth-trunk`（检测聚合组降级及成员口 `Up -> Down`）；
5. **高可用状态**：`display vrrp brief` / `display hrp state` / `display m-lag`（检测主备倒换异常或双活失联）；
6. **二层与终端规模**：`display stp brief`（`FORWARDING -> DISCARDING`）、`display arp` 与 `display mac-address` 条目数波动告警。
