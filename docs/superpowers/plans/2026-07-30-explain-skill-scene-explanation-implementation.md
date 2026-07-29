# Explain Skill 场景化解释实施计划

依据设计：

- `docs/superpowers/specs/2026-07-29-explain-skill-scene-explanation-design.md`

## 任务 1：扩展分析规范

修改：

- `outputs/explain-skill/SKILL.md`
- `outputs/explain-skill/references/visual-story-guide.md`
- `outputs/explain-skill/references/report-schema.md`
- `outputs/explain-skill/references/plain-language-guide.md`

完成标准：

- 定义六类允许的场景及不生成场景的条件。
- 明确排除条件分流场景。
- 定义 `scene_explanation` JSON 字段和证据要求。
- 定义通俗词、技术词和真实性标签的写作规则。

## 任务 2：扩展数据校验

修改：

- `outputs/explain-skill/scripts/validate_report_data.py`

完成标准：

- `scene_explanation` 保持可选，旧报告继续有效。
- 校验场景类型、真实性、角色、事件、产物和证据引用。
- 拒绝条件分流、未知角色、重复序号、无证据内容和不一致状态。

验证：

```bash
python3 -m unittest discover -s tests -p 'test_*.py'
```

## 任务 3：实现独立渲染器

修改：

- `outputs/explain-skill/scripts/build_report.py`

完成标准：

- 新增公共场景入口和六类独立渲染器。
- 新增通俗术语渲染函数。
- 场景存在时位于流程章节顶部，现有流程进入折叠区。
- 场景缺失时保持当前流程布局。
- 所有数据进行 HTML 转义。

## 任务 4：实现视觉与交互

修改：

- `outputs/explain-skill/assets/report-template.html`

完成标准：

- 暖灰背景、白色内容面、单一低饱和强调色。
- 群聊、生产线、编辑部、证据墙、访谈和控制室具备独立布局。
- Tooltip 支持悬停、键盘聚焦、`Esc`、触屏轻触和点击外部关闭。
- 无 JavaScript 时仍可读。
- 窄屏按设计要求降级，不产生横向滚动。
- 遵守 `prefers-reduced-motion`。

## 任务 5：扩展 HTML 验证与测试

修改：

- `outputs/explain-skill/scripts/validate_report.py`
- 现有测试文件；缺失时新增场景测试文件。

完成标准：

- 校验唯一场景根、真实性标签和 Tooltip 无障碍属性。
- 六类有效 fixture 全部通过。
- 无场景旧 fixture 保持通过。
- 条件分流和无证据场景失败。
- 注入文本被正确转义。

## 任务 6：回归报告

目标：

- Explain Skill 自身。
- Bazi Skill。
- 一个本地或测试用多 Agent Skill。

完成标准：

- 三份 `report.json` 均通过数据校验。
- 三份离线 HTML 均通过结构验证。
- 1116×616、1440×900 和 390×844 不横向溢出。
- 场景真实性标签与实际验证状态一致。
- Bazi Skill 不强行匹配不成立的模式。

## 任务 7：交付

完成标准：

- 更新 `outputs/explain-skill.zip`。
- 生成报告、报告 JSON 和目标 Skill 继续留在本地，不加入 Git。
- 只提交 Skill 源码、测试和文档。
- 使用 `.codex-repo` 提交并推送至配置的 GitHub 仓库。
