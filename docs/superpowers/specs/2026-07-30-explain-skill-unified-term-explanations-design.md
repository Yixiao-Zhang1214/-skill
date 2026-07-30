# Explain Skill 统一术语悬停解释设计

日期：2026-07-30
状态：待用户复核

## 1. 背景

Explain Skill 已经在场景化解释中提供“白话在外、准确技术名按需显示”的 Tooltip，但目前存在三个问题：

1. 只覆盖 `scene_explanation`，正文中的抽象概念和陌生名词仍需要读者自行理解。
2. 现有 Tooltip 使用局部绝对定位，可能被带 `overflow` 的场景容器裁切。
3. 白话到技术名、技术名到白话解释是两套内容方向，但应共享同一套视觉、交互和无障碍规则。

本次设计参考 Codebase to Course 的统一术语组件思路：正文中的可解释词使用一致的虚线标记，通过悬停、键盘聚焦或触屏轻触显示短解释。Explain Skill 不照搬其局部绝对定位方案，而是增加页面顶层 Tooltip，保证在卡片、折叠区和窄屏中不被裁切。

## 2. 目标

- 让计算机基础较少的用户不离开报告即可理解陌生概念。
- 正文保持简洁，解释只在用户需要时出现。
- 每份报告使用一套统一的术语视觉和交互。
- 支持“技术词 → 白话解释”和“白话表达 → 准确技术名”两个方向。
- 输出继续是无需登录、无需联网的单文件 HTML。
- JavaScript 不可用或打印时，术语解释仍然可读。

## 3. 非目标

- 不为普通词添加提示，例如“文件”“输入”“输出”“步骤”。
- 不改写必须准确执行的文件名、命令、API 名称和工具名称。
- 不从互联网实时查询词义。
- 不把 Tooltip 做成包含长篇百科内容的浮层。
- 不在每一次重复出现时添加虚线下划线。
- 不用另一种颜色体系区分术语，继续使用现有中性色。

## 4. 统一组件

统一组件名称为 `explainable-term`。

它支持两种模式：

### 4.1 陌生词解释

正文显示准确概念，Tooltip 显示白话解释。

示例：

```text
正文：静态分析
解释：只读取文件来判断它怎么工作，不会真正运行其中的代码。
上下文：这份报告用它来降低分析陌生 Skill 时的安全风险。
```

### 4.2 准确术语补充

正文显示白话角色或动作，Tooltip 显示准确技术名。

示例：

```text
正文：安排各步骤依次工作
准确名称：orchestration
```

两种模式使用相同的：

- 虚线下划线
- `cursor: help`
- 焦点样式
- 顶层 Tooltip
- 打开与关闭逻辑
- 打印降级
- 无障碍关联

仅 Tooltip 的内容结构不同。

## 5. 报告数据

`report.json` 新增可选数组 `glossary`：

```json
{
  "glossary": [
    {
      "id": "term-static-analysis",
      "term": "静态分析",
      "aliases": ["static analysis"],
      "plain_explanation": "只读取文件来判断它怎么工作，不会真正运行其中的代码。",
      "context_explanation": "这份报告用它来降低分析陌生 Skill 时的安全风险。",
      "evidence_ids": ["ev-inspector-safety"]
    }
  ]
}
```

字段规则：

- `id`：报告内唯一、稳定的术语 ID。
- `term`：正文中需要标记的主要写法。
- `aliases`：可选的其他准确写法；不用于模糊匹配。
- `plain_explanation`：必填，一句话说明“它是什么”。
- `context_explanation`：可选，一句话说明“它在这个 Skill 中有什么用”。
- `evidence_ids`：当解释包含目标 Skill 的具体行为时必填；纯通用词义可以为空。

长度限制：

- `term` 不超过 60 个字符。
- `plain_explanation` 不超过 120 个中文字符或 220 个拉丁字符。
- `context_explanation` 使用同样限制。
- Tooltip 最多显示两段短句。

旧报告缺少 `glossary` 时继续合法，不渲染正文术语提示。

## 6. 术语选择

分析阶段只选择真正阻碍理解的词：

- Agent、Skill 和工具工作方式中的专业概念。
- 缩写或行业术语。
- 抽象但影响判断的概念，例如“静态分析”“降级方案”“编排”。
- 目标 Skill 领域中的关键陌生名词。

不选择：

- 已经在同一句中直接解释的词。
- 普通日常词。
- 只出现一次且不影响用户使用或判断的边缘词。
- 文件名、命令和需要原样复制的文本。
- 无法用两句话准确解释的概念；这类内容应进入正文或技术细节。

每份报告建议 5–12 个术语，复杂 Skill 最多 20 个。超过上限时优先保留：

1. 首次使用会遇到的词。
2. 工作流程中的核心概念。
3. 依赖、权限和风险相关概念。
4. 影响用户最终判断的领域词。

## 7. 自动标记规则

- 每个报告章节只标记同一术语的第一次有效出现。
- 用户从左侧目录直接进入任一章节时，仍能在该章首次出现处获得解释。
- 同一个文本节点出现多个术语时，优先匹配更长的术语。
- 只做精确字符串匹配，不使用语义猜测和模糊分词。
- 跳过以下元素：
  - `code`、`pre`
  - `a`
  - `button`、`summary`
  - 导航和页脚
  - 证据引用
  - 已存在的 `explainable-term`
  - Tooltip 本身
