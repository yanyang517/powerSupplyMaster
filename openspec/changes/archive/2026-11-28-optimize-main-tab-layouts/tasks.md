# Tasks

## 1. 实施准备

- [x] 1.1 从包含本 change 规划产物的基线建立独立 git worktree 与功能分支，不在主工作区直接实施；验证 `git worktree list` 显示新工作目录，且工作目录内 `openspec status --change optimize-main-tab-layouts` 能读取本 change。
- [x] 1.2 在实施前运行目标 UI 基线测试 `QT_QPA_PLATFORM=offscreen .venv/Scripts/python.exe -m pytest src/views/test_main_window_icons.py src/views/test_version_display.py src/views/test_live_curve_window.py src/views/test_client_access.py src/views/test_record_panel.py src/views/test_window_geometry.py -q`；验证命令完成并记录既有失败，后续不得引入新失败。

## 2. 固定页序与统一外层布局

- [x] 2.1 修改 `src/views/main_window.py` 的 `_mount_record_tab()`，把记录页插入到关于页之前，保留 `objectName`、页签文字和图标刷新时序；验证启动后页序为「控制面板、波形、客户端、悬浮窗、记录、关于」。
- [x] 2.2 在 `src/views/test_main_window_layout.py` 中建立无串口依赖的窗口 fixture，并添加精确页序、关于页末位、每页文字与图标的回归测试；验证新测试在离屏平台通过。
- [x] 2.3 在 `src/views/ui/mainWindow_ui.py` 中为波形、客户端和悬浮窗外层布局统一 `12` 像素页边距与 `8` 像素间距，移除客户端页绝对坐标及不再使用的 `QRect` 导入；验证四个非控制面板页的外层布局参数一致且客户端分组框由布局管理。

## 3. 各标签页响应式布局

- [x] 3.1 为客户端页建立「客户端管理、在线客户端列表」垂直布局，让列表分组获得剩余高度；添加默认与 `1000x700` 尺寸下的包含关系、控件不重叠及列表随窗口放大而增长的测试，验证 `test_client_access.py` 与新布局测试同时通过。
- [x] 3.2 让波形页分组框占满剩余高度，两张实时图表以等 stretch 和 `Expanding` 尺寸策略共享空间；添加默认禁用状态、双图表可见及放大后高度增长的测试，验证 `test_live_curve_window.py` 与新布局测试同时通过。
- [x] 3.3 整理悬浮窗设置页的嵌套边距、间距和 stretch，使电压/电流分组等分宽度、通用设置左对齐，并移除外层底部 spacer；添加控件包含关系、宽度变化不重叠及 `groupBox_5` 可勾选属性保持的测试，验证不新增任何信号槽或设备行为。
- [x] 3.4 移除记录页固定 `[300, 620]` 分隔器尺寸，设置 `1:2` stretch，并在首次 `showEvent` 按实际宽度分配一次；添加默认尺寸两侧均可见、首次分配比例、放大后复看区增长及用户拖动后不被重置的测试，验证 `test_record_panel.py` 与新布局测试同时通过。

## 4. 集成与视觉验收

- [x] 4.1 运行完整离屏 UI 测试 `QT_QPA_PLATFORM=offscreen .venv/Scripts/python.exe -m pytest src/views -q`；验证全部通过且无新增失败。
- [x] 4.2 在离屏窗口下分别以 `591x622` 和 `1000x700` 抓取波形、客户端、悬浮窗、记录页截图并人工检查；验证无控件重叠、主要文字截断或浅色底板残留，间距与对齐符合规范，截图存放在临时目录而非仓库。
- [x] 4.3 使用独立监听地址启动真实桌面应用 `.venv/Scripts/python.exe src/app.py --no-update-check --listen 127.0.0.2`，逐个切换四个非控制面板页并在默认/放大尺寸间调整；验证页序稳定、关于页始终在最后、布局随窗口变化且既有控件行为不变，检查后正常关闭应用。
- [x] 4.4 运行 `openspec validate optimize-main-tab-layouts --strict` 并检查最终 diff；验证规划产物校验通过，代码改动仅限布局、页序和对应测试，不包含业务逻辑、主题、依赖或 `.ui` 文件变更。

## Workflow follow-up

- 规划与实施结果经评审后，使用 `git merge --no-ff` 合入 `master`，保留合并提交。
- 合并后确认工作区状态与页序 smoke test；如需归档 change，再显式执行 archive 流程。
