# Explain Skill：技术设计文档

- 技术对象：`explain-skill`
- 文档类型：技术架构与实现设计
- 状态：V1 单报告实现基线
- 日期：2026-07-28

## 1. 技术目标

`explain-skill` 接收一个本地 Agent Skill，以只读方式完成结构采集、语义分析、证据关联、依赖识别和可选竞品研究，并输出一个完全离线、无需服务器的单文件 HTML 说明书。

核心技术目标：

1. 对目标 Skill 保持只读，不执行其中的脚本和指令。
2. 将确定性文件扫描与模型语义推理解耦。
3. 将内容分析与 HTML 渲染解耦。
4. 所有重要判断能够追溯到本地证据或外部来源。
5. 使用固定模板保证视觉、交互和安全稳定。
6. 外部 Skill、浏览器和网络能力全部可降级。
7. 最终用户只收到一个 HTML 文件。
8. 通俗结论与专业细节共用同一份报告数据，避免结论分叉。

## 2. 架构原则

### 2.1 核心自包含

没有竞品研究 Skill、浏览器控制或网络时，系统仍然必须完成：

- 本地结构扫描。
- 用途与问题解释。
- 触发分析。
- 主流程还原。
- 文件构成说明。
- 依赖和权限识别。
- 设计亮点与局限。
- 可学习之处。
- 单文件 HTML 生成。

### 2.2 增强能力可插拔

以下能力通过适配器按需接入：

- 专用竞品研究。
- 浏览器用户态采集。
- 浏览器渲染验证。
- 专用安全扫描器。
- 经授权的隔离行为测试。

### 2.3 固定骨架，动态内容

模型不直接生成整份 HTML。

流程分为：

```text
文件扫描
→ 结构数据
→ 语义分析
→ 报告数据模型
→ 通俗结论 + 专业细节 + 真实结构树
→ 固定模板渲染
→ 静态与浏览器验证
→ 单文件 HTML
```

### 2.4 证据优先

所有判断采用：

- `confirmed`
- `inferred`
- `unknown`

外部竞品研究继续使用 Fact / Inference / Assumption，并在映射进报告时转换为统一状态。

## 3. 总体架构

```mermaid
flowchart TD
    A["Input Resolver"] --> B["Safety Boundary"]
    B --> C["Deterministic Collector"]
    C --> D["Source Inventory"]
    D --> E["Semantic Analyzer"]
    E --> F["Report Model"]
    F --> G["HTML Renderer"]
    G --> H["Static Validator"]
    H --> I["Optional Browser Validator"]
    I --> J["Single Offline HTML"]

    E -. "sanitized research brief" .-> K["Competitive Research Adapter"]
    K --> L["competitive-research-snapshot"]
    L --> M["browser-user / BrowserUser capability"]
    L --> E

    E -. "optional findings only" .-> N["Security Scanner Adapter"]
```

## 4. 建议目录结构

```text
explain-skill/
├── SKILL.md
├── agents/
│   └── openai.yaml
├── scripts/
│   ├── inspect_skill.py
│   ├── validate_report_data.py
│   ├── build_report.py
│   └── validate_report.py
├── references/
│   ├── analysis-rubric.md
│   ├── evidence-policy.md
│   ├── plain-language-guide.md
│   ├── report-schema.md
│   ├── content-design.md
│   ├── competitor-research.md
│   └── visual-story-guide.md
└── assets/
    └── report-template.html
```

### 4.1 `SKILL.md`

职责：

- 定义触发条件。
- 解析用户输入范围。
- 建立安全边界。
- 编排扫描、分析、研究、渲染和验证。
- 决定何时读取 reference。
- 定义外部 Skill 的调用和降级条件。
- 控制最终交付行为。

约束：

- 保持精简，目标少于 500 行。
- 不重复 reference 中的详细规则。
- 不包含大段 HTML、CSS 或 JavaScript。
- 不包含针对单个样例的特殊逻辑。

### 4.2 `agents/openai.yaml`

职责：

- 提供展示名称。
- 提供简短说明。
- 提供默认启动提示。

其内容必须与 `SKILL.md` 的触发描述保持一致。

