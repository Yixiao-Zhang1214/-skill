# Explain Skill 调用指令与子 Skill 唤起方式实施计划

日期：2026-08-03

设计依据：

- `docs/superpowers/specs/2026-08-03-explain-skill-invocation-guide-design.md`

## 实施步骤

1. 先补充回归测试，锁定新章节顺序、语义化静态内容、调用语复制控件、子 Skill 三种关系和无数据降级。
2. 更新 `outputs/explain-skill/references/report-schema.md`、`content-design.md` 和 `SKILL.md`：
   - 增加 `invocation` 数据契约；
   - 明确调用语证据优先级；
   - 区分直接唤起、主 Skill 自动调用和无法确认的子 Skill；
   - 禁止为自动调用或证据不足的子 Skill 编造口令。
3. 更新 `outputs/explain-skill/scripts/validate_report_data.py`：
   - 校验兼容性状态、调用语依据、数量、去重和证据；
   - 校验子 Skill 关系与调用语之间的一致性；
   - 拒绝疑似敏感信息、绝对路径和原始 HTML。
4. 更新 `outputs/explain-skill/scripts/build_report.py` 与 `assets/report-template.html`：
   - 渲染独立的“怎么唤起它”章节；
   - 添加紧凑主调用卡片、兼容状态、其他说法和子 Skill 列表；
   - 添加可访问的复制反馈，同时保留无 JavaScript、打印和窄屏回退。
5. 更新 `outputs/explain-skill/scripts/validate_report.py`，检查章节数量、章节顺序、静态调用语、可选子 Skill 区域和离线性。
6. 为示例数据补齐：
   - 一个作者明确提供调用语的主 Skill；
   - 一个根据触发描述整理的调用语；
   - 一个可直接调用的子 Skill；
   - 一个自动调用的子 Skill；
   - 一个关系无法确认的子 Skill。
7. 运行完整 Python 测试、报告数据验证、HTML 验证和 Skill `quick_validate`。
8. 重新生成本地示例 HTML，人工检查 320px、768px、1024px 和 1440px；生成产物保持本地，不加入源码提交。
9. 检查差异，仅提交本功能相关源码、规范与测试，不纳入现有未提交的用户文件。

## 实现顺序

```text
测试失败
→ Schema 与 Skill 分析规则
→ 数据验证器
→ HTML 渲染与模板
→ HTML 验证器
→ 夹具与示例
→ 全量验证
```

## 验收重点

- 报告在摘要之后提供一条清楚、可复制的主调用语。
- 调用语注明是作者提供还是根据触发描述整理。
- 当前应用需要改造或无法确认时，不暗示可以直接运行。
- 自动调用的子 Skill 只说明介入时机，不出现伪造口令。
- 没有子 Skill 时不显示空白区域。
- JavaScript 关闭、打印和手机端仍能读到全部核心信息。
- 所有调用语和子 Skill 关系都能追溯到证据。
