# Proposal

## Why

`add-mcp-server` 落地的 MCP 桥目前只能通过"clone 源码 + 指定仓库 venv + 配 cwd/PYTHONPATH"的方式接入，任何新用户都被迫拉取整个 powerSupplyMaster 仓库及其重依赖（PySide6 等）。桥本身是零项目依赖的纯翻译层，应抽成独立可安装包，让接入方一次 `pip install` 即可使用。

## What Changes

- 将 `src/mcp_server/` 抽取为独立 Python 包 `psu-mcp`（仓库内 `packages/psu-mcp/` 子目录，单一代码源、随仓库演进），自带 `pyproject.toml`，运行时依赖仅官方 `mcp` SDK。
- 提供 console-script 入口 `psu-mcp`（及 `python -m psu_mcp` 等价方式），MCP 客户端配置简化为一行 command，不再需要 cwd/PYTHONPATH。
- 发布渠道（用户已确认，收敛为单一离线渠道）：
  - **离线 wheel 篮子**：`psu-mcp` 构建产物 + `pip download` 抓取的完整依赖闭包，打包为可拷贝目录，目标机 `pip install --no-index --find-links` 全离线安装。
  - 不提供 GitHub 直装与公开 PyPI 发布（git+subdirectory 渠道在细化中确认移除）。
- 版本与协议兼容约定：包版本随桥协议行为记录；桥对 server 的 required 消息集保持向后兼容策略说明。
- powerSupplyMaster 仓库内的 `src/mcp_server/` 原目录在迁移后移除，`doc/mcp_integration.md` 更新为包安装方式（保留源码方式说明）。

## Capabilities

### New Capabilities

- `mcp-bridge-packaging`: psu-mcp 包的安装入口、离线 wheel 篮子单一发布渠道的行为契约、依赖边界（禁止引入 GUI/串口依赖）、版本与协议兼容承诺。

### Modified Capabilities

（无——本 change 不改变 `mcp-bridge` 已归档 spec 的行为要求；工具语义不变。桥代码以合并了 version-info 扩展后的当前 master 为迁移基线。）

## Impact

- 新增：`packages/psu-mcp/`（pyproject.toml + 包代码 + README/CHANGELOG + 构建脚本说明）。
- 移除：`src/mcp_server/`（迁入包内，`mcp_server` 模块名改为 `psu_mcp`）。
- 修改：`doc/mcp_integration.md`（接入配置改为安装后的单行 command）；`requirements.txt` 中 `mcp` 依赖归属调整说明。
- 不影响：SocketServer 协议与 server 端行为、GUI、AI 可见的工具语义（4 个工具名称/参数不变）。