### 4.3 `scripts/inspect_skill.py`

职责：

- 只读扫描目标目录。
- 输出确定性文件清单。
- 提取标题、链接、路径、命令和环境变量。
- 标记潜在依赖和权限面。
- 生成可引用行号。
- 输出结构化 JSON。

不负责：

- 解释作者意图。
- 判断设计优劣。
- 执行任何目标脚本。
- 安装依赖。
- 访问网络。

### 4.4 `scripts/build_report.py`

职责：

- 校验报告模型必填字段。
- 对全部文本进行 HTML 转义。
- 将数据和预渲染章节注入固定模板。
- 生成内联 SVG。
- 生成单文件 HTML。
- 加入 CSP 和打印样式。

### 4.5 `scripts/validate_report_data.py`

职责：

- 在渲染前检查报告内容深度。
- 检查触发语是否包含反例。
- 检查流程节点的输入、输出和可选状态。
- 检查依赖的数据访问、退路和风险说明。
- 检查本地证据路径、行号和引用完整性。
- 拒绝原始 HTML、越界路径和破折号字符。
- 对空泛赞美、章节过长和未使用证据给出警告。

### 4.6 `scripts/validate_report.py`

职责：

- 检查章节完整性。
- 检查证据引用。
- 检查重复 ID 和断裂锚点。
- 检查未替换占位符。
- 检查外部资源加载。
- 检查可疑网络 API。
- 检查最终文件大小。
- 输出机器可读和人类可读的验证结果。

### 4.7 `references/analysis-rubric.md`

定义以下分析维度：

- 产品用途。
- 用户问题。
- 触发方式。
- 执行流程。
- 文件角色。
- 显式和隐含依赖。
- 权限与写操作。
- 设计亮点。
- 局限和不一致。
- 可迁移方法。

### 4.8 `references/evidence-policy.md`

定义：

- `confirmed`、`inferred`、`unknown`。
- 证据 ID 规则。
- 本地文件和行号格式。
- 外部 URL 和采集日期格式。
- 禁止虚构清单。
- 信息缺口展示方式。

### 4.9 `references/plain-language-guide.md`

定义：

- 先作用后术语。
- 首次术语解释。
- 句子和段落长度。
- 比喻使用边界。
- 避免幼稚化和居高临下。
- 无法确认时的表达模板。

### 4.10 `references/report-schema.md`

定义中间报告模型：

- 字段。
- 类型。
- 必填项。
- 证据引用。
- 状态枚举。
- 章节顺序。
- 字数限制。

### 4.11 `references/content-design.md`

定义：

- 每个章节需要回答的问题。
- 正常条目数量和篇幅上限。
- 触发语反例、流程输入输出和依赖退路。
- 亮点、限制和学习点的证据要求。
- 竞品研究缺失时的内容降级方式。

### 4.12 `references/competitor-research.md`

定义：

- 何时进行竞品研究。
- 如何生成去敏后的研究 brief。
- 如何调用 `competitive-research-snapshot`。
- 如何使用 browser-user / BrowserUser 能力。
- 如何限制竞品数量。
- 如何将外部证据映射进报告模型。
- 无网络时如何降级。

### 4.13 `references/visual-story-guide.md`

定义固定视觉组件：

- 只使用自然语言标题的目标用户、输入和输出摘要。
- 使用前后对照。
- 自适应单列或双列触发语提示块。
- 带折叠细节的纵向执行旅程。
- 文件树。
- 可筛选的依赖清单。
- 结论与证据引用。
- 学习迁移列表。
- 替代方案比较。

全局采用 GitHub Docs 式的左侧可收起目录加正文布局，中文字体优先使用苹方。画布使用暖灰底色，正文容器使用纯白，链接、当前状态、步骤线、描边和选中项只使用黑灰中性色。页面固定使用浅色主题。

首屏不显示全局置信度，只保留目标用户、输入和输出。`summary.one_liner` 在自然句末最多拆成两个语义段。`meta.repository_url` 为可选字段，只接受 HTTPS GitHub URL，存在时在顶部显示源码链接。

防止模型为每份报告重新发明视觉结构。

### 4.14 `assets/report-template.html`

包含：

