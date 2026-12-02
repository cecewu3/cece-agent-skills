# 华为数通 14 大高频官方工具全量目录与登录权限矩阵（实测核验）

此表按上游记录区分公开网页、注册/客户权限、渠道/工程师权限和 O3 专区。14 项中有的工具包含多个权限不同的子功能。以本次打开的官方页面为准，实际使用时记录核查日期和结果来源。

---

## 1. 权限分级说明（来自 Info-Finder `getInfoFinderToolsList` 实测元数据）

| `publishLevel` | 页面表现 | 访问要求 | 自动化策略 |
| --- | --- | --- | --- |
| **`1`（公开）** | 卡片无锁图标 | **完全免登**，直接打开即用 | 优先直达 `info.support.huawei.com` 对应 URL 实查 |
| **`2` / `3`（注册/客户）** | 卡片带锁图标 | 需登录普通/客户级 Huawei Uniportal 账号 | 直访将跳转 `uniportal.huawei.com`，必须 `await task.handOff()` 请用户登录 |
| **`4`（渠道/华为工程师）** | 卡片带锁图标（提示「仅面向华为工程师和渠道用户可见」） | 需具备渠道伙伴或华为工程师权限的 Uniportal 账号 | 先 `handOff()` 登录；若用户账号权限不足，启用下表降级核查方案并将缺失项标注 `[待人工核对]` |
| **O3 专区登录态** | O3 游客态提示「当前是游客模式，请登录查看更多信息」 | 需登录 O3 社区 Uniportal 账号 | 打开 O3 工具市场后 `handOff()` 登录再切 `华为产品工具专区` |

---

## 2. 14 大高频数通工具总览表

### A 组：规格与硬件查询组

| # | 工具名称 | 真实直达 URL / 官方入口 | 登录要求 | 必填输入 | 导出能力 | 未登录/受限降级方案 |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | **数据通信产品 Info-Finder**（总入口 + 8 大子工具） | 首页：`https://info.support.huawei.com/info-finder/vue/zh/enterprise/index`<br>全工具：`https://info.support.huawei.com/info-finder/vue/search-center/zh/enterprise/index#allTools`<br>子工具见第 3 节 | 主体 **免登** (`lvl=1`)；`生命周期查询` 需登 (`lvl=3`) | 产品型号 / 版本 / 关键词或 BOM | 命令/告警/日志/MIB 支持 **`导出数据`** | 生命周期 (`eox`) 须 `handOff()` 登录，严禁猜 EOM/EOS 日期 |
| 2 | **数据通信产品快速选型** | `https://info.support.huawei.com/info-finder/vue/intelligent-assistance/quick-selector/zh/index` | **需登录** (`lvl=4`，实测跳转 Uniportal) | 产品线、端口速率/数量、转发性能、PoE 等关键指标 | 选型清单导出（登录后） | 无 `lvl=4` 权限时，退回免登 `speccenter/query` + `hardwarecenter` 对 2–4 个候选型号逐一查实规格并人工比对 |
| 3 | **数据通信产品产品比较**（产品对比） | `https://info.support.huawei.com/info-finder/vue/tool/zh/enterprise/speccompare`（同 `speccenter` 内 `对比` Tab） | **需登录** (`lvl=4`，实测跳转 Uniportal) | 2 个及以上产品型号/部件与版本 | 差异对照表导出（登录后） | 无 `lvl=4` 权限时，分别在免登 `speccenter/query` 与 `hardwarecenter` 抓取各型号官方规格，由 Agent 整理并排对比表并注明来源 |
| 4 | **数据通信产品硬件配置** | `https://info.support.huawei.com/info-finder/vue/tool/zh/enterprise/hardware-configuration-tool` | **免登公开** (`lvl=1`) | 设备型号或 BOM 编码（框式设备另选板卡/电源/风扇） | 支持配置图 **`预览`**、**`下载`**，实时展示重量(kg)/最大功耗(W)/最大散热(BTU/h) | — |
| 5 | **光模块查询工具** | 主入口（免登）：Info-Finder **硬件中心** `https://info.support.huawei.com/info-finder/vue/tool/zh/enterprise/hardwarecenter`<br>多编码兼容校验：`https://info.support.huawei.com/info-finder/vue/tool/zh/enterprise/compatQuery` (`lvl=4`)<br>O3 专区：O3 → `华为产品工具专区` → 光模块查询工具 | 硬件中心 **免登** (`lvl=1`)；`compatQuery` / O3 专区 **需登录** | 光模块型号/BOM/速率/距离，或先选产品再按 `部件筛选` 过滤 | 页面提取规格/配套表；旧版 `support.huawei.com/onlinetoolsweb/lpcmmt/cn/index.html` 触发 WAF 安全验证（须 `handOff()`，优先用免登硬件中心） | 优先用免登 `hardwarecenter` 查 BOM/波长/收发光功率/配套单板；需核验跨版本多编码限制再切 `compatQuery` |

