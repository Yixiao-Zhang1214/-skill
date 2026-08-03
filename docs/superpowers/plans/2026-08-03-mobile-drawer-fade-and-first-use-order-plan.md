# 移动端目录渐隐与首次使用顺序调整实施计划

日期：2026-08-03

设计依据：

- `docs/superpowers/specs/2026-08-03-mobile-drawer-fade-and-first-use-order-design.md`

## 实施步骤

1. 在 `tests/test_scene_explanations.py` 增加回归测试，锁定移动端目录渐隐、减少透明效果降级，以及正文和目录的章节顺序。
2. 修改 `outputs/explain-skill/assets/report-template.html`：
   - 给小屏左侧目录增加约 72px 的底部 mask 渐隐和足够的滚动留白；
   - 在 `prefers-reduced-transparency` 下取消 mask；
   - 将目录和正文中的“首次使用”移动到“一次任务怎么走完”之后，保留锚点 ID。
3. 运行完整单元测试、报告数据验证和 HTML 验证。
4. 重新生成两份本地示例 HTML 与 Skill ZIP；生成产物不提交到 GitHub。
5. 检查源码差异、可见文案和非本任务文件，单独提交源码改动。

## 验收重点

- 900px 以下目录底部柔和融入模糊背景，最后一项仍可完整滚出渐隐区域。
- 桌面、无 JavaScript、打印和减少透明效果场景不受影响。
- 正文和目录均为“什么时候该用它” → “一次任务怎么走完” → “首次使用” → “它由什么构成”。