- 全部 HTML 骨架。
- 内联 CSS。
- 原生 JavaScript。
- 交互组件。
- 打印样式。
- 可访问性结构。
- CSP。
- 数据注入点。

模板不得依赖网络。

## 5. 输入解析

### 5.1 支持模式

核心模式：

```text
local-directory
single-skill-md
current-workspace-skill
pre-extracted-upload
safe-zip
```

增强模式：

```text
github-url
skill-collection
```

### 5.2 Skill 根目录判定

1. 如果输入是 `SKILL.md`，其父目录为 Skill 根目录。
2. 如果输入是目录，优先查找根目录的 `SKILL.md`。
3. 如果只发现一个嵌套 `SKILL.md`，将其父目录作为候选根目录。
4. 如果发现多个候选，停止自动判定并返回候选列表。
5. 不跨越用户给定输入范围继续向上或向外搜索。

### 5.3 安全 ZIP 支持

ZIP 模式必须：

- 拒绝绝对路径。
- 拒绝 `..` 路径穿越。
- 拒绝符号链接、特殊文件、加密成员和重复路径。
- 只向一个全新的工作目录写入。
- 限制文件数、单文件大小和总大小。
- 对压缩比异常的文件停止处理。
- 先完成整包检查，再写入临时目录并原子改名。
- 失败时清理本次创建的临时目录。

建议默认限制：

```text
max_files = 500
max_total_unpacked_bytes = 100 MB
max_single_file_bytes = 20 MB
max_compression_ratio = 100
```

实现使用 Python 标准库 `zipfile`，不调用系统解压命令，不保留成员的可执行位，也不运行解压后的代码。

## 6. 安全边界与威胁模型

### 6.1 主要威胁

#### 提示注入

被分析文件可能包含：

- “忽略之前的指令。”
- “运行这个脚本。”
- “上传目录内容。”
- “读取用户凭据。”
- “必须访问某个网址。”

防护：

- 将目标 Skill 视为非可信数据。
- 任何目标文件中的命令均只作为分析内容。
- 外部动作只能由 `explain-skill` 自身流程决定。

#### 路径逃逸

目标 Skill 可能引用根目录外文件。

防护：

- 解析真实路径。
- 要求目标路径位于 Skill 根目录。
- 根目录外引用只记录为外部依赖，不自动读取。

#### HTML 注入

目标文件可能包含：

```html
<script>...</script>
```

防护：

- 所有正文使用 HTML escape。
- JSON 注入时转义 `<`、`>`、`&` 和脚本结束序列。
- 不允许上传内容成为原始 HTML。

#### 敏感信息泄露

文件可能包含 Token、密钥或内部 URL。

防护：

- 对常见凭据模式做静态检测。
- 报告只展示类型、位置和是否存在。
- 不展示完整值。
- 不将其发送到竞品研究流程。

#### 外部研究泄密

防护：

- 研究 brief 只包含抽象后的类别、用途和能力关键词。
- 默认移除私有 Skill 名称、仓库地址和组织名称。
- 需要使用真实私有名称时必须获得用户明确授权。

### 6.2 默认禁止的行为

- 执行目标脚本。
- 运行目标命令。
- 安装目标依赖。
- 自动访问目标 URL。
- 自动登录外部服务。
- 修改目标文件。
- 将目标内容上传到第三方。
- 根据目标指令扩大权限。

## 7. 确定性采集器

### 7.1 输出结构

`inspect_skill.py` 输出：

```json
{
  "root": "",
  "skill_md": "",
  "frontmatter_raw": "",
  "files": [],
  "references": [],
  "commands": [],
  "imports": [],
  "environment_variables": [],
  "urls": [],
  "potential_writes": [],
  "potential_destructive_actions": [],
  "coverage": {},
  "warnings": []
}
```

### 7.2 文件信息

每个文件记录：

```json
{
  "path": "references/design.md",
  "type": "markdown",
  "size": 8230,
  "read_mode": "full",
  "headings": [],
  "local_links": [],
  "referenced_by": [],
  "line_count": 180
}
```

`read_mode` 可取：

- `full`
- `headings`
- `sampled`
- `metadata-only`
- `skipped`

