# Explain Skill 中性视觉与单文件交付实施计划

## 目标

按照已确认的设计规范，把 Explain Skill 改为暖灰底、白色内容面、黑灰交互的单文件 HTML 生成器；补充竞品来源、安全 ZIP 输入、真实验证状态、产物隔离和回归测试。

## 任务 1：建立中性视觉令牌

修改：

- `outputs/explain-skill/assets/report-template.html`
- `outputs/explain-skill/references/visual-story-guide.md`
- `outputs/explain-skill-requirements.md`
- `outputs/explain-skill-technical-design.md`

验收：

- 删除绿色、青色和暗色主题变量。
- 暖灰画布、白色内容面、黑灰状态贯穿两种模式。
- 悬停不产生新增外边框。
- 窄屏和打印规则不退化。

## 任务 2：修正内容与披露

修改：

- `work/fixtures/explain-skill-report.json`
- `outputs/explain-skill/references/report-schema.md`
- `outputs/explain-skill/scripts/validate_report_data.py`
- `outputs/explain-skill/scripts/build_report.py`

验收：

- 摘要用一句话回答“是什么”和“解决什么问题”。
- 竞品研究记录日期、官方链接和来源。
- 页面使用中文替代方案类别。
- 静态校验、浏览器检查和真实运行验证分别披露。
- 删除过时的本地文件无法验证说明。

## 任务 3：增加安全 ZIP 输入

新增：

- `outputs/explain-skill/scripts/extract_skill_zip.py`
- 安全 ZIP 测试夹具生成与测试脚本。

修改：

- `outputs/explain-skill/SKILL.md`
- `outputs/explain-skill/references/analysis-rubric.md`
- `outputs/explain-skill/references/report-schema.md`
- 需求和技术文档。

验收：

- 拒绝路径穿越、绝对路径、符号链接和特殊文件。
- 限制文件数、单文件大小、总展开大小和压缩比。
- 解压只写入新建目标目录。
- 不执行目标代码、不安装依赖。

## 任务 4：隔离用户产物

修改：

- 仓库忽略规则。
- 打包和说明文档中的产物边界。

验收：

- 生成报告、中间 JSON、临时解压目录和报告 ZIP 不进入用户 GitHub。
- Skill 源码、匿名夹具、规范和测试仍可同步。
- 生成流程不自动执行 Git 操作。

## 任务 5：替换托管模板测试

修改：

- `site/tests/rendered-html.test.mjs`
- `site/worker/index.ts`
- 必要的本地同步脚本。

验收：

- 根地址直接返回静态报告，不经过登录应用页面。
- 测试检查真实报告标题、双模式、证据锚点和离线性。
- 托管副本与本地已验证 HTML 一致。
- 不把托管副本同步到用户 GitHub。

## 任务 6：生成、验证和交付

执行：

- 数据模型校验。
- 报告构建与 HTML 校验。
- Explain Skill 和 Meeting Brief 两个匿名夹具回归。
- 安全 ZIP 攻击用例。
- 桌面与窄屏浏览器检查。
- Skill 结构验证和离线包检查。

完成后：

- 重新生成本地演示 HTML。
- 重新打包 Skill。
- 只提交并推送源码、文档和匿名测试资产。
- 如公开镜像链路可用，发布无需登录的只读镜像；否则以本地 HTML 为正式交付。
