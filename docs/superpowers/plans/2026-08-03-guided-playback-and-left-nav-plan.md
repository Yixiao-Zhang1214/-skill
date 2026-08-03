# Explain Skill 消息播放与左侧目录实施计划

日期：2026-08-03

设计依据：

- `docs/superpowers/specs/2026-07-30-guided-interview-message-playback-design.md`
- `docs/superpowers/specs/2026-08-03-left-navigation-drawer-design.md`

## 目标

为所有 `guided_interview` 场景增加一次性的逐条消息播放和手动重播能力，并把小屏横向目录替换为左侧抽屉。两项功能都必须继续支持单文件离线 HTML、无 JavaScript 降级、减少动态效果和打印。

## 实施步骤

### 1. 先补结构回归测试

修改 `tests/test_scene_explanations.py`：

- `guided_interview` 输出播放容器、重播按钮、消息类型和收集记录索引；
- 其他场景不输出播放控件；
- 模板包含基于 `IntersectionObserver` 的播放逻辑；
- 模板包含计时器清理、减少动态效果和打印降级；
- 模板包含小屏目录入口、遮罩和必要的 ARIA 属性；
- 小屏 CSS 不再生成顶部横向标签条；
- 模板包含抽屉关闭、焦点恢复、焦点限制和滚动锁定逻辑。

必要时扩展 `outputs/explain-skill/scripts/validate_report.py` 的 HTML 结构统计，验证播放消息与收集记录一一对应。

### 2. 扩展 guided interview 输出结构

修改 `outputs/explain-skill/scripts/build_report.py`：

- 对话列增加 `data-scene-playback` 容器；
- 增加默认隐藏的“重播对话”按钮；
- 每个 exchange 增加稳定的序号；
- 提问和结果分别标记为 `question` 与 `answer`；
- “已经收集”条目增加相同序号；
- 不改变报告 JSON schema，保持现有报告数据可用。

### 3. 实现消息播放样式和控制器

修改 `outputs/explain-skill/assets/report-template.html`：

- 仅在 JavaScript、可播放状态且用户允许动画时隐藏待播放元素；
- 使用 `opacity` 与 8px 纵向位移完成 220ms 过渡；
- 每组按“提问、结果、收集记录”顺序出现；
- 使用一个 `IntersectionObserver` 在约三分之一进入视口时首次播放；
- 每组约 850ms，总时长控制在约 4 秒；
- 重播时清除旧计时器并从头开始；
- 减少动态效果、旧浏览器、打印与脚本失败时始终显示全部内容。

### 4. 重做小屏目录结构

修改 `outputs/explain-skill/assets/report-template.html`：

- 为目录增加小屏打开按钮、抽屉关闭语义和遮罩；
- 保留宽屏折叠按钮与本地折叠偏好；
- 小屏不读取桌面折叠偏好，每次默认关闭；
- 删除 900px 以下的横向标签条布局；
- 抽屉固定在左侧，宽度为 `min(82vw, 300px)`；
- 遮罩使用中性色与约 5px 背景模糊，并提供无模糊降级；
- 抽屉打开时锁定页面滚动；
- 点击章节、遮罩、关闭按钮或 `Escape` 时关闭；
- 打开后聚焦关闭按钮，关闭后恢复到打开按钮；
- 使用 Tab 与 Shift+Tab 将焦点限制在抽屉中；
- 跨越 900px 断点时清理抽屉状态和滚动锁定。

### 5. 更新 Skill 的视觉规则

修改：

- `outputs/explain-skill/references/visual-story-guide.md`
- 必要时修改 `outputs/explain-skill/SKILL.md`

写清：

- `guided_interview` 的顺序动画只服务于理解发生顺序；
- 目录在宽屏常驻左侧，小屏使用左侧抽屉；
- 禁止把小屏目录退化为横向标签条；
- 两项交互必须保留静态与减少动态效果降级。

### 6. 重建并验证示例

重建但不提交：

- `outputs/explain-skill-demo.html`
- `outputs/bazi-skill-explained.html`
- `outputs/explain-skill.zip`

运行：

```bash
python3 -m unittest discover -s tests -p 'test_*.py'
python3 outputs/explain-skill/scripts/validate_report_data.py work/fixtures/explain-skill-report.json
python3 outputs/explain-skill/scripts/validate_report.py outputs/explain-skill-demo.html
python3 outputs/explain-skill/scripts/validate_report_data.py work/bazi-skill-report.json
python3 outputs/explain-skill/scripts/validate_report.py outputs/bazi-skill-explained.html
python3 /Users/bytedance/.codex/skills/.system/skill-creator/scripts/quick_validate.py outputs/explain-skill
```

另行检查内联 JavaScript 语法，以及 1200px、900px、713px、680px 和 390px 视口下的响应式表现。

### 7. 提交范围

- 提交模板、生成器、验证器、测试、Skill 规则和实施计划；
- 不提交生成的 HTML、报告 JSON、ZIP、调研快照或目标仓库副本；
- 保留工作区中与本任务无关的已有修改；
- 验证通过后再同步源码提交到用户指定的 GitHub 仓库。
