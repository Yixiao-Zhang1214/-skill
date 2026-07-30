# Explain Skill 小白术语筛选与对话场景实现计划

日期：2026-07-30

设计依据：`docs/superpowers/specs/2026-07-30-novice-term-selection-and-dialogue-design.md`

## 目标

减少没有必要的虚线术语标记，并将 `guided_interview` 改成一左一右、长短自适应的对话气泡。改动必须兼容旧报告数据，继续生成无需联网的单文件 HTML。

## 实现步骤

### 1. 先补回归测试

修改 `tests/test_scene_explanations.py`：

- 旧场景数据中的普通角色名和普通动作不再自动生成术语按钮。
- actor 显式设置 `explain_technical_name: true` 时生成准确名称说明。
- event 显式设置 `explain_technical_action: true` 时生成准确动作说明。
- 开关类型错误时数据校验失败。
- 开关开启但对应技术文本为空时数据校验失败。
- `guided_interview` 生成左右消息气泡和“这一步得到”标签。
- 模板包含桌面端和移动端的非等宽气泡规则。

保留 `tests/test_glossary_tooltips.py`，确保 glossary 的真正陌生术语仍可正常标记。

### 2. 扩展场景数据校验

修改：

- `outputs/explain-skill/scripts/validate_report_data.py`
- `outputs/explain-skill/scripts/build_report.py`

规则：

- actor 的 `explain_technical_name` 缺失时视为 `false`。
- event 的 `explain_technical_action` 缺失时视为 `false`。
- 字段存在时必须为布尔值。
- 开关为 `true` 时，对应 `technical_name` 或 `technical_action` 必须非空。
- 保持旧 JSON 可用。

### 3. 改为显式技术名称解释

修改 `outputs/explain-skill/scripts/build_report.py`：

- `scene_actor_name` 默认返回转义后的 `plain_name`。
- 只有 `explain_technical_name` 为 `true` 时调用 `render_plain_term`。
- 增加 scene action 渲染函数，默认返回普通动作文本。
- 只有 `explain_technical_action` 为 `true` 时调用 `render_plain_term`。
- 所有六种场景统一使用这套规则。

### 4. 重做 guided interview 消息结构

修改：

- `outputs/explain-skill/scripts/build_report.py`
- `outputs/explain-skill/assets/report-template.html`

HTML：

- 每个 exchange 内保留顺序明确的 question 和 result。
- 左侧消息使用角色名和提问。
- 右侧消息使用“这一步得到”和 event output。

CSS：

- chat 区域改为单列消息流。
- 左侧气泡 `fit-content`，桌面最大 62%。
- 右侧气泡右对齐，桌面最大 78%。
- 320-760px 下分别放宽为 84% 与 92%。
- 不为非交互气泡添加 hover 边框、阴影或位移。
- 使用现有中性色与圆角变量。

### 5. 更新 Skill 规则与 schema

修改：

- `outputs/explain-skill/SKILL.md`
- `outputs/explain-skill/references/plain-language-guide.md`
- `outputs/explain-skill/references/report-schema.md`
- `outputs/explain-skill/references/visual-story-guide.md`

写清：

- glossary 的四项小白筛选标准。
- 普通角色名和动作不应进入 glossary。
- 场景技术名称解释必须显式开启。
- guided interview 的左右消息语义。

### 6. 重建与验证示例

更新本地报告数据并重建：

- `outputs/explain-skill-demo.html`
- `outputs/bazi-skill-explained.html`

检查：

- “资料接待员”“先问出生日期”等不再画线。
- “日柱”“十神”“万年历”等 glossary 词仍有通俗解释。
- Bazi 访谈呈现为左短右长的消息气泡。
- Explain Skill 示例和没有 scene 的旧报告均无回归。

运行：

- 全部 Python 单元测试。
- 两份 JSON 数据校验。
- 两份 HTML 校验。
- HTML 内联 JavaScript 语法检查。
- Skill `quick_validate.py`。

### 7. 打包与提交

- 更新本地 `outputs/explain-skill.zip`。
- 只提交 Skill 源码、测试和设计文档。
- 不提交生成的 HTML、报告 JSON、ZIP 或本地调研产物。
- 将源码提交同步到用户指定的 GitHub 仓库。
