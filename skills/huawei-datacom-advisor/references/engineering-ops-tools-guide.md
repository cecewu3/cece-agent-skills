# 堆叠、接口拆分、AC-AP、版本、排障、小脚本与图库实操指南

本手册覆盖 **B 组工程硬约束工具（堆叠、接口拆分、AC-AP 配套、推荐版本）** 与 **C 组（故障启示录、脚本制作工具、产品图库）** 的实地验证操作规范。

---

## 1. 交换机堆叠助手（`virtual` — iStack / CSS）

- **直达 URL**：`https://info.support.huawei.com/info-finder/vue/tool/zh/enterprise/virtual`（免登）
- **实测 8 级动态级联下拉顺序**（选完上一项后，下一项动态出现）：
  1. **`堆叠`**：6 大枚举值 — `S系列交换机iStack`、`S系列交换机CSS`、`华为坤灵系列交换机iStack`、`华为坤灵系列交换机CSS`、`智选系列交换机iStack`、`智选系列交换机CSS`；
  2. **`交换机系列`**：如 `S300` / `S500` / `S2700` / `S3700` / `S5700` / `S6700` / `S600-E`（CSS 对应 `S7700` / `S9700` / `S12700` / `S12700E` 等框式系列）；
  3. **`交换机子系列`**：如 `S5735-L` / `S5755-H`；
  4. **`交换机型号`**：精确具体款型，如 `S5735-L24T4X-A`；
  5. **`软件版本`**：如 `V200R022C10` / `V200R024C00`；
  6. **`堆叠方式`**：如 `业务口堆叠` / `专用堆叠卡堆叠`（CSS 对应 `主控板集群卡` / `业务口集群`）；
  7. **`堆叠线缆`**：如 `1m、3m SFP+高速电缆`、`3m、10m AOC光线缆`、`10GE SFP+光模块和光纤`、`0.5m、1.5m SFP+专用堆叠电缆`、`Category 5及以上标准网线`；
  8. **`可与之堆叠的交换机型号`**：用于验证**同型号或跨型号混堆兼容性**（列表内仅展示官方允许混堆的款型）。
- **结果读取与导出要点**：
  - 选完第 8 项后，结果渲染在页面下方的**内嵌 `iframe`**（如 `.../virtual/iframe/.../S5735_L_stack_result.html`）内，务必用 `page.snapshot({ scope: "subtree", root: "@<iframeRef>" })` 读取。
  - `STEP1：软件配置`、`STEP2：堆叠连线`、`STEP3：查看堆叠状态`、`STEP4：管理维护` **默认处于折叠状态**，必须先点击 iframe 顶部的 **`全部展开`** 再提取完整内容。
  - 顶部同时提供官方 **PDF `下载`** 链接（`..._stack_result.pdf`），可直接下载保存作为交付附件。
- **典型工程约束核查项**（务必写入报告）：混堆边界（如实测 `S5735-L` 不支持与 `S5735S-L` 混堆）、Combo 口禁作堆叠口、单设备逻辑堆叠口/物理成员口上限、NCE-Campus 纳管上限（如最多 4 台 vs 传统 2–9 台）。

---

## 2. CloudEngine 接口拆分查询（`interface_split_tool`）

- **直达 URL**：`https://info.support.huawei.com/datacommunication_tool/interface_split_tool/cn/index.html`（免登；旧链接 `.../network/ptmngsys/Web/interface_split_tool/cn/index.html` 自动重定向至此）
- **适用范围**：专用于 **CloudEngine (CE) 数据中心交换机**（园区 S 系列不在此工具内）。
- **实操步骤**：
  1. 点击 `产品：` 输入框（placeholder `请直接输入或点击进行筛选`），用 **`keyboard.type("<CE型号>")`**（如 `CE6865`）。
  2. 从下拉候选（格式 `CE6800 > CE6865-48S8CQ-EI`）中点击目标款型；选中后默认接口（如 `100GE`）的拆分信息即自动加载。
  3. 若需查其他接口速率，再点击 `接口：` 切换。
- **必提 5 项官方真值**：
  - **`拆分接口`** & **`拆分类型`**（如 `100GE` → `4*25GE`）；
  - **`动态拆分`**（是否免重启生效，及**单端口例外**——例如实测 `CE6865-48S8CQ-EI` 仅 `100GE1/0/3` 不支持动态拆分！）；
  - **`注意事项`**（如端口拆分与 IOAM 互斥、插 40GE 介质自适应为 `4*10GE`）；
  - **`连接线缆`** 参考指引；
  - **`拆分命令`**（如 `port split dimension interface ... split-type ...` + `commit`，并强提示「拆分或取消拆分后原接口模式下配置丢失」）。

---

## 3. AC-AP 配套关系查询（`ac-ap-mapping`）

- **直达 URL**：`https://info.support.huawei.com/info-finder/tool/zh/enterprise/ac-ap-mapping`（免登）
- **双向查询模式**：
  - **`通过AC查询AP`**（默认）：AC 范围覆盖独立 WLAN AC、Leader AP、支持随板 AC 的盒式/框式交换机与 AR 路由器。
    1. 点击 `AC产品型号：` 输入框，必须使用 **`keyboard.type("<型号>")`**（如 `AC6508` / `AirEngine 9700-M1` / `S5735`），点击完整路径下拉项（如 `无线局域网>AC>AC6000>AC6508`）。
    2. 点击 `AC版本：` 选择具体软件版本（如 `V200R026C00`）。
    3. **关键门禁**：此时下方会提示 **`请先选择FIT AP款型&版本`**，必须再勾选目标 AP 族（如 `AirEngine 5700`、`AirEngine 6700` 或 `全部FIT AP款型&版本`）才会渲染配套矩阵！
  - **`通过AP查询AC`**：点击顶部第二个 Tab，输入 AP 型号反查所有兼容的 AC 款型及最低/配套版本。
