# Explain Skill 双模式易读报告实施计划

日期：2026-07-28  
对应规格：`docs/superpowers/specs/2026-07-28-explain-skill-dual-mode-readable-report-design.md`

## 目标

把现有单一专业报告改成同源的双模式报告：

- 默认进入明显更短的「看懂模式」。
- 「专业模式」保留现有完整分析、证据和覆盖范围。
- 看懂模式直接展示目标 Skill 的真实文件结构，并逐项解释。
- 单文件 HTML 在桌面、平板和手机尺寸下均可阅读。
- JavaScript 不可用时仍能读完两种模式的全部内容。

## 实施顺序

### 1. 扩展报告协议

修改：

- `outputs/explain-skill/references/report-schema.md`
- `outputs/explain-skill/references/content-design.md`
- `outputs/explain-skill/references/plain-language-guide.md`
- `outputs/explain-skill/references/visual-story-guide.md`
- `outputs/explain-skill/SKILL.md`

工作：

- 新增 `understand` 对象，保存输入、动作、结果和任务故事。
- 新增 `structure` 对象，保存真实文件树节点、白话作用、重要性、关系和证据。
- 明确完整、抽样、局部和未知覆盖状态。
- 规定新报告必须提供结构数据，旧报告只允许带提示的降级渲染。

完成标准：

- 另一个 Agent 只读取协议即可构造合法双模式报告。
- 看懂模式中的结论能追溯到同一份专业数据和证据。

### 2. 扩展示例数据

修改：

- `work/fixtures/explain-skill-report.json`
- `work/fixtures/meeting-brief-report.json`

工作：

- 为 Explain Skill 添加六章看懂模式数据。
- 构造 Explain Skill 实际文件树，默认选中 `SKILL.md`。
- 为 Meeting Brief 示例补充较小结构，用于验证通用性。
- 所有路径保持相对路径，不写入本机绝对地址。

完成标准：

- 两份 JSON 均通过数据验证器。
- 文件树只显示实际存在的节点。

### 3. 更新数据验证器

修改：

- `outputs/explain-skill/scripts/validate_report_data.py`

工作：

- 验证 `understand` 必填字段、任务故事长度和文本类型。
- 验证结构节点 ID 唯一、父节点存在、路径安全、节点类型合法。
- 检查默认选中节点、证据引用和目录层级。
- 对不完整覆盖允许降级，但要求显式状态。

完成标准：

- 合法双模式数据返回成功。
- 重复 ID、绝对路径、越界路径、孤儿节点和坏证据引用会失败。

### 4. 实现双模式构建器

修改：

- `outputs/explain-skill/scripts/build_report.py`

工作：

- 新增看懂模式六章的渲染函数。
- 将现有完整章节封装为专业模式面板。
- 为触发实验室、任务故事和结构树输出可访问的交互标记。
- 为无 JavaScript 输出静态列表和原生 `<details>` 降级内容。
- 缺少结构数据时，用 `components` 生成简化结构并显示不完整提示。

完成标准：

- 同一份 JSON 一次构建得到完整双模式 HTML。
- 看懂模式不重复执行分析，也不创建第二套冲突结论。

### 5. 实现模板、交互和响应式

修改：

- `outputs/explain-skill/assets/report-template.html`

工作：

- 顶部增加「看懂 / 专业」分段切换，默认看懂。
- 左侧目录随模式切换并继续支持收起。
- 使用独立锚点：看懂模式使用 `u-` 前缀，专业模式保留现有锚点。
- 用 hash 表达当前模式和章节，不跨报告写入模式状态。
- 实现触发示例选择、任务阶段选择、文件树节点选择。
- 桌面结构为文件树加解释面板，窄屏改为原地展开。
- 添加键盘焦点、`aria-current`、`aria-selected`、减少动态效果和打印样式。
- 使用暖灰背景、鼠尾草绿单一强调色、苹方字体和低饱和阴影。

设计参数：

- `DESIGN_VARIANCE: 5`
- `MOTION_INTENSITY: 3`
- `VISUAL_DENSITY: 6`
- 原生 HTML/CSS/JS，不引入第三方前端依赖。

完成标准：

- 320、768、1024、1440 像素宽度无页面横向滚动。
- 控件可通过键盘完成操作。
- `prefers-reduced-motion` 下关闭位移和非必要过渡。

### 6. 更新 HTML 验证和回归测试

修改：

- `outputs/explain-skill/scripts/validate_report.py`

工作：

- 检查双模式面板、六个看懂模式锚点和专业模式旧锚点。
- 检查模式切换器、结构树、无 JavaScript 降级和仓库链接。
- 构建两份 fixture，并分别运行数据与 HTML 验证。
- 用无 JavaScript解析确认核心内容没有被隐藏属性永久移除。
- 浏览器检查四个目标宽度、两种模式和三类内容交互。

完成标准：

- 所有验证脚本退出码为 0。
- 浏览器中没有遮挡、溢出、断句异常或不可达控件。

### 7. 更新交付物

修改或生成：

- `outputs/explain-skill-demo.html`
- `outputs/explain-skill.zip`
- `outputs/explain-skill-requirements.md`
- `outputs/explain-skill-technical-plan.md`

工作：

- 用最新 fixture 重建演示 HTML。
- 同步需求文档和技术文档的双模式方案。
- 重新打包 Skill，排除缓存、临时数据和本地 Git 元数据。
- 运行 `skill-creator` 的 `quick_validate.py`。

完成标准：

- 演示 HTML 可直接离线打开。
- ZIP 内目录结构正确且无多余文件。
- Skill 包通过快速验证。

### 8. 版本提交与 GitHub 同步

工作：

- 使用 `.codex-repo` 记录本轮变更。
- 提交双模式实现。
- 请求网络权限后推送到 `git@github.com:Yixiao-Zhang1214/-skill.git`。

完成标准：

- 本地工作区无未说明的跟踪变更。
- 推送成功时记录远端分支；网络或鉴权失败时保留可重试命令和本地提交。

## 验证命令

```bash
python3 outputs/explain-skill/scripts/validate_report_data.py work/fixtures/explain-skill-report.json
python3 outputs/explain-skill/scripts/build_report.py work/fixtures/explain-skill-report.json outputs/explain-skill-demo.html
python3 outputs/explain-skill/scripts/validate_report.py outputs/explain-skill-demo.html

python3 outputs/explain-skill/scripts/validate_report_data.py work/fixtures/meeting-brief-report.json
python3 outputs/explain-skill/scripts/build_report.py work/fixtures/meeting-brief-report.json work/fixtures/meeting-brief-report.html
python3 outputs/explain-skill/scripts/validate_report.py work/fixtures/meeting-brief-report.html

python3 /Users/bytedance/.codex/skills/.system/skill-creator/scripts/quick_validate.py outputs/explain-skill
```

## 风险控制

- 保留专业模式现有锚点，避免旧链接失效。
- 不使用外部 CDN，确保离线报告可交付。
- 不把未执行的 Skill 描述为已验证运行。
- 不在 HTML 中暴露绝对路径、令牌、凭据或本机目录。
- 所有微交互只表达选择、层级或状态变化，不做装饰性循环动画。
