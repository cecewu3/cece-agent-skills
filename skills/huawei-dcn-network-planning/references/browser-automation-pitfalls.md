# O3 社区与 IP DCN规划设计@eN Master 浏览器自动化避坑指南（实测记录）

以下均为使用 `ego-browser` 实操华为 O3 社区与 `IP DCN规划设计@eN Master`（`GT2021113004`）全流程时验证过的真实页面陷阱、排障方法与官方 FAQ。

---

## 1. 入口路径与 SSO / SPA 白屏

- **务必从 O3 社区详情页进入，勿直连 `stm-cn` URL**：
  - 直接访问 `https://stm-cn.o3community.huawei.com/stmo3/tool/top?appId=GT2021113004...` 在 Cookie 过期或新会话下会直接被踢回 `uniportal.huawei.com`。
  - 推荐入口 URL：`https://cn.o3community.huawei.com/cn/zh/o3/detail?activeIndex=undefined&o3src=https%3A//stm-cn.o3community.huawei.com/stmo3/tool/tool-details-extranet-o3-sxz%3Fid%3DGT2021113004`（或从工具市场 `https://cn.o3community.huawei.com/cn/zh/tool/1774636779194290177` 搜索 `DCN` 点击卡片进入）。
- **SPA 长时间 `LOADING`**：
  - 使用 `waitForFunction` 等待 `document.body.innerText.trim()` 不等于 `"LOADING"` 且长度 `> 20`（建议超时 15–25s）；若仍卡住则 `page.reload({ timeout: 30_000 })` 一次即可恢复。
- **登录 / 2FA / 人机校验红线**：
  - 出现 `uniportal.huawei.com`（手机号短信登录 / 账密登录 / 滑块人机校验）时，立即调用 `await task.handOff()` 交由用户完成，绝不猜测密码或绕过校验。

---

## 2. 多层 iframe 结构

| 页面 | 外层 URL | 内层业务 iframe | 观察建议 |
| --- | --- | --- | --- |
| **工具市场** | `cn.o3community.huawei.com/cn/zh/tool/1774636779194290177` | `stm-cn.o3community.huawei.com/stmo3/tool/tool-market-sxz?...` | 搜索框：`css:input[placeholder="请输入关键字搜索"]` |
| **工具详情页** | `cn.o3community.huawei.com/cn/zh/o3/detail?...id%3DGT2021113004` | `stm-cn.o3community.huawei.com/stmo3/tool/tool-details-extranet-o3-sxz?id=GT2021113004` | 使用 `snapshot({ scope: "subtree", root: "@8" })`（以实际 iframe ref 为准） |
| **DCN 规划工作台** | `stm-cn.o3community.huawei.com/stmo3/tool/top?appId=GT2021113004...` | `stm-cn.o3community.huawei.com/ipdcn/ipdcnweb/?...` | 始终使用 `snapshot({ scope: "subtree", root: "@1" })` 过滤外层壳 |

---

## 3. 实测高频弹窗与控件陷阱

