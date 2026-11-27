# Proposal

## Why

实时波形已经声明支持 Ctrl / Shift + 滚轮分轴缩放，但用户在桌面窗口实际操作仍无法缩放坐标轴。现有离屏测试通过只能证明合成 `QWheelEvent` 的代码路径，不能证明真实鼠标/触摸板事件可靠。实施中已修复 viewport/chart 坐标转换并兼容 `pixelDelta`，但真实桌面 Ctrl / Shift + 滚轮仍未通过验收，因此按用户授权改为以鼠标框选作为可靠缩放入口。

## What Changes

- 修复实时电压、电流图表对 Ctrl / Shift + 纵向滚轮事件的处理，使鼠标位于绘图区且波形已启用、已有采样点时，目标轴能够按修饰键缩放；该路径保留作辅助，但不再作为桌面可用性的唯一验收依据。
- 新增左键拖拽矩形框选缩放：在绘图区内拖出有效矩形后，同时放大横轴和纵轴到框选范围；横轴自动跟随暂停，电流图与电压图保持独立，双击恢复默认视图。
- 统一实时图表视口坐标到 chart 场景坐标、绘图区和数据坐标的转换，消除不同窗口布局或坐标偏移下的命中与锚点误差。
- 兼容由 `pixelDelta` 提供、`angleDelta` 为零的纵向滚轮输入，同时保留现有 Ctrl 优先、分轴缩放、1.2 级进、边界限制和普通滚轮回退规则。
- 补充组件与真实主窗口事件路径回归测试，覆盖框选、窗口边框/布局偏移、无效/禁用/空图表、仅有像素增量、自动跟随、双击复位和提示隐藏。
- 不改变历史记录图的框选缩放、采样与记录行为、读数或设备通信。

## Capabilities

### New Capabilities

无。

### Modified Capabilities

- `ui/live-curve`: 新增可靠的鼠标框选缩放契约，并保留修饰键滚轮分轴缩放作为辅助输入。

## Impact

- 主要代码：`src/views/live_chart_view.py`。
- 回归测试：`src/views/test_live_curve_window.py`，必要时调整其中合成滚轮事件的辅助函数。
- 行为规格：`openspec/specs/ui/live-curve/spec.md`。
- 不新增依赖，不修改串口、MCP、记录存储或历史图表代码。
- 实施 MUST 在独立 git worktree 和修复分支中进行；完成后按项目约束以 `git merge --no-ff` 合入 `master`。
