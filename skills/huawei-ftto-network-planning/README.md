# 华为全光园区网络规划

[技能指令](SKILL.md) · [来源与改编说明](UPSTREAM.md)

## 介绍

为 FTTO / POL 全光园区整理高层设计（HLD）概算或低层设计（LLD）交付参数。华为 O3 的「FTTO Planner@eN Master」可使用 CAD/PDF 图纸或无图纸场景规划 OLT、分光器和 ONU，生成设备清单、楼层图、台账及配置草稿。光链路余量需另行核算。

### 包内文件

```
huawei-ftto-network-planning/
├── README.md
├── SKILL.md
├── UPSTREAM.md
├── LICENSE
├── assets/project-intake-template.md
├── scripts/check_env.py
└── references/
    ├── hld-lld-workflow-and-fields.md
    ├── browser-automation-pitfalls.md
    └── post-export-deliverables.md
```

## 如何使用

首次用本地工具或切换环境时，在技能目录运行 `python3 scripts/check_env.py --offline`。纯问答可跳过。没有终端或 Python 时标明未检测，先做人工复核。只有选用 Ego Lite 时才改用 `--skip-network` 检查版本。仅在获准检查华为站点连通性时才省略这两个参数。

### 安装与环境预检

保留整个技能目录及其相对路径，按客户端文档将其放入该客户端支持的技能目录。只做人工或对话式评审时，直接打开技能指令与需求表即可。

| 用途 | 运行条件 |
| --- | --- |
| 离线方案与参数复核 | 用户指定的资料、内置四轮访谈和字段表。可选用已有的 `grilling` 辅助访谈。 |
| 在线工作台 | 可访问 O3、Uniportal 和 FTTO Planner 工作台的浏览器，以及已开通「FTTO Planner@eN Master」（`GT202511100001`）的 Uniportal 账号。 |
| 自动化与本地校验 | 上游浏览器示例采用 `ego-browser`，可由人工或具备等价 iframe、下载能力的浏览器完成在线步骤。预检脚本及本地结构校验示例需要 Python 3.8+ 标准库。 |
| 导出件评审与归档 | Excel / WPS / LibreOffice 和支持相应图纸格式的 CAD/PDF 查看器。仅在目标工程使用时需要 Git LFS。 |

如需运行预检，在技能目录下执行（Windows 可将 `python3` 换为 `py`）。

```bash
python3 scripts/check_env.py --skip-network
python3 scripts/check_env.py --offline --check-drawing "building.dxf"
```

去掉 `--skip-network` 才会测试华为站点 HTTPS 连通性。脚本把找不到 `ego-browser` 报为失败，这项只影响相应自动化路径；访问权限需由本人在官方工作台确认。图纸预检可识别 DWG/DXF 版本并抽查 DXF 坐标；PDF 比例尺须人工核对。

### 开始规划

1. 点名 `huawei-ftto-network-planning`，给出行业、楼栋楼层、点位、光纤距离和所需成果。可先用[需求表](assets/project-intake-template.md)完成离线访谈。
2. 在线 HLD 或 LLD 需要 FTTO Planner 权限。由用户通过 O3 工具详情页进入，并在官方界面自行完成登录、验证、声明与权限申请。行业在创建项目后锁定，先核准行业与项目。上传图纸或台账须取得覆盖该平台、项目和文件的授权。添加协作者或创建 SCT 报价分别需要明确授权。
3. 核对两端光模块预算、连接器和熔接损耗，按[交付核对表](references/post-export-deliverables.md)检查导出件、OLT 名称与台账。配置草稿由工程师审阅，保存到用户指定的受限目录。

### 规划流程

四轮访谈依次确认行业与授权范围、图纸与建筑场景、PON 分光和链路预算、OLT/ONU/Wi-Fi/VLAN 与交付物，整理《FTTO 规划参数确认表》。用户核对后选择 HLD、LLD 或两者。

1. **HLD 规划概算**。有图纸时可选网络规划、光 AP 规划或信息点规划，核对房间识别、点位和比例尺。无图纸时用详配或简配概算，输入楼栋、楼层与房间规模。选择 OLT、分光器和 ONU 后对比投资，导出清单、报告或 CAD 平面图；价格未核实时标记待确认。
2. **LLD 交付配置**。依次完成楼栋、VLAN、OLT、Wi-Fi、工装台账、业务设计和报告管理。15 列台账可能含 ONU 序列号及房间位置；获准上传到指定项目后再导入。按范围导出开局脚本、业务脚本和 LLD 报告。
3. **工程复核**。校验 ZIP、Excel 和脚本清单，核对高分光比、长距及 Type B/C 方案的光链路余量。可参照 Optical Info-Finder 的 PON 链路预算器，用连接器、熔接、分光与光纤损耗计算，并复核至少 3 dB 的设计余量。

### 交付与常见问题

- 项目创建后行业锁定。切换已有 HLD 场景会清除已做的规划配置，先核实变更影响。获授权处理的 CAD 应每栋一份，确认版本、坐标、外部引用与比例尺。
- 工装台账的 OLT 名称、楼栋、楼层与房间须与项目一致，ONU 设备描述应使用 ASCII 字符。报告生成异常时先核对台账与业务设计是否完成。
- 交付前审核 OLT 草稿的 Telnet、管理源接口、空闲超时、默认口令和 SNMPv3 策略。已下发的配置再解锁可能破坏增量脚本索引。模块及台账字段见[HLD 与 LLD 规划参考](references/hld-lld-workflow-and-fields.md)。

常见弹窗、下载与工作台故障见[浏览器排障与 FAQ](references/browser-automation-pitfalls.md)。

## 使用案例

```text
使用 huawei-ftto-network-planning 做离线无图纸 HLD 需求梳理。
合成资料：一栋两层的培训楼，每层 4 间教室，每间暂按 1 个 ONU 估算，最长光纤 220 米。分光比、连接器数量及光模块预算未定。
输出点位数量表、候选分光方案和光功率核算所缺参数。核对共 8 个 ONU，并注明哪些假设会改变结果。本次在对话中交付。
```
