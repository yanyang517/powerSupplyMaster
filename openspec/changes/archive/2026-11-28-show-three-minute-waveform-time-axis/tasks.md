# Tasks

## 1. 采样时间戳接线

- [x] 1.1 在 Presenter 成功取得电压、电流后生成一次毫秒时间戳，并同时传给记录器与两个视图更新方法；验证记录接线测试通过，且每周期设备读取次数不增加。运行 `QT_QPA_PLATFORM=offscreen .venv/Scripts/python.exe -m pytest src/presenter/test_recording_wiring.py -q`。
- [x] 1.2 为 `MainWindow.update_voltage()`、`update_current()` 增加可选采样时间戳并保持旧调用兼容；验证显式时间戳能原样进入波形数据。运行 `QT_QPA_PLATFORM=offscreen .venv/Scripts/python.exe -m pytest src/views/test_live_curve_window.py -q`。

## 2. 时间轴实时图表

- [x] 2.1 为 `LiveChartView` 增加时间轴模式，使用 `QDateTimeAxis`、`HH:mm:ss` 格式和 180 秒默认窗口；验证轴标题、格式及启动初期完整窗口。运行 `QT_QPA_PLATFORM=offscreen .venv/Scripts/python.exe -m pytest src/views/test_live_curve_window.py -q`。
- [x] 2.2 实现按时间戳裁剪旧点、自动跟随、时间悬浮提示和时间轴缩放/框选/复位；验证 180 秒边界、稀疏采样、暂停跟随和双击恢复。运行 `QT_QPA_PLATFORM=offscreen .venv/Scripts/python.exe -m pytest src/views/test_live_curve_window.py -q`。

## 3. 主窗口波形页接入

- [x] 3.1 将电压、电流图表切换为 180 秒时间轴，维护带时间戳的滚动数据并确保一次采集的两条曲线横向对齐；验证不再使用 100 点序号窗口。运行 `QT_QPA_PLATFORM=offscreen .venv/Scripts/python.exe -m pytest src/views/test_live_curve_window.py -q`。
- [x] 3.2 更新真实主窗口布局下的滚轮、框选、双击、波形开关和悬浮提示回归测试；验证交互不改变读数、计数和记录行为。运行 `QT_QPA_PLATFORM=offscreen .venv/Scripts/python.exe -m pytest src/views/test_live_curve_window.py -q`。

## 4. 集成验证

- [x] 4.1 运行完整视图离屏测试并确认无回归：`QT_QPA_PLATFORM=offscreen .venv/Scripts/python.exe -m pytest src/views -q`。
- [x] 4.2 运行 OpenSpec 校验并检查变更差异：`openspec validate show-three-minute-waveform-time-axis --strict`，随后执行 `git diff --check` 和 `git status --short`。

## Workflow follow-up

- 实现与验证完成后，按 OpenSpec 流程归档本变更。
- 将工作分支以 `git merge --no-ff` 合入 `master`，保留合并提交。
