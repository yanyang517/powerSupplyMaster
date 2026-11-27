# Design

## Context

动机与范围见 proposal.md，行为契约见 `specs/ui/floating-window/spec.md`。

当前 `src/views/floating_window.py` 固定为 407×81，并在构造函数中给两个读数标签写内联颜色；`src/views/ui/floating_classic_ui.py` 用两个 `QGroupBox` 承载读数，因而继承 `src/views/theme.py` 的全局分组框边框和顶部留白。电流标签还兼任输出状态显示，`OFF` 会覆盖电流值。应用已在 `src/app.py` 启动时统一注入 Fusion、深色 palette 与 `build_qss('dark')`，本次沿用该入口，不建立第二套主题机制。

既有测试覆盖右键菜单、三态门控、stale 占位符、窗口位置和图表交互，但没有覆盖悬浮窗自身布局、主题作用域或输出状态与电流读数的独立性。

## Goals / Non-Goals

**Goals:**

- 用既有 token 和 objectName 作用域完成视觉统一，主窗口控件不受影响。
- 让电压、电流、输出状态在同一张固定尺寸卡片内具有稳定层级。
- 把输出状态渲染与读数渲染拆开，并保持 stale 语义不变。
- 让布局、状态、几何和既有交互都有可自动验证的落点。

**Non-Goals:**

- 不修复主窗口“悬浮窗”设置页中尚未接线的字体、颜色和透明度控件。
- 不改变设备通信、输出校准、控制权、录制或波形功能。
- 不新增依赖、图标资产、动画、渐变、阴影或主题切换。
- 不把悬浮窗尺寸变成用户可调项，也不修改几何配置文件格式。

## Decisions

### D1 采用 352×104 的双层读数卡布局

默认逻辑尺寸定为 352×104，在 `FloatingWindow` 中以单一常量设置固定尺寸，UI 构建代码不再重复写死尺寸。卡片内部使用上下两层：

- 顶部为输出状态行，左侧为弱化“输出”标签，右侧为状态胶囊。
- 底部为电压、电流两列，每列上方是“电压”或“电流”小标签，下方是保留单位的读数。
- 两列之间使用细分隔线，卡片内容统一留白。

读数保留 `voltage_label` 与 `current_label` 的 objectName 和完整文本格式；新增 `voltage_caption`、`current_caption`、`output_caption`、`output_status_label` 等语义 objectName。原 `groupBox_3` / `groupBox_4` 仅用于悬浮窗内部布局，改为不带分组框语义的容器和 `QFrame` 分隔线。

对比方案：继续使用横向 `QGroupBox` 并只覆盖样式，会保留不必要的标题边距；把状态塞进电流标签则无法同时表达状态和采样值，均不采用。

### D2 卡片外观全部进入主题层，并用父子作用域隔离

在 `src/views/theme.py` 增加悬浮窗样式模板，由 `build_qss()` 统一输出。顶层窗口使用 `floating_window`，中央卡片使用 `floating_card`；读数选择器写成 `#floating_card #voltage_label` 与 `#floating_card #current_label`，新增标签也限定在卡片内。颜色、边框、圆角、间距和字重从既有 token 派生，Python UI 代码只设置字号、对齐和布局。

移除 `FloatingWindow` 中的两个 `setStyleSheet()` 硬编码颜色。应用启动路径继续使用全局主题注入；测试在创建窗口时显式设置同一套 Fusion、palette 和样式表，避免测试绕过生产主题后得到假阴性。

对比方案：只在悬浮窗内注入完整 `build_qss()` 会重复应用全局规则；继续使用内联样式则无法保证颜色同源，也会重新产生主窗口与悬浮窗两套外观。

### D3 使用透明顶层与圆角中央卡片实现无边框圆角

`FloatingWindow` 设置 `WA_TranslucentBackground`，顶层样式明确透明，由中央 `floating_card` 绘制深色底、描边和圆角。所有子标签保持透明背景，避免矩形子控件盖住圆角外缘。窗口继续保留 `FramelessWindowHint` 与 `WindowStaysOnTopHint`。

Windows 兼容约束：Qt 6.11 在透明顶层窗口被激活时会清除原生 `WS_EX_TOPMOST`，仅靠 Qt flag、`raise_()` 或重设 flags 均无法恢复。`FloatingWindow` 在 Windows 的激活事件后延迟 50ms，通过 `SetWindowPos(HWND_TOPMOST, SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE)` 重新声明置顶；该调用不移动、不调整尺寸，也不抢走焦点，其他平台不走此分支。

对比方案：只给不透明 `QMainWindow` 加圆角 QSS，通常仍会留下矩形系统底色；引入自绘 `QWidget` 能控制像素，但增加绘制代码和状态维护，当前不需要。若 Windows 实测出现圆角撕裂，再在不改变规格的前提下调整中央卡片绘制方式。

### D4 输出状态使用独立文字胶囊和限定作用域的动态属性