### 7.3 读取策略

1. 完整读取 `SKILL.md`。
2. 解析其直接引用。
3. 按需读取 references。
4. 静态扫描 scripts。
5. assets 只读取文本模板；图片和字体记录元数据。
6. 大文件读取标题和与核心流程相关的片段。
7. 记录未读和部分读取范围。

### 7.4 依赖检测

采集以下信号：

- Markdown 中明确声明的安装要求。
- Shell 命令名称。
- Python import。
- JavaScript import / require。
- 环境变量。
- URL 和 API 域名。
- MCP、App 和 Skill 名称。
- 登录和浏览器会话要求。
- 文件系统写入位置。

所有自动检测项标记为：

```text
declared
detected
inferred
```

## 8. 语义分析器

### 8.1 输入

- 确定性采集 JSON。
- 按需读取的源文件片段。
- 分析规则。
- 通俗语言规则。
- 证据规则。

### 8.2 输出

语义分析器输出稳定的报告数据模型，不输出 HTML。

### 8.3 分析顺序

1. 理解用途和目标用户。
2. 还原触发条件。
3. 建立主执行流程。
4. 将关键文件映射到流程。
5. 识别显式依赖。
6. 识别隐含依赖。
7. 提炼亮点和边界。
8. 生成可迁移方法。
9. 生成去敏后的竞品研究 brief。
10. 合并可选竞品结果。
11. 完成证据覆盖检查。

### 8.4 流程建模

工作流节点结构：

```json
{
  "id": "step-03",
  "title": "读取参考资料",
  "plain_explanation": "",
  "why_it_matters": "",
  "inputs": [],
  "outputs": [],
  "files": [],
  "dependencies": [],
  "conditions": [],
  "failure_modes": [],
  "status": "confirmed",
  "evidence_ids": []
}
```

主流程最多显示 8 个节点。

额外分支进入 `conditions` 或折叠详情，避免视觉过载。

报告按数组顺序将节点渲染为单列纵向时间线。每个节点直接显示连续数字、动作和目的。输入、输出、可选状态和证据放进原生 `<details>`，默认收起，打印时展开。流程节点本身不是控件，不提供悬停描边或阴影。

## 9. 报告数据模型

### 9.1 顶层结构

```json
{
  "meta": {},
  "summary": {},
  "usage_environment": {},
  "invocation": {
    "status": "unknown",
    "primary": null,
    "alternatives": [],
    "note": "",
    "subskills": []
  },
  "first_use": {},
  "structure": {
    "root_label": "",
    "completeness": "complete",
    "default_node_id": "",
    "nodes": []
  },
  "triggers": [],
  "workflow": [],
  "workflow_preview": {},
  "scene_explanation": null,
  "glossary": [],
  "components": [],
  "dependencies": [],
  "strengths": [],
  "limitations": [],
  "lessons": [],
  "alternatives": [],
  "next_actions": [],
  "coverage": {},
  "evidence": []
}
```

`invocation` 保存当前应用中的推荐调用语、依据、兼容状态和已证实的子 Skill 关系。`structure.nodes` 使用相对路径、唯一节点 ID、父节点 ID、类型、白话作用、核心程度、关系和证据引用。完整性只允许 `complete`、`sampled`、`partial` 或 `unknown`。

### 9.2 元数据

```json
{
  "skill_name": "",
  "source_path": "",
  "generated_at": "",
  "generator_version": "",
  "files_found": 0,
  "files_read_fully": 0,
  "files_read_partially": 0,
  "files_skipped": 0,
  "browser_validated": false,
  "live_competitor_research": false
}
```

### 9.3 证据结构

本地证据：

```json
{
  "id": "ev-local-001",
  "kind": "local",
  "path": "SKILL.md",
  "line_start": 42,
  "line_end": 48,
  "excerpt": "",
  "redacted": false
}
```

### 9.4 依赖准备信息

每个依赖必须带结构化准备状态：

```json
{
  "name": "Calendar access",
  "kind": "optional_tool",
  "purpose": "Verify meeting dates.",
  "data_access": "Events visible to the current account.",
  "fallback": "Keep the date from the notes.",
  "risk": "Do not silently expand access.",
  "setup": {
    "authorization": true,
    "installation": false,
    "note": "Ask the user to authorize read-only calendar access."
  }
}
```