- 标记在 Python 构建阶段完成，使静态 HTML 本身包含解释，不依赖页面加载后再改写正文。
- 自动标记失败时保留原始文字，不阻止报告生成；数据校验仍会报告未使用的 glossary 条目。

## 8. 视觉与交互

设计读法：面向普通读者的技术说明书，采用克制、低打扰的渐进解释。

- 术语使用 `1px` 中性灰虚线下划线。
- 默认颜色继承正文，不使用绿色、蓝色或警示色。
- 悬停时只略微加深下划线，不增加外框、背景块或位移。
- Tooltip 使用白色内容面、深色正文和轻阴影，与现有报告一致。
- Tooltip 标题可显示“通俗解释”或“准确名称”，正文不超过两段。
- 桌面悬停显示。
- 键盘 `Tab` 聚焦显示，`Esc` 关闭。
- 触屏点击显示，再次点击或点击外部关闭。
- 同一时间只打开一个 Tooltip。
- Tooltip 渲染到 `body` 下的唯一顶层容器，通过触发词位置计算坐标。
- 靠近视口顶部时显示在词语下方；靠近左右边缘时自动回缩。
- 遵守 `prefers-reduced-motion`。
- Tooltip 不捕获不必要的鼠标事件，避免妨碍正文选择和链接点击。

## 9. 无障碍与无脚本降级

- 触发词使用可聚焦的原生 `button`，不依赖 `span` 模拟按钮。
- 使用 `aria-expanded` 表示打开状态。
- 使用 `aria-describedby` 关联完整解释。
- 屏幕阅读器可直接读取解释文本。
- 无 JavaScript 时，解释保留在触发词旁的隐藏可访问内容中。
- 打印时取消 Tooltip 定位，在术语后以简短括号形式显示解释。
- 高对比度模式中保留下划线和焦点轮廓。

## 10. 代码结构

修改：

- `outputs/explain-skill/SKILL.md`
- `outputs/explain-skill/references/plain-language-guide.md`
- `outputs/explain-skill/references/report-schema.md`
- `outputs/explain-skill/references/visual-story-guide.md`
- `outputs/explain-skill/scripts/validate_report_data.py`
- `outputs/explain-skill/scripts/build_report.py`
- `outputs/explain-skill/scripts/validate_report.py`
- `outputs/explain-skill/assets/report-template.html`

公共渲染接口：

```python
render_explainable_term(
    visible_text,
    tooltip_title,
    tooltip_body,
    term_id,
    kind,
)
```

`kind` 允许：

- `plain_explanation`
- `technical_name`

现有 `render_plain_term` 改为调用公共接口，保持旧场景数据兼容。正文 glossary 通过构建阶段的章节文本标记器调用同一接口，不再产生第二套 CSS 和 JavaScript。

页面只保留一个 Tooltip portal 和一套事件管理器。

## 11. 校验与错误处理

数据校验：

- `glossary` 可选。
- ID 唯一。
- `term` 和 `plain_explanation` 非空。
- 不允许重复的 `term` 或 alias。
- alias 不得与另一个条目的主词冲突。
- 引用的证据 ID 必须存在。
- 拒绝超过长度限制的解释。

HTML 校验：

- 每个触发词都有唯一说明 ID。
- 每个 `aria-describedby` 都能找到目标。
- 页面只有一个 Tooltip portal。
- 不存在旧 `technical-tooltip` 和新组件并行运行的重复交互代码。
- 术语数和说明数一致。
- HTML 不增加远程资源。

错误与降级：

- glossary 条目在正文中未命中：记录警告，不破坏报告。
- Tooltip 无法计算位置：回退到触发词下方并限制在视口内。
- JavaScript 出错：正文和屏幕阅读器解释仍然存在。

## 12. 测试与验收

自动测试覆盖：

- 每章只标记第一次出现。
- 同一术语在下一章可以再次标记。
- 长术语优先于短术语。
- `code`、链接、按钮、导航、证据区域不被标记。
- 中文、英文和别名能够精确匹配。
- 特殊字符完成 HTML 转义。
- 现有场景技术名 Tooltip 迁移后保持有效。
- 无 glossary 的旧 fixture 输出不变。
- 数据冲突、无效证据和过长解释被拒绝。
- 打印样式包含可读解释。

视觉验收：

- 1116×616、1440×900 和 390×844 三种尺寸。
- 页面上下左右边缘的 Tooltip 不越界。
- 折叠区、卡片和场景容器中的 Tooltip 不被裁切。
- 键盘和触屏均可完整打开、阅读和关闭。
- 每章虚线数量克制，不形成视觉噪音。

## 13. 交付范围

- 统一术语数据规范、分析规则、渲染器、顶层 Tooltip 和验证器。
- Explain Skill 与 Bazi Skill 两份报告回归。
- 更新 `outputs/explain-skill.zip`。
- 生成的报告 HTML 和报告 JSON 继续只保留在本地，不同步到 GitHub。