状态胶囊文本由 `None → 未知`、`False → OFF`、`True → ON` 映射。使用 `outputState` 属性承载 `unknown` / `off` / `on`，QSS 选择器只匹配 `#floating_card #output_status_label[outputState="..."]`。属性变化后显式执行 `unpolish()` / `polish()`，确保样式立即更新。

三种状态同时具有不同文字，ON 使用 success 色，OFF 使用弱化色，未知使用 danger 色；颜色只是辅助，状态含义不依赖色相。右键菜单仍读取同一份 `output_value`，保持原有下一步动作与禁用规则。

对比方案：用三个互斥标签会增加控件和显隐逻辑；只在 Python 中设置内联颜色会破坏主题同源约束，均不采用。

### D5 读数渲染不再读取输出状态

- `update_output_state()` 只更新状态值、菜单所读状态和状态胶囊，不写电压或电流标签。
- `update_current()` 只要不处于 stale，就始终显示当前采样值。
- `update_stale(True)` 将两个读数改为占位符，但仍保留状态胶囊；失效期间到来的采样继续更新内部值。
- `update_stale(False)` 使用内部电压、电流值恢复读数，不改输出状态。

初始状态显式渲染一次“未知”。这样输出关闭、状态未知和采样中断成为三个可独立观察的事实，避免把设备状态或数据有效期混为一谈。

### D6 默认不透明度改为 92%，保留设置与悬停增强接口

当前构造函数把基线设为 20%，会削弱新卡片的边界和文字层级。本次把默认基线设为 92%，悬停时增加 8 个百分点并封顶 100%，移出后恢复基线；`update_transparency()` 继续接受 0–100 的设定值，并让悬停增强相对于用户设定值计算。

对比方案：保留 20% 基线虽最大化“悬浮”感，但深色卡片在浅色桌面上难以读清；设置为完全不透明则失去既有悬浮窗特征，因此选择高不透明但保留悬停增强的折中值。

### D7 几何逻辑不变，只让默认尺寸使用新常量

`src/views/window_geometry.py` 的配置结构、保存时机、有效性判断和钳制算法不变。测试中的 407×81 期望改为引用悬浮窗默认尺寸常量，并继续覆盖右下角、小屏、旧位置恢复和部分越界。

不使用尺寸迁移：历史文件本来只保存悬浮窗位置，新卡片用当前固定尺寸恢复即可。也不改 `window_geometry.json` 的版本或字段。

## Risks / Trade-offs

- [透明窗口加 QSS 圆角在 Windows 上出现锯齿或矩形残边] → 离屏与真实 Windows 各渲染一次，检查四角 alpha；若失败，仅在中央卡片引入最小自绘，不扩大功能范围。
- [透明顶层被激活后丢失原生置顶标志] → 在 Windows 激活事件后以 `SetWindowPos` 重新声明置顶，并用原生 `GWL_EXSTYLE` 回归测试覆盖“激活前 / 激活后”；不得通过抢焦点或移动窗口来恢复。
- [固定尺寸在高 DPI 或较长读数下发生截断] → 使用 30pt 读数并检查标签 minimumSizeHint；在 100%、125%、150% 缩放环境截图验证，必要时只调整尺寸常量。
- [新增 objectName 样式污染主窗口同名读数] → 所有新增规则限定在 `#floating_card` 下；`test_theme.py` 增加作用域断言。
- [动态属性改了但颜色未刷新] → 状态更新时成对执行 unpolish/polish，并测试 ON→OFF→UNKNOWN→ON 的属性、文字和实际样式。
- [默认不透明度变化被误认为交互回归] → 测试分别覆盖默认值、`update_transparency()`、悬停增量和移出恢复。
- [离屏截图不能代表真实字体和系统合成] → 自动测试之外，必须在 Windows 桌面启动应用，检查圆角、置顶、遮挡、拖拽和右键菜单。
- [测试绕过 `app.py` 导致主题缺失] → 悬浮窗视觉测试显式复用生产 palette 与 `build_qss()`，不复制色值。

## Migration Plan

1. 规划文件已放入独立工作树 `D:/git/wt/beautify-floating-window`，分支为 `feature/beautify-floating-window`；实施前确认该工作树基于最新 `master`，需要时把 `master` 合并进功能分支。
2. 在修改应用代码前，从当前基线生成悬浮窗离屏截图，作为视觉对照。
3. 调整布局、主题样式和状态渲染，再补充行为与视觉回归测试。
4. 运行定向测试、全部视图离屏测试及 OpenSpec 校验；在真实 Windows 桌面完成交互验收。
5. 提交功能分支后，使用 `git merge --no-ff feature/beautify-floating-window` 合入 `master`，保留合并提交。

回滚策略：revert 对应的功能分支合并提交即可。无数据迁移、配置格式变化或外部依赖。

## Open Questions

无。视觉方向、尺寸自由度、默认不透明度和布局边界已确定；实施时仅可在不改变行为契约的前提下微调间距和圆角。
