# mcp-bridge-packaging Specification

## Purpose

定义 psu-mcp 独立安装包的可安装性、启动入口、依赖边界与离线发布渠道的行为契约，使 MCP 桥接入者无需获取或理解 powerSupplyMaster 源码。

## Requirements

### Requirement: 安装后单命令启动
psu-mcp 包安装后 SHALL 提供名为 `psu-mcp` 的命令行入口（等价于 `python -m psu_mcp`），启动即进入 stdio MCP server 循环。AI 客户端配置 MUST 只需要 command（及可选 args），不再要求 cwd、PYTHONPATH 或指向源码仓库的路径。

#### Scenario: 干净环境安装并启动
- **WHEN** 在仅有 Python ≥ 3.10 的干净环境安装 psu-mcp 后运行 `psu-mcp`
- **THEN** 进程正常启动并响应 MCP initialize 与 tools/list，返回与源码方式一致的 4 个工具（get_status/set_voltage/set_current/set_output）

#### Scenario: 独立机器接入
- **WHEN** 使用者机器上没有 powerSupplyMaster 源码仓库、但局域网内 app 与设备就绪
- **THEN** 按文档配置 MCP 客户端后即可完成读状态与设定操作

### Requirement: 依赖边界
psu-mcp 的运行时依赖 MUST 仅限官方 `mcp` SDK 及其传递依赖；MUST NOT 依赖 GUI（PySide6/qasync）、串口（pyserial）或 powerSupplyMaster 仓库内任何其他模块。

#### Scenario: 依赖审查
- **WHEN** 检查包的 pyproject 安装元数据
- **THEN** 直接运行时依赖仅 `mcp`，安装过程不拉取 GUI/串口类包

### Requirement: 离线 wheel 篮子安装
系统 SHALL 提供构建流程，一次性产出包含 psu-mcp wheel 与其完整第三方依赖闭包的"离线篮子"目录；该渠道 SHALL 是对外提供的唯一安装渠道（不提供 GitHub 直装与公开 PyPI 发布）。目标机 SHALL 能以 `pip install --no-index --find-links=<篮子目录>` 在无外网条件下完成安装并满足启动要求。

#### Scenario: 断网安装
- **WHEN** 在无外网的机器上用离线篮子完成 pip 安装
- **THEN** `psu-mcp` 命令可用且 MCP 握手成功，全程无网络访问 PyPI

### Requirement: 单一权威代码源与兼容承诺
打包后 packages/psu-mcp SHALL 是桥代码的唯一权威来源，仓库内原 `src/mcp_server/` MUST 移除；包的 CHANGELOG MUST 记录协议要求变化，桥对 server 新增的可选消息 SHALL 以"失败即降级"方式使用，不锁死最低 server 版本。

#### Scenario: 旧版 app 搭配新版桥
- **WHEN** 新版 psu-mcp 连接尚不支持某个可选扩展消息的旧版 app
- **THEN** 核心 4 个工具仍可用，扩展信息降级省略，不报致命错误
