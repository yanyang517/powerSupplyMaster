# Tasks

## 1. 工作树与视觉基线

- [x] 1.1 确认当前位于 `feature/beautify-floating-window` 工作树，检查未提交文件并将最新 `master` 同步到该分支；以 `git branch --show-current`、`git status --short` 和 `git merge-base --is-ancestor master HEAD` 验证，不在主工作区修改代码。
- [x] 1.2 在修改应用代码前生成正常读数、输出关闭、采样失效三种状态的基线离屏截图；确认三张截图已保存到工作树内的临时目录并可人工查看，不把临时截图作为二进制资产提交。

## 2. 卡片布局与几何兼容

- [x] 2.1 在 `src/views/floating_window.py` 定义单一默认尺寸常量 352×104，并重构 `src/views/ui/floating_classic_ui.py` 为顶部输出状态行、底部双读数列和分隔线；保留 `voltage_label` / `current_label` objectName，验证实例尺寸固定且卡片没有 `QGroupBox` 标题留白。
- [x] 2.2 新增“电压”“电流”“输出”语义标签和状态标签，设置 Python 侧字号、对齐与布局边距；新增布局测试断言标签文本、读数单位、固定尺寸以及各控件矩形完整位于卡片内，运行 `QT_QPA_PLATFORM=offscreen .venv/Scripts/python.exe -m pytest src/views/test_floating_window.py -q` 验证。
- [x] 2.3 更新 `src/views/test_window_geometry.py` 的尺寸期望为引用默认常量，并覆盖旧位置记录、小屏默认布局与部分越界钳制；运行 `QT_QPA_PLATFORM=offscreen .venv/Scripts/python.exe -m pytest src/views/test_window_geometry.py -q` 验证，确认几何文件结构未变。

## 3. 主题与圆角卡片

- [x] 3.1 在 `src/views/theme.py` 增加由既有 token 插值的悬浮窗样式模板，全部选择器限定在 `floating_window` / `floating_card` 作用域内；移除 `FloatingWindow` 内联颜色，设置透明顶层与圆角中央卡片，运行 `QT_QPA_PLATFORM=offscreen .venv/Scripts/python.exe -m pytest src/views/test_theme.py -q` 验证且主窗口样式断言保持通过。
- [x] 3.2 在 `test_theme.py` 增加悬浮窗选择器、父级作用域、三态属性和无字面色值断言；在悬浮窗测试中显式应用生产 Fusion、palette 与 `build_qss('dark')`，验证正常、ON、OFF、UNKNOWN 四种离屏渲染均无矩形残边，并生成对应截图供查看。

## 4. 状态渲染与交互保持

- [x] 4.1 将输出状态渲染与电压、电流读数渲染拆开：初始显示“未知”，ON/OFF/UNKNOWN 使用独立状态胶囊与 `outputState` 属性，属性变化后重新 polish；新增测试覆盖状态循环、颜色更新、输出关闭后电流仍显示 `0.42 A`，运行 `QT_QPA_PLATFORM=offscreen .venv/Scripts/python.exe -m pytest src/views/test_floating_window.py -q` 验证。
- [x] 4.2 保持 stale 期间两个读数为 `-- V` / `-- A`、内部继续接收迟到采样、恢复后显示最近成功值且输出胶囊不变；扩充 `src/views/test_live_curve_window.py` 的 stale 与读数断言并运行该文件测试验证。
- [x] 4.3 将默认不透明度设为 92%，悬停增加 8 个百分点并封顶，保留 `update_transparency()` 的 0–100 设置与移出恢复；新增悬停/设置值测试，并验证无边框、置顶、左键拖动、双击信号和窗口图标行为未变。
- [x] 4.4 保持右键菜单三项动作、图标和输出门控，确认美化没有新增设备控制入口；运行 `QT_QPA_PLATFORM=offscreen .venv/Scripts/python.exe -m pytest src/views/test_floating_actions.py src/views/test_connection_state.py src/test_app_startup.py -q` 验证。

## 5. 集成与验收

- [x] 5.1 在 100%、125%、150% 缩放环境分别渲染最长常见读数、UNKNOWN 与 stale 状态；确认文字和单位无截断、控件无重叠、四角背景透明，并保存对照截图，发现偏差时仅调整布局常量后重跑相关测试。
- [x] 5.2 运行全部视图离屏测试 `QT_QPA_PLATFORM=offscreen .venv/Scripts/python.exe -m pytest src/views -q`，确认现有菜单、连接状态、波形、几何和主题测试全部通过。
- [x] 5.3 在真实 Windows 桌面启动应用，不执行设备输出切换，人工验证卡片四角、深色层级、置顶、悬停、拖动、双击、右键菜单和 UNKNOWN 禁用态；确认主窗口读数与布局无回归，并记录实际 Qt/PySide 版本。
- [x] 5.4 运行 `openspec validate beautify-floating-window --strict` 与 `openspec status --change beautify-floating-window`，确认规划与实现状态完整；检查 `git diff --check` 和最终差异，确保没有依赖、配置文件格式或临时截图进入提交范围。

## Workflow follow-up

- 评审完成后，经用户明确授权再提交功能分支；提交前检查暂存内容，避免纳入密钥、临时截图和无关文件。
- 按项目约束使用 `git merge --no-ff feature/beautify-floating-window` 合入 `master`，保留合并提交，并在汇报中说明实际合并方式。
- 合并与验收完成后归档本 change，并复核归档后的主规格。
