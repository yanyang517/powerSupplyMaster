# Tasks

## 1. 建立修复环境与失败回归

- [x] 1.1 从 `master` 建立独立 worktree，在其上创建并切换到 `fix/live-chart-wheel-zoom` 分支；用 `git worktree list` 和 `git status --short --branch` 确认未在主工作区直接实施。
- [x] 1.2 调整 `src/views/test_live_curve_window.py` 的滚轮辅助函数，使其通过 chart 图元到场景、视图场景到 viewport 的双向转换生成事件位置，并支持分别指定角度增量和像素增量；运行 `QT_QPA_PLATFORM=offscreen .venv/Scripts/python.exe -m pytest src/views/test_live_curve_window.py -q` 确认既有场景仍通过。
- [x] 1.3 新增仅 `pixelDelta` 的 Ctrl / Shift 缩放用例，以及角度增量和像素增量均为零时不缩放的用例；在修改生产代码前运行测试，确认像素增量用例失败、零增量用例通过，并记录失败断言。
- [x] 1.4 新增 chart 图元场景偏移下的视口坐标映射与鼠标锚点用例，并在实际 `MainWindow` 布局中分别覆盖电压图和电流图的 Ctrl / Shift 滚轮；运行同一测试文件，记录坐标用例在基线实现上的结果。

## 2. 修复实时图表滚轮处理

- [x] 2.1 在 `src/views/live_chart_view.py` 统一视口到场景、场景到 chart 图元的坐标转换，使 `_value_at()` 使用图元局部坐标判断绘图区并计算数据锚点；运行 1.4 新增坐标与主窗口用例，确认目标轴按鼠标位置缩放且非目标轴不变。
- [x] 2.2 为纵向滚轮增加“角度增量优先、像素增量零值回退”的方向归一化，两者均为零时保留父类回退；运行 1.3 新增用例，确认像素输入可缩放、零输入不缩放，且每次有效事件仍只前进一个 1.2 级进。
- [x] 2.3 将采样点提示的屏幕位置计算改为同一套图元到 viewport 的逆向转换；运行 `TestLiveChartTooltip` 相关测试并增加布局/场景偏移下的提示命中用例，确认提示内容、位置和隐藏规则不回归。
- [x] 2.4 保持图表禁用、空序列、普通滚轮、绘图区外、Ctrl 优先、两张图独立、横轴暂停自动跟随、纵轴保持跟随、双击复位和范围边界规则；运行 `TestLiveChartZoom`、`TestLiveChartViewport`、`TestWaveformDisplayToggle` 和 `TestMainWindowChartInteraction`，确认全部通过。
- [x] 2.5 在 `LiveChartView` 新增左键矩形框选：使用透明于鼠标事件的 `QRubberBand`、复用 viewport 到数据坐标映射，有效框选同时缩放双轴并暂停横轴跟随；保持两张图独立，禁用、空序列、绘图区外、单击和过小框选不改变范围，双击复位。
- [x] 2.6 在 `test_live_curve_window.py` 新增框选辅助函数与回归用例，覆盖双轴范围、无效输入、独立图表、提示隐藏、自动跟随、复位以及真实 `MainWindow` 布局中的两张实时图表；运行实时曲线测试文件确认通过。

## 3. 集成与桌面验收

- [x] 3.1 运行 `QT_QPA_PLATFORM=offscreen .venv/Scripts/python.exe -m pytest src/views/test_live_curve_window.py -q`，确认实时曲线全部测试通过且无新增失败。
- [x] 3.2 运行 `QT_QPA_PLATFORM=offscreen .venv/Scripts/python.exe -m pytest src/views -q`，确认完整视图离屏套件通过；核对采样、记录、悬浮窗和设备控制相关测试无回归。
- [x] 3.3 在 Windows 桌面启动应用并连接 COM8/COM9 模拟器，勾选“显示波形”产生采样，用实际鼠标分别在电压图和电流图绘图区内拖出有效框选；确认双轴缩放、另一图不变。自动化双击注入未形成 Qt `MouseButtonDblClick`，双击复位由组件与主窗口合成事件测试覆盖。
- [x] 3.4 桌面首次拖拽未缩放时，使用临时诊断记录按下/释放位置、启用状态、序列点数和数据坐标命中；定位为起点落在图表标题区（`_value_at()` 返回 `None`），改为绘图区内拖拽后两张图均成功。验收后删除诊断代码。
- [x] 3.5 运行 `openspec validate fix-live-chart-wheel-zoom --strict`，确认提案、规格增量、设计和任务格式有效。

## 4. 审阅与合并

- [x] 4.1 审阅 worktree 差异，确认仅包含实时图表、对应测试和 OpenSpec 产物，且无临时诊断、无关格式化或新增依赖；用 `git diff --check` 和 `git status --short` 确认差异整洁。
- [x] 4.2 在修复分支提交后，使用 `git merge --no-ff fix/live-chart-wheel-zoom` 合入 `master`；用 `git log --graph --oneline -5` 确认保留合并提交，并确认工作区无未提交的本次改动。

## Workflow follow-up

- 审阅并满足项目归档条件后，再执行 OpenSpec 归档流程。
