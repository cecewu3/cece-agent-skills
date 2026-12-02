# 华为割接方案与前后状态比对

[技能指令](SKILL.md) · [来源与改编说明](UPSTREAM.md)

## 介绍

用维护窗口、影响范围和回退条件起草割接方案，或用同一设备变更前后的 `display` 采集文件检查接口、路由、邻居、高可用状态及 ARP/MAC 数量。工具读取本地日志，报告中的等级用于工程复核。正式放行、回退、配置下发和重启由变更授权人员决定并操作。

## 如何使用

1. 点名 `huawei-cutover-and-diff`，说明要方案还是差异报告。做方案时给出设备角色、维护窗口、已知影响与可恢复基线；做比对时提供有权使用的脱敏 Pre/Post 本地副本、需要覆盖的设备及命令、计划内变化。无需提供登录凭据、客户原始配置或现场连接。
2. 目录模式要求双方文件名一一对应；单设备也可明确指定两份文件。输入按 UTF-8 保存，每段保留原始完整命令头，如 `display interface brief`，后接该命令的实际数据行。
3. 核对报告所列已比对命令和覆盖缺口，再结合窗口内业务验证、阈值与计划变更向授权负责人提交建议。未采集的命令无法从报告推断。只有聊天环境时，可将最少量的脱敏命令头和结果粘贴到对话，由人员按同一规则核对。

## 使用案例

```text
使用 huawei-cutover-and-diff 比较以下合成快照。训练设备只有 GE0/0/1，上联应一直为 up。
割接前：
display interface brief
GE0/0/1 up up
割接后：
display interface brief
GE0/0/1 down down
请列出接口差异、等级和需要谁进一步核对，只给离线建议。
```

预期结果是识别同一接口从 up/up 变为 down/down，报告 P0 和回退评估建议。换成只有命令头的割接后快照，应提示补采，不能据此判断接口已消失。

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

支持对比单个设备完整采集日志，或自动按设备文件名配对对比整个 `pre/` 与 `post/` 目录：

```bash
# 对比单台设备割接前后日志
python3 scripts/diff_cutover.py \
  --pre /path/to/SW-Core-pre.log \
  --post /path/to/SW-Core-post.log

# 批量对比整网目录并输出 Markdown 报告（自定义 ARP/MAC 掉量告警阈值为 10%）
python3 scripts/diff_cutover.py \
  --pre /path/to/pre_logs/ \
  --post /path/to/post_logs/ \
  --arp-drop-pct 10 \
  --mac-drop-pct 10 \
  -o cutover_diff_report.md

# 输出 JSON 供二次集成
python3 scripts/diff_cutover.py \
  --pre pre.log --post post.log --json
```

结果中 `PASS` 仅表示已解析的成对证据未发现 P0/P1；`WARN` 表示暂停复核（含证据缺口）；`ROLLBACK_RECOMMENDED` 表示请负责人评估回退。用可重复的 `--require-command "display interface brief"` 声明每台设备均需覆盖的完整命令。所需命令在两边都缺失、命令缺在一侧、两侧均无可解析数据、同名设备日志未配对时均不能取得 PASS。报告包含设备名、接口、下一跳等信息，请保存至获准的位置，`-o` 使用尚不存在的新文件。退出码 0 为已比对范围内未见异常，1 为输入/输出错误，2 为 WARN 或命令行参数错误，3 为存在 P0。退出码不能用作生产放行或触发自动回退的信号。

---

## 支持自动解析比对的华为 `display` 维度

1. **接口状态**：`display interface brief` / `display ip interface brief`（秒级捕获 `UP -> DOWN` 与丢失接口）；
2. **三层路由表**：`display ip routing-table`（检测路由条目丢失、新增与下一跳漂移）；
3. **动态路由邻居**：`display ospf peer brief` / `display bgp peer`（检测 `Full` / `Established` 邻居掉线或前缀锐减）；
4. **链路聚合**：`display eth-trunk`（检测聚合组降级及成员口 `Up -> Down`）；
5. **高可用状态**：`display vrrp brief` / `display hrp state` / `display m-lag`（检测主备倒换异常或双活失联）；
6. **二层与终端规模**：`display stp brief`（`FORWARDING -> DISCARDING`）、`display arp` 与 `display mac-address` 条目数波动告警。