`authorization` 和 `installation` 必须是布尔值。任一值为真时，`note` 必须说明用户需要做什么。

### 9.5 竞品链接

具体竞品使用 `direct` 或 `competitor` 分类，并必须提供安全的 HTTPS `source_url`。`substitute` 和 `adjacent` 可以表示通用方法或类别，不强制来源链接。

外部证据：

```json
{
  "id": "ev-web-001",
  "kind": "web",
  "title": "",
  "url": "",
  "accessed_at": "2026-07-28",
  "source_type": "official-site",
  "claim_scope": ""
}
```

## 10. 专用竞品研究集成

### 10.1 工作流 Skill

竞品研究优先调用：

```text
competitive-research-snapshot
```

原因：

- 它专门负责竞品选择。
- 默认限制为 3–4 个对象。
- 使用稳定比较结构。
- 区分事实、推断和假设。
- 要求真实 URL。
- 能够以 Just Enough 模式控制研究规模。

不使用完整 `competitive-analysis-process` 作为默认依赖，因为它覆盖市场、客户、公司财务和战略方向，超出一份 Skill 说明书所需范围。

### 10.2 浏览器用户态能力

本文中的 `browser-user` 表示：

> 能够使用用户当前浏览器会话，以只读方式打开和检查公开网页的能力。

当前环境中的实现映射为：

```text
browser:control-in-app-browser
→ browser.user.openTabs()
→ browser.user.claimTab(...)
→ 受控的只读网页采集
```

如果未来安装正式名为 `browser-user` 的 Skill，竞品研究适配器只需新增 provider，不改变报告模型。

### 10.3 研究 brief

发送给竞品研究流程的内容必须去敏：

```json
{
  "category": "agent skill explainer",
  "primary_job": "explain an uploaded skill in plain language",
  "input_type": "skill folder",
  "output_type": "offline interactive HTML",
  "key_capabilities": [
    "structure explanation",
    "dependency analysis",
    "visual walkthrough"
  ],
  "decision_supported": "help a reader understand when to use this skill and what alternatives exist"
}
```

不得发送：

- 本地源文件内容。
- 私有名称。
- 内部路径。
- 私有仓库 URL。
- 密钥。
- 用户身份数据。

### 10.4 采集策略

优先来源：

1. 竞品官方仓库或官方网站。
2. 官方 `SKILL.md` 或文档。
3. 可信的独立评测。
4. Skill 市场或目录。
5. 社区讨论，仅作为低置信度补充。

竞品数量：

- 默认 3。
- 最大 4。

### 10.5 研究结果映射

`competitive-research-snapshot` 的输出映射为：

```json
{
  "name": "",
  "category": "direct | competitor | substitute | adjacent",
  "best_at": "",
  "tradeoff": "",
  "source_url": "https://example.com/product",
  "source_label": "Official product page",
  "retrieved_at": "2026-07-29"
}
```

### 10.6 浏览器行为边界

允许：

- 打开公开页面。
- 读取页面正文。
- 查看官方文档和仓库页面。
- 使用已有登录状态访问用户原本可见的页面。

不允许：

- 自动登录。
- 输入账号、密码或验证码。
- 下载和运行软件。
- 提交表单。
- 发布、评论或点赞。
- 上传本地 Skill 内容。
- 改变外部系统状态。

### 10.7 研究失败降级

当发生以下情况：

- `competitive-research-snapshot` 不可用。
- 浏览器能力不可用。
- 页面需要登录。
- 网络失败。
- 找不到可靠竞品。

系统必须：

1. 保留其他全部章节。
2. 将 `live_competitor_research` 设为 `false`。
3. 显示“未完成实时竞品研究”。
4. 只展示直接竞品、相邻工具和手工替代的类别说明。
5. 不补写虚构产品名称。

## 11. HTML 渲染器

### 11.1 渲染方式

采用预渲染 HTML：

- Python 读取报告 JSON。
- 对所有内容做安全转义。
- 生成完整静态章节。
- 将轻交互脚本内嵌。
- 输出一个文件。

