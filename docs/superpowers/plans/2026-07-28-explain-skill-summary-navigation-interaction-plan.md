# Explain Skill 摘要、目录与轻交互实施计划

日期：2026-07-28

## 实施顺序

### 1. 扩展报告渲染

修改 `outputs/explain-skill/scripts/build_report.py`：

- 新增自然句分段辅助函数。
- 将 `summary.one_liner` 渲染为最多两个语义段。
- 删除首屏全局置信度。
- 将摘要事实渲染为带“人、入、出”文字图形的三项结构。
- 支持可选的 `meta.repository_url`，存在时输出“查看源码”链接。
- 对仓库 URL 只允许 `https://github.com/` 和 `https://www.github.com/`。

### 2. 调整模板布局

修改 `outputs/explain-skill/assets/report-template.html`：

- 将桌面目录移动到左侧。
- 添加展开与收起按钮。
- 增加收起后的 48px 窄栏布局。
- 保持 900px 以下的顶部横向目录。
- 为摘要、导航与主要内容组件增加统一的轻交互。
- 增加减少动态效果、深色模式和打印规则。

### 3. 增加目录状态逻辑

在模板内联脚本中：

- 读取和写入目录收起偏好。
- 同步 `aria-expanded`、按钮可访问名称和布局属性。
- 捕获本地存储异常并安全降级。
- 保持现有章节观察器和筛选逻辑。

### 4. 同步数据与文档

- 更新 `work/fixtures/explain-skill-report.json` 的两句摘要。
- 在报告 Schema 中记录可选 `meta.repository_url`。
- 在需求、技术设计与视觉指南中同步左侧目录、三项摘要和轻交互规则。
- 具体 GitHub URL 未提供前，不在示例中输出空链接。

### 5. 验证

- 运行报告数据校验。
- 重建 Explain Skill 与 Meeting Brief 两份示例。
- 运行 HTML 校验。
- 运行 Skill 结构校验。
- 检查长破折号、外部运行资源、滚动监听器和交互属性。
- 检查亮色与深色对比度。
- 更新 `outputs/explain-skill.zip` 并运行完整性检查。
