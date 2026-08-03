# Explain Skill 调用指令与子 Skill 唤起方式设计

## 目标

让读者在看懂一个 Skill 之后，立即知道在当前应用中应该说什么来使用它；当目标 Skill 会调用其他 Skill 时，区分哪些子 Skill 可以直接唤起、哪些只由主 Skill 自动调用、哪些关系暂时无法确认。

这一能力解决两个不同问题：

- “什么时候该用它”继续帮助用户判断请求是否匹配。
- 新增的“怎么唤起它”直接提供可以发送或复制的自然语言调用语。

报告不得把触发场景、安装方法、内部调用关系和用户可直接发送的话混为一谈。

## 信息架构

新增独立章节“怎么唤起它”，正文与目录位置均为：

```text
先用 30 秒看懂
→ 怎么唤起它
→ 它为什么存在
→ 什么时候该用它
```

“首次使用”仍位于“一次任务怎么走完”之后。安装准备在“首次使用”解释，调用语在“怎么唤起它”解释，二者互相引用但不重复大段内容。

## 报告数据模型

报告顶层新增 `invocation` 对象：

```json
{
  "invocation": {
    "status": "direct",
    "primary": {
      "phrase": "帮我看懂这个 Skill 是做什么的。",
      "basis": "documented",
      "evidence_ids": ["ev-description"]
    },
    "alternatives": [
      {
        "phrase": "分析这个 Skill 的依赖和风险。",
        "basis": "derived",
        "evidence_ids": ["ev-description"]
      }
    ],
    "note": "可以直接在当前应用中发送。",
    "subskills": []
  }
}
```

### `status`

允许值：

- `direct`：证据支持在当前应用中直接使用。
- `adaptation_needed`：目标 Skill 面向其他平台，调用语可参考，但需要先安装或改造。
- `unknown`：现有文件无法确认当前应用能否唤起。

兼容性判断完整复用 `usage_environment.compatibility.status` 的三个允许值。`invocation.status` 必须与其相同，不建立第二套兼容性状态。

### 调用语

`primary` 为最推荐的一条调用语，`alternatives` 最多三条。无法确认可靠调用语时，`primary` 为 `null`，`alternatives` 为空数组。每条实际存在的调用语包含：

- `phrase`：用户可以直接发送的自然语言。
- `basis`：`documented` 或 `derived`。
- `evidence_ids`：支撑该结论的证据。

`documented` 仅用于作者明确给出的默认提示、调用示例或等价表达。`derived` 表示根据已声明的触发描述整理成自然语言。证据不足时不创建调用语对象。

### 子 Skill

`subskills` 中的每一项包含：

```json
{
  "name": "competitive-research-snapshot",
  "relationship": "automatic",
  "phrase": "",
  "timing": "需要补充外部竞品时由主 Skill 调用。",
  "note": "无需单独唤起。",
  "evidence_ids": ["ev-competitor-workflow"]
}
```

`relationship` 允许值：

- `direct`：有证据表明用户可以直接唤起，必须提供自己的调用语。
- `automatic`：由主 Skill 在流程中自动调用，不得生成直接调用语。
- `unknown`：存在关联线索，但无法确认是否能直接唤起，不得生成调用语。

只有满足至少一个条件时，才能把另一个 Skill 写入 `subskills`：

- `SKILL.md` 明确要求、建议或描述调用该 Skill。
- 可见的编排配置明确引用该 Skill。
- 目录内包含可独立识别的子 Skill，且主流程明确说明二者关系。

仅出现一个相同名词、竞品名称、普通链接或文件夹名称，不足以认定为子 Skill。

## 分析规则

调用语按以下顺序选择：

1. `agents/openai.yaml` 中与目标 Skill 一致的 `default_prompt`。
2. `SKILL.md` 或作者文档中的明确调用示例。
3. 将 frontmatter `description` 中的触发意图改写成一句短、自然、可执行的话。
4. 证据不足时显示“没有足够证据生成可靠调用语”，不编造口令。

生成或整理调用语时：