### B 组：工程硬约束与计算组

| # | 工具名称 | 真实直达 URL / 官方入口 | 登录要求 | 必填输入 | 导出能力 | 备注 |
| --- | --- | --- | --- | --- | --- | --- |
| 6 | **数据通信产品交换机堆叠助手** | `https://info.support.huawei.com/info-finder/vue/tool/zh/enterprise/virtual`（亦兼容 `#/tool/zh/enterprise/virtual`） | **免登公开** (`lvl=1`) | 堆叠大类（S/坤灵/智选 × iStack/CSS）→ 系列 → 子系列 → 型号 → 软件版本 → 堆叠方式 → 堆叠线缆 → 对端混堆型号 | 内嵌 `iframe` 顶部提供官方 **PDF `下载`**（含连线图与 STEP1–4 完整 CLI） | 结果在 `iframe` 内且默认折叠，务必点 **`全部展开`** |
| 7 | **数据通信产品接口拆分** | `https://info.support.huawei.com/datacommunication_tool/interface_split_tool/cn/index.html`（旧链接 `.../network/ptmngsys/Web/interface_split_tool/cn/index.html` 自动跳转至此） | **免登公开** (`lvl=1`) | CloudEngine (CE) 数据中心交换机型号 + 高速接口速率（如 `100GE` / `40GE` / `400GE`） | 页面直接提取拆分类型、动态拆分支持性、互斥限制与精确 CLI 命令 | 仅覆盖 CloudEngine 数据中心交换机 |
| 8 | **数据通信产品AC-AP配套关系查询** | `https://info.support.huawei.com/info-finder/tool/zh/enterprise/ac-ap-mapping` | **免登公开** (`lvl=1`) | `通过AC查询AP`：AC 型号 + AC 版本 + **FIT AP 款型勾选**；`通过AP查询AC`：AP 型号 | 页面底部提供 **`导出数据`**（Excel） | 勾选 AP 族前会提示「请先选择FIT AP款型&版本」 |
| 9 | **数据通信产品推荐版本查询** | `https://info.support.huawei.com/info-finder/tool/zh/enterprise/recommeded-product-version` *(注意官方 URL 拼写为 `recommeded`)* | **需登录** (`lvl=4`，实测跳转 Uniportal) | 产品系列 / 型号 | 官方推荐主版本与推荐补丁清单 | 无权限或未登录时 **严禁凭记忆猜测推荐版本**，须 `handOff()` 或标注 `[待人工核对]` |
| 10 | **数据通信产品PoE功耗计算** | `https://info.support.huawei.com/info-finder/vue/tool/zh/enterprise/PoE` | **免登公开** (`lvl=1`) | 网线类型（`Cat5E`/`Cat6`/`Cat6A`）、电源电压（`54V`/`48V`）、网线距离(m)、单 PD 最大功耗(W)、PD 数量（支持 `新增` 多行混合 PD） | 页面实时汇总 **`802.3at`** 与 **`802.3bt`** 双模式单口及总 PSE 功率(W) | 含 48V DC 压降风险提示 |
| 11 | **远端模块拉远距离计算工具** | `https://info.support.huawei.com/network/ptmngsys/Web/poe_length_cal/index.html?recrand=1657250165946&lang=zh` | **免登公开** (`lvl=1`) | 供电场景（`一级供电场景` vs `二级供电场景`）+ 远端负载（AP/远端模块）实际最大功耗(W) | 页面实时输出 `802.3at 30W` / `802.3bt 60W` / `90W` 下 6 类光电混合缆/网线最大长度(m) | 注意输入是 **PD 负载功耗**（如 25.5W），非 PSE 30W |

