# 华为 Info-Finder 与 O3 产品工具专区浏览器自动化避坑指南（实测记录）

以下全部记录均来自 `ego-browser` 实地操作华为 O3 社区与 `info.support.huawei.com` 系列微工具时捕获的真实 DOM 陷阱与稳定解法。

---

## 1. 会话与标签页生命周期规范

1. **独占 `taskSpace`**：每次查询任务使用单个 `taskSpace("huawei-datacom-advisor-<topic>")`，在同一页签（`p1`）上通过 `goto()` 复用切换不同微工具，避免为每个小工具开启大量多余标签页。
2. **认证与安全校验一律 `handOff()`**：
   - 遇到 Uniportal 登录、短信验证、验证码、法律条款或客户数据声明，在官方页面交由用户本人处理。用户确认已完成后再继续。不要在聊天、脚本或报告中索取或保存凭据。
3. **下载持久化**：凡触发官方 PDF/Excel/PNG 下载（如堆叠助手 PDF、AC-AP `导出数据`、图库 PNG），必须在点击前 arm `page.waitForEvent("download", { timeout: 30_000 })`，并在**同一个 Node.js 脚本内**执行 `await download.saveAs("/absolute/path/...")`（临时下载目录会在单次脚本退出后清理）。
4. **收尾清理**：全部核查完成后，以单独脚本执行 `await task.finish({ keep: [] })` 关闭空间（仅当用户明确要求保留页面交互查看时才 `keep: ["p1"]`）。

---

## 2. 实测 10 大 DOM / UI 陷阱与精确解法

| # | 所属页面 / 工具 | 实测踩坑现象 | 根因与稳定解法 |
| --- | --- | --- | --- |
| 1 | **O3 工具市场 → 产品工具专区** | 游客打开市场后，点专区可能会跳转至 Uniportal | 公开项目可按工具目录使用其官方公开页面；受限页面由用户以本人的获准账号登录。 |
| 2 | **华为技术支持外链** | 部分链接显示安全验证页面 | 暂停并由用户在当前官方页面完成验证。无法核实的字段标注为「待人工核对」。 |
| 3 | **`交换机堆叠助手`** — 多级 Element Plus 下拉框嵌套 | 用 `div[contains(@class,"el-select")]` 按序号定位会误点内部 `el-select__wrapper` 导致错位或零尺寸超时 | 精确按表单项定位：`xpath=(//form//div[contains(@class,"el-form-item")])[N]//div[contains(@class,"el-select__wrapper")][1]` |
| 4 | **`交换机堆叠助手`** — 多个已挂载 Popper 串选项 | Element Plus 历史打开的 `.el-select__popper` 仍驻留在 DOM 中，取全局 `.el-select-dropdown__item` 会选到上一个字段的选项 | **黄金解法（`aria-controls` 绑定）**：从当前 `el-form-item` 内的 `[role="combobox"]` 读取 `aria-controls` 属性值 `listId`，只在 `document.getElementById(listId)` 内查找并点击 `[role="option"]` |
| 5 | **`交换机堆叠助手`** — 结果读不到或只看到标题 | `document.body.innerText` 看不到堆叠连线与配置步骤；展开前 `STEP1–4` 全是空壳 | 1）结果渲染在下方**内嵌 `iframe`**（如 `S5735_L_stack_result.html`）内，必须用 `page.snapshot({ scope: "subtree", root: "@<iframeRef>" })` 读取；<br>2）进入 iframe 后先点 **`全部展开`**（`loc=role:link[name="全部展开"]`），或直接抓取 **`下载`** 的官方 PDF |
| 6 | **`AC-AP配套关系查询` / `接口拆分查询` / `命令查询`**（JSP + jQuery 页面） | 用 `page.fill()` 填入型号后下拉候选列表完全不弹出；或者按短型号名（如 `AC6508`）精确点击找不到元素 | 1）点击输入框后改用 **`page.keyboard.type("AC6508")`** 触发 `keyup` 检索；<br>2）候选文本为完整分类路径（如 `无线局域网>AC>AC6000>AC6508` 或 `CE6800 > CE6865-48S8CQ-EI`），点击时按完整路径或子串匹配 |
| 7 | **`AC-AP配套关系查询`** — 选完 AC 与版本后无表格 | 选完 `AC产品型号` 和 `AC版本` 后页面不显示结果，仅显示 `请先选择FIT AP款型&版本。` | 必须再点击/勾选下方 `FIT AP款型&版本筛选` 中的 AP 族（如 `AirEngine 5700` 或 `全部FIT AP款型&版本`）才会渲染配套矩阵与激活 **`导出数据`** |
| 8 | **`规格查询` (`speccenter/query`)** — 输入框找不到 & 候选在页尾 | 1）`input[placeholder*="直接输入"]` 匹配 0 个元素；<br>2）键入型号后下拉项未出现在表单附近；<br>3）选中后表格异步加载耗时 >2.5s | 1）该控件是 Ant Design Vue `comboboxgrouping`，占位符在同级 `span` 中，直接点击快照里的 `comboboxgrouping` ref 再 `keyboard.type()`；<br>2）下拉弹层挂载在 `<body>` 末尾，按完整路径文本点击（如 `text="交换机>园区交换机>S5700>S5735-L>CloudEngine S5735-L24T4X-A"`）；<br>3）选中后用 `waitForFunction` 等待表格行出现再提取 |
| 9 | **`硬件中心` (`hardwarecenter`)** — `部件筛选` 报错 `element is disabled` | 刚进页面直接点击 `部件筛选` 下拉框会超时报错 `element is disabled` | `部件筛选` 只有在**先输入 `关键词` 回车**或**先选择 `产品筛选`**之后才会解除禁用 |
| 10 | **`推荐版本查询` URL 拼写陷阱 & `PoE功率计算` 读数陷阱** | 1）手写 `recommended-product-version` 会 404；<br>2）`PoE功率计算` 表格用 `innerText` 读不出用户输入值（`<input>` 值不在 `innerText`） | 1）华为官方路径固定少一个 `n`：**`recommeded-product-version`**；<br>2）`PoE` 表格输出栏（`802.3at模式` / `802.3bt模式` 及总功率）为普通文本节点可直接读 `innerText`，填完 `PD数量` 后按 `Tab` 触发实时重算 |