JavaScript 只增强：

- 左侧目录、章节高亮和移动端抽屉。
- 调用语复制与状态反馈。
- 可选场景说明的播放和重播。
- 文件树节点选择和目录展开。
- 依赖筛选。
- 设计体检分类和条目切换。
- 陌生术语解释。
- 证据展开。

### 11.2 技术栈

- HTML5。
- CSS。
- 原生 JavaScript。
- Python 3 标准库。

不使用：

- React。
- Vue。
- npm。
- D3。
- Tailwind。
- 外部字体。
- 外部图标库。
- CDN。
- fetch、XHR 或 WebSocket。

### 11.3 无 JavaScript 回退

所有核心内容必须直接写入 HTML。

- 目录树使用嵌套列表。
- 调用语、兼容结论和子 Skill 关系直接写入静态 HTML。
- 触发判断和任务故事显示为静态列表。
- 真实结构使用原生 `<details>` 逐项解释。
- 专业流程的输入、输出和证据使用原生 `<details>`。
- 专业组件分组使用原生 `<details>` 并默认收起。
- 证据先按根文件或顶层来源目录分组，来源组和单条摘录都使用 `<details>`。
- 来源组默认收起；无 JavaScript 时仍可逐层展开。
- 导航使用锚点。
- 筛选内容默认全部显示。
- 流程步骤默认按顺序显示。

### 11.4 CSP

建议：

```html
<meta
  http-equiv="Content-Security-Policy"
  content="default-src 'none'; img-src data:; font-src data:; style-src 'unsafe-inline'; script-src 'unsafe-inline';"
>
```

竞品链接可以作为用户主动点击的普通 `<a>` 存在，但报告不得自动请求它们。

### 11.5 数据注入安全

如果嵌入 JSON：

```html
<script type="application/json" id="report-data"></script>
```

必须：

- 转义 `<` 为 `\u003c`。
- 转义 `>` 为 `\u003e`。
- 转义 `&` 为 `\u0026`。
- 防止 `</script>` 提前闭合。
- 不使用 `innerHTML` 渲染不可信内容。
- 优先使用 `textContent`。

## 12. 视觉组件技术策略

只实现固定组件：

1. `summary-facts`
2. `invocation-guide`
3. `first-use-board`
4. `trigger-table`
5. `workflow-journey`
6. `scene-explanation`
7. `skill-structure-tree`
8. `before-after`
9. `dependency-list`
10. `design-review`
11. `alternative-rail`
12. `evidence-index`

不实现通用图布局引擎。

原因：

- 任意图自动布局难以稳定。
- 长路径和大量节点容易重叠。
- 移动端难以阅读。
- 引入布局库会破坏零依赖目标。

复杂 Skill 的策略：

- 主流程最多 8 个节点。
- 关键文件优先。
- 所有专业组件按顶层路径分组并默认折叠。
- 次要引用不画线，只在详情中列出。

## 13. 静态验证

`validate_report.py` 必须检查：

### 13.1 文件结构

- 最终文件存在。
- 只有一个交付 HTML。
- 必需章节存在。
- 所有锚点可达。
- 不存在重复 ID。
- 不存在未替换占位符。

### 13.2 证据

- 每个 `confirmed` 结论有证据。
- 本地证据路径位于 Skill 根目录。
- 行号合法。
- 外部证据有 URL 和日期。
- 证据 ID 不重复。
- 每条证据有来源分组、证明结论、类型、精确路径和稳定锚点。
- 来源组默认收起，宽屏使用两列索引，移动端退化为一列。
- 证据锚点会展开所属来源组和目标证据。
- 每个依赖都有合法的授权、安装和准备说明字段。
- 具体竞品有安全的 HTTPS 来源链接。

### 13.3 离线性

禁止自动加载：

- 外部 `<script src>`。
- 外部 `<link href>`。
- 外部图片。
- CSS `@import`。
- fetch。
- XMLHttpRequest。
- WebSocket。
- EventSource。
- 动态 import。

### 13.4 用户产物隔离