### C 组：排障、小脚本与图库组

| # | 工具名称 | 真实直达 URL / 官方入口 | 登录要求 | 必填输入 | 导出能力 | 备注 |
| --- | --- | --- | --- | --- | --- | --- |
| 12 | **数据通信产品故障启示录** | 主入口：O3 工具市场（`https://cn.o3community.huawei.com/cn/zh/tool/1774636779194290177`）→ 登录后 `华为产品工具专区` → 「数据通信产品故障启示录」<br>免登辅助：`告警查询` / `日志查询` / `命令查询`（Info-Finder）；维护宝典聚合 `https://support.huawei.com/enterprise/zh/bulletins-service/ENEWS2000007632` | O3 专区 **需登录**；Info-Finder 告警/日志/命令 **免登** | 产品线/型号 + 故障现象或告警/日志关键字 | Step-by-Step 排障检查表与收集项清单 | 历史静态路径 `/network/ptmngsys/Web/tsrev_s/cn/index.html` 等实测已 **404 下线**，勿硬编码旧路径 |
| 13 | **脚本制作工具** | O3 工具市场（`https://cn.o3community.huawei.com/cn/zh/tool/1774636779194290177`）→ 登录后 `华为产品工具专区` → 「脚本制作工具」（及右侧「智能助手 → 配置脚本生成」） | **需 O3 登录**（游客态被拦截提示登录） | 目标设备型号/软件版本 + 单功能场景（如 SSH/VLAN/ACL/STP/DHCP 片段）与规划参数 | 生成并导出单功能 CLI 配置片段（须再用 Info-Finder `命令查询` 复核版本语法） | 整网 LLD/脚本用规划类 Skill，整机友商翻译用 `huawei-config-translation` |
| 14 | **数据通信产品产品图库** | `https://info.support.huawei.com/info-finder/vue/tool/zh/enterprise/product-image-gallery` | **免登公开** (`lvl=1`) | 产品型号/BOM 或产品/部件筛选 | 单产品 **`下载 PNG`** / **`查看3D`**；顶部 **`下载网元图标`** | **实测重要公告**：顶部挂出 **`VSS图标不再维护与下线公告`**，传统 `.vss` 模具包已停止维护，请改用官方网元图标 / PNG 或 eN Master 导出的 `.vsdx` |

---

## 3. Info-Finder 8 大核心子工具直达 URL 速查

| 子模块 | 真实直达 URL | 登录要求 |
| --- | --- | --- |
| **规格查询** | `https://info.support.huawei.com/info-finder/vue/tool/zh/enterprise/speccenter/query` | `按产品/方案查规格` **免登** (`lvl=1`)；`按规格查产品` / `对比` Tab 需登 (`lvl=4`) |
| **硬件中心** | `https://info.support.huawei.com/info-finder/vue/tool/zh/enterprise/hardwarecenter` | **免登** (`lvl=1`) |
| **License 查询** | `https://info.support.huawei.com/info-finder/vue/tool/zh/enterprise/license-control-items/query` | **免登** (`lvl=1`) |
| **命令查询** | `https://info.support.huawei.com/info-finder/tool/zh/enterprise/commands` | **免登** (`lvl=1`) |
| **告警查询** | `https://info.support.huawei.com/info-finder/tool/zh/enterprise/alarms` | **免登** (`lvl=1`) |
| **日志查询** | `https://info.support.huawei.com/info-finder/tool/zh/enterprise/logs` | **免登** (`lvl=1`) |
| **MIB 查询** | `https://info.support.huawei.com/info-finder/tool/zh/enterprise/mib` | **免登** (`lvl=1`) |
| **生命周期查询 (EoX)** | `https://info.support.huawei.com/info-finder/tool/zh/enterprise/eom-eofs-and-eos-date` | **需登录** (`lvl=3`) |
| **部件兼容性查询（扩展）** | `https://info.support.huawei.com/info-finder/vue/tool/zh/enterprise/compatQuery` | **需登录** (`lvl=4`) |
| **3D 模型（扩展）** | `https://info.support.huawei.com/info-finder/vue/tool/zh/enterprise/web3d` | **免登** (`lvl=1`) |
