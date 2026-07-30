# Explain Skill 引导式访谈消息播放设计

日期：2026-07-30

状态：待实现

## 背景

`guided_interview` 已经使用左侧提问、右侧结果的对话气泡，但所有消息仍同时出现。用户可以看出双方位置，却不容易感知“询问一项、得到一项、资料逐步积累”的发生顺序。

## 目标

- 用一次短动画模拟消息逐条发送。
- 让左侧提问、右侧结果和“已经收集”记录按同一节奏出现。
- 动画进入视口后只自动播放一次。
- 提供轻量的“重播对话”按钮。
- 无 JavaScript、旧浏览器或减少动态效果环境仍显示完整内容。
- 规则适用于以后所有 `guided_interview` 场景。

## 不做什么

- 不循环播放。
- 不为其他五种场景类型自动添加动画。
- 不逐字打字，不模拟输入光标或网络延迟。
- 不使用音效、弹跳、发光或大幅位移。
- 不改变报告 JSON 数据结构。
- 不依赖外部动画库。

## 播放顺序

每个 exchange 依次完成三个视觉动作：

1. 左侧提问气泡出现。
2. 约 300 毫秒后，右侧结果气泡出现。
3. 约 200 毫秒后，右侧“已经收集”面板显示对应记录。

下一组 exchange 在当前组开始后约 850 毫秒启动。四组对话总时长约为 3.5-4 秒。

单个元素使用约 220 毫秒的过渡，只改变：

- `opacity`
- `transform: translateY(...)`

不改变宽度、高度或网格位置，避免页面跳动。

## 触发方式

### 自动播放

- 仅当 `guided_interview` 至少约三分之一进入视口时开始。
- 使用 `IntersectionObserver`，不监听滚动事件。
- 每个场景实例只自动播放一次。
- 滚出视口再回来不会自动重播。

### 手动重播

- 在对话列顶部右侧显示“重播对话”按钮。
- 点击后清除当前播放计时器，将所有消息恢复为待播放状态，然后立即重新播放。
- 重播不会滚动页面或移动焦点。
- 动画结束后按钮保持可用。

## HTML 结构

`guided_interview` 的对话列增加一层容器：

```html
<div class="scene-interview-conversation" data-scene-playback>
  <div class="scene-interview-controls">
    <button type="button" data-scene-replay hidden>重播对话</button>
  </div>
  <ol class="scene-interview-chat">
    <li class="scene-interview-exchange" data-scene-exchange>
      <div class="scene-interview-question" data-scene-message="question">...</div>
      <div class="scene-interview-answer" data-scene-message="answer">...</div>
    </li>
  </ol>
</div>
```

“已经收集”条目增加与 exchange 对应的序号：

```html
<li data-scene-collected-item data-scene-index="1">...</li>
```

DOM 中始终保留所有文本，动画只改变视觉状态。

## 状态模型

### 默认状态

- 所有消息和收集记录可见。
- 重播按钮使用 `hidden`。
- 无 JavaScript 时报告完整可读。

### 可播放状态

脚本确认以下条件后启用动画：

- 存在 `IntersectionObserver`
- 用户未启用 `prefers-reduced-motion: reduce`
- 对话中至少存在一组消息

启用后：

- 对话容器获得 `is-playback-ready`。
- 消息和收集记录获得待播放状态。
- 重播按钮取消 `hidden`。
- 元素仍占据原有空间，只将透明度降为零并轻微下移。

### 播放状态

- 当前出现的元素获得 `is-visible`。
- 播放结束后容器获得 `is-playback-complete`。
- 多次快速点击重播时，先取消上一轮所有未完成计时器。

## 无障碍与降级

- 不使用 `aria-live`，避免屏幕阅读器把页面中已经存在的内容再次连续朗读。
- 重播按钮保留清晰的键盘焦点和至少 40px 的点击高度。
- `prefers-reduced-motion: reduce` 下所有内容直接显示，重播按钮保持隐藏。
- `IntersectionObserver` 不可用时直接显示全部内容。
- JavaScript 出错前，HTML 本身仍包含完整内容。
- 打印时所有内容始终显示，隐藏重播按钮。

## 视觉规则

- 提问从下方约 8px 淡入。
- 结果从下方约 8px 淡入，不使用左右飞入。
- 收集记录使用相同的轻微淡入，避免右侧面板抢夺注意力。
- 不添加新的外边框、阴影或强调色。
- 使用现有中性色、圆角和按钮焦点样式。
- 动画完成后页面视觉与当前静态版本一致。

## 构建与脚本

### 生成器

`render_guided_interview` 为消息、exchange、收集记录和重播按钮输出稳定的数据属性。

### 模板脚本

模板为每个 `[data-scene-playback]` 建立独立控制器：

- 收集消息和对应记录。
- 管理计时器列表。
- 提供 `reset`、`play` 和 `complete`。
- 使用一个 `IntersectionObserver` 触发首次播放。
- 重播按钮调用当前实例的 `reset` 和 `play`。

### 模板样式

- 只在 `.js`、`.is-playback-ready` 且元素未 `.is-visible` 时隐藏元素。
- 使用统一过渡时长和缓动。
- 在减少动态效果和打印媒体查询中强制显示所有元素。

## 验证

### 自动测试

- `guided_interview` 输出重播按钮、消息数据属性和收集记录索引。
- 其他场景不输出消息播放控件。
- 模板包含 `IntersectionObserver`，不使用滚动监听。
- 模板包含清除旧计时器的逻辑。
- 模板包含减少动态效果和打印降级。
- 无 JavaScript 的静态 HTML 仍包含全部对话文本。
- HTML 校验器要求提问、结果和收集记录数量对应。

### 示例报告

- 重建 Explain Skill 示例。
- 重建 Bazi Skill 示例。
- 验证进入 Bazi 访谈场景后逐组播放。
- 验证重播按钮可重复播放。
- 验证 680px 与桌面宽度下布局不变形。

## 成功标准

- 用户能直观看出“问一个问题、得到一个结果、资料多一项”的顺序。
- 动画总时长不超过约 4 秒。
- 动画不会循环或打断后续阅读。
- 关闭 JavaScript 或减少动态效果时不丢失任何内容。
- 生成结果仍是可离线打开的单文件 HTML。