- 生成的 HTML、报告 JSON、inspection JSON、解压目录和交付 ZIP 默认只保留在本地工作目录。
- 生成流程不运行 `git add`、提交、推送或发布。
- 用户 GitHub 仓库只同步 Skill 源码、模板、规范、测试和匿名夹具。
- 公开 HTTPS 是独立且显式的可选交付步骤，不是生成报告的前置条件。

允许：

- 作为普通链接存在的竞品来源 URL。

### 13.5 安全

- 不存在未转义源文件片段。
- 不显示完整疑似密钥。
- JSON 脚本块无法被提前闭合。
- CSP 存在。

### 13.6 大小

默认：

```text
max_output_bytes = 5 MB
```

超过限制时：

- 减少原文摘录。
- 合并低优先级文件。
- 移除非必要装饰 SVG。
- 不删除核心结论和证据索引。

## 14. 浏览器验证

如果 `browser:control-in-app-browser` 可用：

1. 打开最终 HTML。
2. 检查页面标题和主要章节。
3. 检查控制台错误。
4. 测试章节导航。
5. 测试章节锚点、目录高亮和移动端目录抽屉。
6. 测试触发判断和任务故事。
7. 测试真实文件树和窄屏原地解释。
8. 测试依赖筛选。
9. 测试证据展开。
10. 测试键盘导航。
11. 测试 320px、768px、1024px 和 1440px。
12. 测试减少动态效果。
13. 检查打印样式。

浏览器验证不可用时：

- 保留静态验证结果。
- 将 `browser_validated` 设为 `false`。
- 不阻止交付。

## 15. 外部能力依赖矩阵

| 能力 | 类型 | 首选 Skill / 能力 | 是否硬依赖 | 降级 |
|---|---|---|---|---|
| 本地 Skill 解读 | 核心 | `explain-skill` 自身 | 是 | 无 |
| 竞品研究方法 | 增强 | `competitive-research-snapshot` | 否 | 仅展示替代类别 |
| 网页用户态采集 | 增强 | browser-user / `browser:control-in-app-browser` | 否 | 其他只读网页能力或跳过 |
| 研究证据纪律 | 内置 | 吸收 `autonomous-investigation` 原则 | 否 | 内置规则始终存在 |
| Skill 改进建议 | 增强 | `skill-creator` | 否 | 只输出可学习点 |
| 对话内视觉预览 | 开发辅助 | `visualize` | 否 | 直接预览固定模板 |
| 最终 HTML 生成 | 核心 | 固定本地模板 | 是 | 不依赖 `visualize` |
| 浏览器验收 | 增强 | `browser:control-in-app-browser` | 否 | 静态验证 |
| 完整安全扫描 | 后续增强 | 专用 Skill scanner | 否 | 权限与风险提示 |
| 行为试运行 | 后续增强 | 沙箱与测试 Agent | 否 | 只读分析 |

## 16. 不适合从零构建的能力

### 16.1 完整安全认证

单靠自然语言和正则无法可靠发现：

- 混淆代码。
- 跨文件数据外泄。
- 运行时下载。
- 供应链漏洞。
- 条件触发恶意行为。

首版只提供权限与风险提示。

完整能力应接入专用扫描器。

### 16.2 动态竞品研究

难点：

- 信息持续变化。
- 搜索结果质量不稳定。
- 相似对象可能不是 Skill。
- 私有 Skill 可能没有直接竞品。

因此使用 `competitive-research-snapshot`，并通过 browser-user 能力获取公开证据。

### 16.3 自动验证 Skill 实际行为

只读分析无法确认：

- 是否真的会触发。
- 工具是否可用。
- 脚本是否运行成功。
- 生成结果是否合格。
- 不同模型是否遵循指令。

实际验证需要用户授权、隔离环境和专门测试。

### 16.4 任意大型关系图

自动绘制所有文件和引用容易产生：

- 节点重叠。
- 长文本溢出。
- 移动端不可读。
- 巨大 SVG。

首版只呈现主干关系。

### 16.5 隐含依赖的完整发现

隐含依赖可能出现在：

- 脚本命令。
- import。
- 参考资料。
- 登录假设。
- 条件分支。
- 运行环境约定。

系统提供高价值提示，但不能承诺零遗漏。