- 使用用户会说的话，不复制平台内部术语。
- 一句话只表达一个主要任务，避免把整个功能列表塞进一条指令。
- 不拼入本地绝对路径、账号、令牌、密钥、私人仓库地址或其他敏感数据。
- 不把安装命令当成调用语。
- 不承诺真实运行已经得到验证。
- 作者明确提供安装或调用方法时，优先保留其有效信息，不用生成建议覆盖原说明。

## 页面呈现

### 主调用卡片

章节首屏使用一张紧凑的白色调用卡片：

- 主标题使用日常话术，例如“你可以这样说”。
- 推荐调用语是视觉焦点，但字号不超过章节标题。
- 显示“作者提供”或“根据触发描述整理”的依据标签。
- 显示当前应用的兼容状态和一句解释。
- JavaScript 可用时提供“复制这句话”按钮，并用短暂状态反馈代替弹窗。
- JavaScript 关闭时隐藏复制按钮，调用语仍完整可选中。

其他说法默认收起。没有其他说法时，不渲染空容器。

### 子 Skill 区域

仅在 `subskills` 非空时显示“它还会找谁帮忙”：

- `direct`：显示“可以单独使用”、调用语和复制按钮。
- `automatic`：显示“由主 Skill 自动调用”、介入时机和“无需单独唤起”。
- `unknown`：显示“能否单独使用暂不确定”和缺失的证据，不提供复制按钮。

子 Skill 较多时使用可展开的紧凑列表，默认只展示名称、关系和一句说明，避免长卡片堆叠。

### 响应式与可访问性

- 桌面端主调用语与兼容状态可以并排，窄屏改为单列。
- 复制按钮必须支持键盘操作并有可见焦点。
- 复制成功反馈通过 `aria-live` 宣告。
- 颜色不是区分 `direct`、`automatic` 和 `unknown` 的唯一方式。
- 打印和无 JavaScript 模式完整保留调用语、依据、兼容性和子 Skill 关系。

## 验证规则

`validate_report_data.py` 增加以下检查：

- `invocation` 必须存在。
- `status` 和 `basis` 必须使用允许值。
- `direct` 或 `adaptation_needed` 状态必须有非空 `primary.phrase`。
- `unknown` 状态的 `primary` 必须为 `null`，`alternatives` 必须为空数组。
- 每条调用语和每个子 Skill 关系至少绑定一条有效证据。
- `alternatives` 不得超过三条，且不得与主调用语或彼此重复。
- `automatic` 和 `unknown` 子 Skill 的 `phrase` 必须为空。
- `direct` 子 Skill 必须有调用语。
- 子 Skill 名称不得重复。
- 调用语不得包含疑似密钥、绝对本地路径或原始 HTML。
- `invocation.status` 与 `usage_environment` 的兼容性结论保持一致。

`validate_report.py` 增加以下检查：

- 页面存在且仅存在一个“怎么唤起它”章节。
- 章节顺序和目录顺序正确。
- 主调用语使用语义化文本，不依赖 JavaScript 注入。
- 子 Skill 区域只在有数据时出现。
- HTML 不增加外部资源请求。

## 测试范围

至少覆盖四类报告夹具：

1. 单一 Skill，作者提供明确默认调用语。
2. 单一 Skill，只能根据触发描述整理推荐说法。
3. 主 Skill 包含一个可直接调用和一个自动调用的子 Skill。
4. 存在关联线索但无法确认子 Skill 关系。

同时验证：

- 当前应用直接兼容、需要改造和无法确认三种状态。
- 复制按钮成功、失败、键盘操作及无 JavaScript 回退。
- 320px、768px、1024px 和 1440px 下无横向溢出。
- 打印样式能够读到全部调用信息。
- 现有触发表格仍包含匹配、信息不足和不触发示例。

## 不包含

- 不自动安装或运行目标 Skill。
- 不执行子 Skill 来证明调用关系。
- 不替用户向任何应用发送调用语。
- 不根据普通目录结构猜测子 Skill。
- 不把全部触发示例重复到调用章节。
- 不改变用户产物默认只保留在本地的规则。