| 位置 | 实测陷阱现象 | 经验证的正确解法 |
| --- | --- | --- |
| **运行后出现安全规范弹窗** | 需当前账号持有人阅读和决定 | 将官方界面交给用户；待本人完成后继续规划。 |
| **新建项目与客户数据声明** | 类型选项需主动选择 | 先确认项目与数据范围。合成或完全匿名化资料可选 `否`；经客户授权录入真实资料时选 `是`。法律声明及数据安全规范由用户在官方界面自行阅读确认。 |
| **打开 `ipdcnweb` 后的左下角 `用户指南` 浮窗** | 外层 `stmo3/tool/top` 会自动展开半屏 `用户指南` 浮窗，**直接遮挡内层「新增华为设备」等弹窗底部的 `下一步` 按钮**，导致点击无效！ | 进入工作台后**第一步立即关闭 `用户指南` 浮窗右上角 `×`**（1458×1021 视口下约 `0.467*w, 0.515*h`），再开始 Stage 1 操作 |
| **1.3「新增华为设备」搜索与单选** | ① 对话框内 `设备类型` 下拉与 `设备型号` 输入框同级，模糊 XPath 会匹配 2 个 input 报错；② 点文字行无法选中设备 | ① 搜索框用精确索引：`xpath=(//div[@role="dialog"]//*[normalize-space(.)="设备型号"]/following-sibling::*//input)[1]`；② 单选用精确物料编码：`xpath=(//tr[td[3][normalize-space(.)="<物料编码>"]])[1]//td[1]` |
| **1.3.2「服务器管理」添加行与接口介质** | 默认接口类型为 `10GE 电口`，若接入 ToR 为 SFP+ 光口（如 `CE6881-48S6CQ-B`），会导致服务器连线介质不匹配 | 点操作列 `xpath=(//table//tbody//tr[1]//td[last()]//i)[1]` 新增行，并务必将 `接口类型` 改为与 ToR 匹配的介质（如 `10GE 光口` / `25GE 光口`） |
| **1.4「设备选型」默认型号错配与下拉定位** | ① 系统按 BOQ 列表顺序自动填充角色型号，实测曾把 `USG6680-AC` 错配给 `PE`、把带外管理 `CE5855` 错配给 `Aggr`/`Access`；② ElementPlus 下拉关闭后会残留隐藏 DOM，用 `[last()]` 易点到不可见节点报错 `zero-sized bounding box` | ① 逐行检查并重选 `PE`/`Aggr`/`Access`/`FW` 真实型号；② 点开下拉框后优先用 `loc=role:option[name="<型号>"]` 点击可见项；③ 遇 BOQ 数量超限提示框按需点 `是` 继续 |
| **3.1「IP规划」未点分配按钮** | 未点击 `分配详细网段` 直接点 `下一步` 会导致后续设备 IP/VLAN/网关为空 | 每次进入或修改资源池/VLAN 后，**必须点击 `loc=role:button[name="分配详细网段"]`**，确认下方 `网络资源详细需求` 表已生成后再点 `下一步` |
| **3.7「对接参数设计」SNMPv3 选项** | 交换机与防火墙各有一套 `SHA2-256` 单选按钮，裸 `text="SHA2-256"` 会因匹配 2 个元素报歧义错误 | 使用 `text="SHA2-256" >> nth=0`（交换机）与 `text="SHA2-256" >> nth=1`（防火墙）分别勾选 |
| **4.1「导出Excel LLD / Word LLD」下载超时** | 服务端生成双语 Excel LLD（`.zip`）与 Word LLD（`.docx`）实测耗时 **45–65 秒**，若 `waitForEvent("download")` 超时仅设 60s 会直接超时失败（文件稍后落盘到 `~/Downloads` 而脚本收不到） | 先在 `导出文件加密方式` 弹窗选 `简单模式`（或 `加密模式` + 8–40 位密码），再 arm **`page.waitForEvent("download", { timeout: 120_000 })`** 后点 `确认`，并在同一脚本内完成 `await download.saveAs("/abs/path/...")`；`导出Visio图` 为直接下载（无加密弹窗，通常 < 15s） |

---

## 4. 下载与会话收尾规范

- 详情页下载《IP DCN规划设计用户指南.docx》时，会先弹安全提示框「为了防止您的电脑被恶意文件感染...」，需先 arm `waitForEvent("download")` 再点弹窗内 `确定`。
- `ego-browser` 临时下载文件在单次 `nodejs` 脚本结束时即被销毁，务必在触发下载的同一脚本内调用 `download.saveAs("/absolute/path/...")`。
- 多任务并行时务必为每个会话命名独占的 `taskSpace`（如 `taskSpace("plan dcn-<project>")`），结束后用单独脚本执行 `await task.finish({ keep: [] })`（或按需保留工作台页签 `keep: ["p3"]`），避免干扰其他并行浏览器任务。

---

## 5. 华为官方 5 条 FAQ 与实测纠偏（来自《FAQ-IP DCN规划设计.docx》）

| # | 官方常见问题 | 官方回答与实测补充说明 |
| --- | --- | --- |
| 1 | **在哪里可以查看工具的指导书？** | 进入工具详情页 `工具介绍 → 指导手册`，可预览或下载《IP DCN规划设计用户指南.docx》（2026-05-06 最新版）；`相关文档` 中另附《相关资料-M LAG最佳实践》。 |
| 2 | **Visio 文件可以用哪些软件及版本打开？** | 官方兼容 **VisioView 插件、亿图（EdrawMax）、Visio 2013 / 2016 / 2019**；跨平台也可使用 draw.io 打开编辑。 |
| 3 | **设计完成后无法提交？** | 当前规划工具**不支持“提交”功能**，完成设计后直接在 Stage 4 导出全部交付件即可；如有流程诉求通过在线助手反馈。 |
| 4 | **为什么有的设备无法添加或识别？** | 可在 `新增华为设备` 中选择同系列且端口规格相近的备选型号，记录差异供复核。仍有疑问时，请用户通过 O3 工具详情页的官方支持入口查询。 |
| 5 | **规划完成如何导出 Word 版 LLD 文件？** | ⚠️ **旧版 FAQ 称“仅支持 Excel 版 LLD，Word 版本在规划中”，但实测线上版本已在 Stage 4.1 正式上线 `导出Word LLD` 按钮**，可直接导出 `<Project>_IP DCN解决方案_LLD_<Timestamp>.docx`！ |
