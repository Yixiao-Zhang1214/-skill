# Explain Skill 证据来源索引实施计划

## 1. 重构证据渲染

修改 `outputs/explain-skill/scripts/build_report.py`：

- 增加来源家族归类逻辑。
- 为每条证据生成简短证明标题。
- 保留原证据序号和锚点 ID。
- 输出来源分组、组内双列索引和按需展开的摘录。
- 为中英文增加证据数量、来源和行号文案。

## 2. 更新视觉与响应式样式

修改 `outputs/explain-skill/assets/report-template.html`：

- 用共享边框来源索引替代全宽分隔列表。
- 建立来源摘要、证据序号、证明标题、类型标签和路径的层级。
- 宽屏双列、移动端单列。
- 添加轻量悬停、目标锚点和展开箭头反馈。
- 打印时展开全部内容。

## 3. 完善锚点交互

在报告内联脚本中：

- 识别 `#evidence-*` 目标。
- 自动展开目标的来源分组和证据详情。
- 在模式切换完成后把目标滚动到可视区域。
- 保持无 JavaScript 的原生展开能力。

## 4. 同步规则文档和校验

- 在 `references/content-design.md` 中明确证据 `note` 的写法和来源索引呈现规则。
- 在需求与技术文档中记录来源分组、默认折叠和授权无关约束。
- 扩展 `scripts/validate_report.py`，检查来源组、证据条目、默认展开状态和响应式双列样式。

## 5. 生成与回归

运行：

```bash
python3 outputs/explain-skill/scripts/validate_report_data.py work/fixtures/explain-skill-report.json
python3 outputs/explain-skill/scripts/build_report.py work/fixtures/explain-skill-report.json outputs/explain-skill-demo.html
python3 outputs/explain-skill/scripts/validate_report.py outputs/explain-skill-demo.html
python3 outputs/explain-skill/scripts/package_skill.py
```

补充检查：

- 所有旧证据锚点仍存在。
- 分组证据数之和等于数据证据数。
- 生成 HTML 不包含绝对本地路径或外部字体依赖。
- Git 工作区只包含本次证据索引相关修改。