---

## 3. 通用 Element Plus `aria-controls` 选下拉参考代码

在 `交换机堆叠助手`、`PoE功率计算` 等基于 Vue 3 + Element Plus 的 Info-Finder 工具中，推荐复用以下精准选单模式（杜绝串选项）：

```js
// 在 page.evaluate 中通过 combobox 的 aria-controls 精确命中专属下拉弹层
async function pickElSelectByLabel(page, labelText, preferText) {
  const itemIdx = await page.evaluate((lbl) => {
    const items = [...document.querySelectorAll("form .el-form-item")];
    return items.findIndex((it) => it.querySelector("label")?.textContent?.trim().includes(lbl)) + 1;
  }, labelText);
  if (itemIdx <= 0) throw new Error(`Field not found: ${labelText}`);

  await page.click(
    `xpath=(//form//div[contains(@class,"el-form-item")])[${itemIdx}]//div[contains(@class,"el-select__wrapper")][1]`,
    { label: `open ${labelText}` },
  );
  await page.waitForTimeout(700);

  return page.evaluate(({ idx, prefer }) => {
    const item = document.querySelectorAll("form .el-form-item")[idx - 1];
    const listId = item.querySelector('[role="combobox"]')?.getAttribute("aria-controls");
    const ul = listId ? document.getElementById(listId) : null;
    const opts = ul ? [...ul.querySelectorAll('[role="option"]')].map((e) => e.textContent?.trim()).filter(Boolean) : [];
    const chosen = (prefer && opts.find((o) => o.includes(prefer))) || opts[0];
    if (chosen && ul) {
      [...ul.querySelectorAll('[role="option"]')].find((e) => e.textContent?.trim() === chosen)?.click();
    }
    return { count: opts.length, chosen };
  }, { idx: itemIdx, prefer: preferText });
}
```
