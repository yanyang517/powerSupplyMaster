# Proposal

## Why

悬浮窗仍是早期独立观感：电压/电流标签在窗口逻辑中硬编码蓝/青色，`QGroupBox` 会继承主窗口的边框与留白，输出关闭时又用 `OFF` 挤占电流读数，信息层级和状态表达都不够清晰。本次把它纳入既有恒定深色主题，改成紧凑、精致且不会误读的桌面读数卡。

## What Changes

- 重做悬浮窗的深色卡片视觉：统一使用主题 token，明确背景、描边、圆角、读数、单位与弱化标签的层级，移除窗口逻辑中的硬编码颜色。
- 允许调整卡片尺寸与布局，为电压、电流增加小型语义标签，并增加独立的输出状态区域。
- 输出状态以 `ON`、`OFF`、`未知` 独立呈现；电流读数 SHALL 始终显示采样值，不再被 `OFF` 替换。
- 采样失效时继续显示 `-- V` / `-- A`，并与输出状态区分；恢复后显示最近一次成功采样值。
- 保留无边框、置顶、透明度与悬停增强、拖拽、双击信号、右键菜单及其三态输出门控。
- 悬浮窗仍采用界面固定的默认尺寸；历史配置只保存位置，并按新尺寸执行默认布局与越界恢复。

## Capabilities

### New Capabilities

- `ui/floating-window`: 约定悬浮窗的深色读数卡布局、信息层级、输出状态表达、采样失效提示，以及美化过程中必须保留的窗口交互。

### Modified Capabilities

无。`ui/window-geometry` 已允许界面固定尺寸变化，`ui/output-control` 与 `ui/icon-system` 的既有行为继续保留，不需要改变其要求。

## Impact

- 主要修改 `src/views/ui/floating_classic_ui.py` 的布局与语义控件，以及 `src/views/floating_window.py` 的状态渲染。
- 在 `src/views/theme.py` 增加悬浮窗专属、按 objectName 限定的样式，避免影响主窗口同名或同类型控件。
- 更新悬浮窗行为、窗口几何、现有读数与 stale 回归测试；补充离屏截图用于检查布局和视觉层级。
- 不修改设备通信、Presenter、输出控制链路、记录功能或依赖。
- 实施 MUST 在独立 git worktree 与功能分支中进行，完成后以 `git merge --no-ff` 合入 `master`。