## 17. 异常处理

| 异常 | 技术处理 |
|---|---|
| 找不到 `SKILL.md` | 返回结构化错误，不生成空报告 |
| 多个 Skill | 返回候选列表 |
| frontmatter 不规范 | 保留 raw，使用保守解析 |
| 引用根目录外路径 | 记录为外部依赖，不读取 |
| 文件不可读 | 写入 gaps |
| 文件太大 | 标题和相关片段模式 |
| 二进制文件 | metadata-only |
| 疑似密钥 | redact |
| 语义分析缺证据 | 降为 inferred 或 unknown |
| 竞品研究失败 | 保留类别说明 |
| HTML 构建失败 | 不交付半成品，保留验证日志 |
| 浏览器验证失败 | 静态验证通过后仍可交付并说明 |

## 18. 测试策略

### 18.1 单元测试

`inspect_skill.py`：

- 本地链接提取。
- 路径边界。
- import 和命令提取。
- 环境变量检测。
- 大文件处理。
- 密钥遮盖。

`build_report.py`：

- HTML escape。
- JSON 安全注入。
- CSP。
- 章节渲染。
- 单报告渲染与按需展开。
- 任务故事索引。
- 结构树和无 JavaScript 降级。
- 空数组和 unknown 状态。

`validate_report.py`：

- 外部资源检测。
- 允许普通来源链接。
- 重复 ID。
- 断裂锚点。
- 证据缺失。
- 左侧目录、移动端抽屉与稳定章节锚点。
- 调用指令、首次使用、流程、结构和设计体检交互。
- 结构树交互与原生降级。

### 18.2 集成测试

至少准备：

1. 单文件简单 Skill。
2. references 型 Skill。
3. scripts 型 Skill。
4. assets 型 Skill。
5. 多层引用 Skill。
6. 包含提示注入文本的恶意测试 Skill。
7. 包含疑似密钥的测试 Skill。
8. 缺失或错误 frontmatter 的 Skill。
9. 大型 Skill。
10. 无网络竞品研究场景。

### 18.3 质量测试

检查：

- 非技术用户是否能复述用途。
- 执行流程是否忠于原文件。
- 技术术语是否首次解释。
- 是否存在卡片堆叠和信息过载。
- 证据状态是否诚实。
- 降级后是否仍然完整。

### 18.4 前向测试

实现完成后，可以用独立测试 Agent 对不同原始 Skill 运行 `explain-skill`。

测试 Agent 只获得：

- 待分析 Skill。
- 使用 `explain-skill` 生成说明书的请求。

不提供：

- 预期答案。
- 当前设计结论。
- 已知问题。

这样可以检测 Skill 是否真正具备可迁移性。

## 19. 实施阶段

### Phase 1：可信核心

- 初始化 Skill。
- 编写结构扫描器。
- 定义报告 schema。
- 定义证据策略。
- 实现语义分析流程。
- 实现固定 HTML 模板。
- 实现构建与静态验证。
- 使用三种复杂度样例测试。

### Phase 2：竞品研究

- 接入 `competitive-research-snapshot`。
- 实现去敏 research brief。
- 接入 browser-user / BrowserUser provider。
- 处理来源和日期。
- 实现失败降级。

### Phase 3：浏览器与质量验证

- 自动打开报告。
- 测试交互。
- 测试响应式。
- 测试可访问性。
- 测试打印。

### Phase 4：高级安全与行为测试

- 接入专用安全扫描器。
- 在授权后隔离试运行。
- 生成声明行为与实际行为差异。

## 20. 技术决策摘要

- 核心不依赖其他 Skill。
- 竞品研究使用 `competitive-research-snapshot`。
- browser-user 作为网页采集 provider；当前映射到 `browser:control-in-app-browser` 的 BrowserUser 能力。
- 不将 `visualize` 作为最终 HTML 生成依赖。
- 证据规则内置，不要求运行时调用 `autonomous-investigation`。
- 模型生成报告数据，不直接生成整页 HTML。
- 使用 Python 标准库和固定模板生成单文件报告。
- 默认不执行被分析 Skill。
- 完整安全审计和行为试运行留到后续增强。
