# Proposal

## Why

主窗口的非控制面板标签页存在固定坐标、初始尺寸与默认窗口不匹配以及 stretch 策略不一致等问题，缩放窗口时容易出现分组框不跟随、图表空间分配不合理和控件拥挤。「关于」页目前在运行时追加的「记录」页之前，信息架构上也不够自然，需要将其稳定放在最后。

## What Changes

- 明确主窗口页序为「控制面板、波形、客户端、悬浮窗、记录、关于」，并保证「关于」始终为最后一页。
- 将客户端页从绝对坐标布局改为响应式布局，使客户端管理、在线客户端列表及吊销操作随窗口尺寸合理排列。
- 统一波形、客户端、悬浮窗和记录页的页边距、分组间距、尺寸策略与剩余空间分配，在默认及放大窗口下保持层级清晰、控件不重叠且主要操作可达。
- 调整记录页水平分隔器的初始分配，使其基于当前可用宽度而不是固定的 `300 + 620` 像素，保留会话列表、状态区、双曲线复看及既有交互。
- 保持控制面板、关于页内容、设备控制、采样、记录、客户端权限和悬浮窗行为不变；本次不新增功能或改变业务语义。
- 增加页序、布局结构、尺寸适配和 objectName 契约的回归测试。

## Capabilities

### New Capabilities

- `ui/main-window-layout`: 约定主窗口标签页的固定顺序、关于页末位、非控制面板页的响应式布局与跨尺寸可用性。

### Modified Capabilities

无。现有 `ui/live-curve`、`recording/history-review`、`ui/floating-window` 与 `ui/window-geometry` 的功能行为保持不变，本变更只新增独立的界面布局契约。

## Impact

- 主要影响 `src/views/ui/mainWindow_ui.py` 中波形、客户端和悬浮窗页的基础布局，以及 `src/views/main_window.py` 的记录页挂载顺序。
- `src/views/record_panel.py` 需要调整分隔器初始尺寸与空间分配，但不改变记录、载入、缩放、悬停和还原逻辑。
- `src/views/access_panel.py` 保留现有业务逻辑，仅使其父级布局能够正确管理两个分组框。
- 测试将覆盖 `src/views/test_main_window_icons.py`、`test_version_display.py`、`test_live_curve_window.py`、`test_client_access.py`、`test_record_panel.py` 及窗口几何相关回归。
- 不修改 Presenter、设备协议、服务端、记录格式、依赖或 `.ui` 文件。
- 本次仅创建规划产物。实施阶段 MUST 从最新 `master` 在独立 git worktree 和功能分支中进行，完成后使用 `git merge --no-ff` 合入。