- **导出与专项提示**：页面提供 **`导出数据`**（Excel）；若遇「老 AC 管理新型号 AP」场景，同步查阅页面内置快捷链接「低版本的 WAC 如何管理高版本新增 AP？」。

---

## 4. 产品推荐版本查询（`recommeded-product-version`）

- **直达 URL**：`https://info.support.huawei.com/info-finder/tool/zh/enterprise/recommeded-product-version`
  - **注意**：官方路径拼写确为 **`recommeded`**（少一个 `n`），切勿自行改为 `recommended` 导致 404！
- **权限与操作**：
  1. 属于 `publishLevel=4` 锁定工具，未登录直访必跳转 `uniportal.huawei.com` 登录页。
  2. 立即 `await task.handOff()` 请用户登录有权限的 Uniportal 账号。
  3. 登录后选择产品系列/型号，记录官方**推荐主版本（Recommended Version）**、**推荐补丁（SPH/HP）**及**适用场景说明**。
  4. **严禁幻觉**：若用户无 `lvl=4` 账号或无法登录，严禁依据训练记忆推荐某个 VRP/云杉版本号，必须标注 `[待人工核对]` 并指引用户联系华为渠道/400 或登录 Info-Finder 复核。

---

## 5. 数据通信产品故障启示录（Step-by-Step 排障）

- **真实访问路径**：
  1. **官方互动排障向导（需登录）**：打开 O3 工具市场 `https://cn.o3community.huawei.com/cn/zh/tool/1774636779194290177` → `handOff()` 登录 Uniportal → 切换 **`华为产品工具专区`** → 搜索/打开「数据通信产品故障启示录」→ 按产品线（园区交换机 / CE 数据中心交换机 / WLAN / AR / NE / 防火墙）与故障现象沿决策树逐步核查。
  2. **免登辅助定位底座（无需等待登录即可先查）**：
     - 已有告警码/告警名 → 直访 Info-Finder **`告警查询`** (`.../tool/zh/enterprise/alarms`) 查触发原因与处理步骤；
     - 从获准使用的脱敏日志中提取通用事件名或日志编号，再用 Info-Finder **日志查询**核对；查询参数使用通用关键词。
     - 需确认诊断命令（如 `display transceiver verbose`、`display stack`、`display mlag`） → 直访 Info-Finder **`命令查询`** (`.../tool/zh/enterprise/commands`)；
     - 需查阅系列维护宝典 → 访问 Info-Finder 首页「常用链接 → 维护宝典」（`https://support.huawei.com/enterprise/zh/bulletins-service/ENEWS2000007632`，若遇 `support.huawei.com` 安全验证则 `handOff()`）。
- **过时路径警告**：互联网旧文流传的 `/network/ptmngsys/Web/tsrev_s/cn/index.html`、`tsrev_ce`、`tsrev_wlan` 等直链经实测均已返回 **404 页面不存在**，切勿直接跳转。

---

## 6. 脚本制作工具（单功能配置片段）

- **真实访问路径**：O3 工具市场 `https://cn.o3community.huawei.com/cn/zh/tool/1774636779194290177` → `handOff()` 登录 → 切换 **`华为产品工具专区`** 打开「脚本制作工具」（或右侧栏「智能助手 → 配置脚本生成」）。
- **适用边界与质检闭环**：
  - 仅用于**单功能/单设备小脚本片段**（如单机 SSH 加固、VLAN/Eth-Trunk/OSPF/ACL 片段或批量接入端口小脚本）。
  - 用 Info-Finder **命令查询**按目标型号和系统版本核验语法。向用户交付片段草案、适用版本及待确认参数；真实地址由项目负责人在授权范围内补齐，凭据由管理员在自己的凭据管理流程中设置。下发设备属于单独变更。
  - 若用户需要完整项目 LLD / 全网拓扑 / 整套开局脚本或友商整机配置迁移，立即建议切换至对应的规划类 Skill 或 `huawei-config-translation`。

---

## 7. 数据通信产品产品图库（`product-image-gallery`）

- **直达 URL**：`https://info.support.huawei.com/info-finder/vue/tool/zh/enterprise/product-image-gallery`（免登）
- **实测能力与重大官方变更**：
  1. 页面顶部已明确发布 **`VSS图标不再维护与下线公告`** — 华为官方已停止维护并下线传统 Visio `.vss` 模具文件，回答用户索要 Visio 图标时必须主动告知该变更！
  2. 当前可用官方替代产出：
     - 顶部 **`下载网元图标`**（通用拓扑网元图标包）；
     - 搜索具体型号后，每张卡片支持 **`下载 PNG`**（高清面板/外观图）与 **`查看3D`**（跳转 3D 互动模型）。
     - 若用户需要带 Eth-Trunk / VLANIF / IP 标签的完整工程 `.vsdx` 拓扑图，可结合对应规划 Skill（如 `huawei-campus-network-planning` / `huawei-dcn-network-planning`）由 eN Master 自动生成。
