# Explain Skill 统一术语悬停解释实施计划

依据设计：

- `docs/superpowers/specs/2026-07-30-explain-skill-unified-term-explanations-design.md`

## 任务 1：扩展分析与报告规范

修改：

- `outputs/explain-skill/SKILL.md`
- `outputs/explain-skill/references/plain-language-guide.md`
- `outputs/explain-skill/references/report-schema.md`
- `outputs/explain-skill/references/visual-story-guide.md`

完成标准：

- 定义 `glossary` 字段、选择规则和数量限制。
- 明确每章首次出现、最长词优先和跳过区域。
- 场景技术名与正文白话解释共用同一组件。

## 任务 2：扩展数据校验

修改：

- `outputs/explain-skill/scripts/validate_report_data.py`

完成标准：

- `glossary` 保持可选，旧报告继续有效。
- 校验唯一 ID、主词、别名、解释长度、冲突和证据引用。
- 目标 Skill 专属解释必须有证据。

## 任务 3：实现统一静态渲染

修改：

- `outputs/explain-skill/scripts/build_report.py`

完成标准：

- 新增公共 `render_explainable_term`。
- 现有 `render_plain_term` 迁移到公共接口。
- 构建阶段按章节标记 glossary，每章只标记首次出现。
- 跳过代码、链接、按钮、导航、证据和现有术语组件。
- 旧报告无 glossary 时输出保持兼容。

## 任务 4：实现顶层 Tooltip

修改：

- `outputs/explain-skill/assets/report-template.html`

完成标准：

- 使用统一虚线下划线和一个页面顶层 Tooltip portal。
- 支持悬停、焦点、触屏点击、外部点击和 `Esc`。
- 自动避让视口边缘，不被父容器裁切。
- 打印时以内联括号显示，无脚本时保留可访问解释。
- 遵守减少动效和高对比度偏好。

## 任务 5：扩展 HTML 校验与自动测试

修改：

- `outputs/explain-skill/scripts/validate_report.py`
- 新增或扩展 `tests/` 下的术语回归测试。

完成标准：

- 校验触发词、说明 ID、portal 数量和旧组件清理。
- 覆盖每章首次出现、下一章重复出现、最长词优先和跳过区域。
- 覆盖中英文、别名、HTML 转义、打印和旧报告兼容。
- 全部现有测试通过。

## 任务 6：真实报告回归

目标：

- Explain Skill。
- Bazi Skill。

完成标准：

- 两份 `report.json` 补充 5–12 个真正影响理解的术语。
- 数据和 HTML 校验通过。
- 1116×616、1440×900、390×844 下 Tooltip 不越界、不裁切。
- 生成的 HTML 和 JSON 仅保留本地。

## 任务 7：交付

完成标准：

- 更新 `outputs/explain-skill.zip`。
- 仅提交 Skill 源码、测试和文档。
- 不提交生成报告、目标 Skill 和其他工作文件。
