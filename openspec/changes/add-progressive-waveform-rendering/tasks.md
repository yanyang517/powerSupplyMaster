# Tasks

## 1. 独立实施环境

- [x] 1.1 从最新 `master` 建立独立 git worktree，在其中创建分支 `fix/progressive-waveform-rendering`；通过 `git branch --show-current` 和 `git worktree list` 确认不在 `master` 且工程改动位于该 worktree。复用主工作区 `.venv` 的解释器，并在 worktree 根目录运行一次既有实时曲线测试，确认解释器和测试路径可用。

## 2. 实时视图单点更新与动画

- [x] 2.1 在 `src/views/live_chart_view.py` 将图表动画选项改为 `QChart.AnimationOption.NoAnimation`；新增测试断言 `chart().animationOptions()` 为该值，并运行 `python -m pytest src/views/test_live_curve_window.py -q`。
- [x] 2.2 在同一视图新增 `append_point(index, value)`，未满时仅追加一个点，达到窗口宽度时先移除索引 0 的最旧点再追加，并隐藏旧采样提示；新增真实 `QLineSeries` 测试，验证第 1、2、99、100、101 点的数量、顺序、数值和全局序号，以及第 101 点后仅最旧点被移除。运行该测试文件确认通过。

## 3. 主窗口采样入图

- [x] 3.1 修改 `src/views/main_window.py` 的 `_update_chart_data()`，保留显示开关门控，分别对电压和电流调用对应视图的 `append_point()` 与 `follow_latest()`，继续维护并裁剪数值列表和全局计数；删除不再使用的 `_window_points()`。新增哨兵测试，使生产路径上的 `replace_points()` 被调用即失败，并验证两条曲线从 1 点更新到超过 100 点时均不经整段替换。运行该测试文件确认通过。
- [x] 3.2 调整或补充交互回归，覆盖单点更新后提示隐藏、Ctrl 横轴缩放保持视口且继续接收点、Shift 纵轴缩放保持自动跟随、双击复位以及波形关闭和重新开启后的点计数；运行该测试文件中对应的实时曲线、缩放、提示和显示开关用例，确认原有行为未回归。

## 4. 相关模块回归

- [x] 4.1 在 worktree 中运行 `python -m pytest src/views src/presenter -q`，确认视图与 Presenter 测试全部通过，尤其成对采样、读取次数、记录 wiring、显示开关和采集中断提示不受影响；若存在既有基线失败，按项目约定在 `master` 上复跑同一命令并记录差异。
- [x] 4.2 审核最终差异，确认仅修改实时视图、主窗口入图路径和对应测试，未修改 `.ui`、设备协议、服务端、依赖或记录格式；运行 `git diff --check`，确认无空白错误且没有临时渲染图进入变更。

## 5. 离屏视觉验收

- [x] 5.1 使用离屏真实 `LiveChartView` 或 `MainWindow` 生成第 1、2、10、99、100、101 个采样点的临时渲染图；逐帧核对旧曲线持续可见、新点从末端增加、满窗后仅最旧部分移出，且没有先空白再整条生长的过渡。确认临时图未写入仓库，并在本任务中记录实际观察结果。验收记录：首点不在左边界显示标记；2、10、99 点旧曲线持续保留并向右延伸；100 到 101 点仅窗口前移，无空白帧、边界粗线或整条重生。

## 6. 变更校验与交付

- [x] 6.1 在 worktree 中运行 `openspec validate add-progressive-waveform-rendering --strict`，确认提案、规格、设计和任务全部通过严格校验；同时运行 `openspec status --change add-progressive-waveform-rendering`，确认实施所需文件齐备。
- [x] 6.2 完成代码、测试和视觉验收后提交本次变更；在获得用户明确合入授权后，使用 `git merge --no-ff fix/progressive-waveform-rendering` 合入 `master`，通过 `git log --merges -1` 确认保留合并提交，并通过 `git status` 核对主工作区未混入无关文件。验收记录：合并提交 `ed06b2b` 保留两个父提交；主工作区仅保留原有未跟踪文档，未混入本次变更以外的文件。

## Workflow follow-up

- 项目评审要求满足后归档本变更，并确认归档后的 `ui/live-curve` 主规格包含逐点增长与无清空重绘动画要求。
