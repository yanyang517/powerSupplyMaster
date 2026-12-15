# Python 客户端集成指南（PsuClient）

面向把 SCPI 电源控制接入**其他 Python 项目**的开发者。本文只讲如何复用仓库里的协议客户端 `PsuClient`，不覆盖 GUI 操作，也不涉及 AI/MCP 接入（那部分见 [MCP 接入指南](mcp_integration.md)）。

`PsuClient` 位于 [`packages/psu-mcp/psu_mcp/psu_client.py`](../packages/psu-mcp/psu_mcp/psu_client.py)，只依赖 Python 标准库，不导入主仓库的 `src/` 模块。它负责：

- TCP 长连接与 4 字节大端长度前缀 + UTF-8 JSON 帧的封包/解包；
- 每条连接建立后自动发送 `login` 握手；
- `request_id` 校验、响应长度上限、超时控制；
- 只读命令传输失败后重连并重试一次；写命令失败后**不重试**，避免对已下发的设备操作重复执行。

## 1. 选哪种接入方式

| 需求 | 推荐方式 | 说明 |
|---|---|---|
| 在自己的 Python 程序里读写电源 | 直接用 `PsuClient` | 本文主线，见 [`examples/psu_client_example.py`](../examples/psu_client_example.py) |
| 让 AI 客户端（Qoder / Claude Desktop 等）控制电源 | 用 `psu-mcp` MCP 桥 | 不需要写代码，配置见 [mcp_integration.md](mcp_integration.md) |
| 用非 Python 语言接入 | 自行实现协议 | 契约见 [`src/server/protocal/protocal.py`](../src/server/protocal/protocal.py)，帧格式为 `uint32 大端长度 + UTF-8 JSON` |
| 只是想验证协议是否连通 | 参考 `EchoRequest` / `echo` 命令 | `src/server/test_client.py` 是 pytest 集成测试，不是应用示例 |

## 2. 前置条件

1. Python ≥ 3.10。
2. powerSupplyMaster 常驻运行，默认监听 `127.0.0.1:18888`：

   ```bash
   .venv/Scripts/python.exe src/app.py          # GUI 模式
   .venv/Scripts/python.exe src/app.py --no-gui # 无界面模式
   ```

3. **在 GUI 中先完成一次串口连接**。`PsuClient` 只操作已连接的设备，不负责打开/关闭串口。
4. 客户端身份已准入。`client_id` 由客户端自报，登记表是准入名单而非凭据库，详见 [client_access.md](client_access.md)：

   - 已登记：按登记表中的等级生效，申请更高等级会被降格；
   - 未登记且申请 L1/L2：GUI 弹出准入窗，需用户确认（60 秒无人应答按拒绝处理）；
   - 未登记且申请 L0：自动放行并写入登记表；
   - `--no-gui` 模式下 L1/L2 准入一律被拒（`no_approver`），必须事先把条目写进 `config/clients.json`。

   可把示例身份加入登记表：

   ```json
   {
     "schema_version": 1,
     "clients": {
       "my-app": { "tier": "L1", "name": "我的集成项目" }
     }
   }
   ```

5. 理解等级边界：

   | 等级 | 可用命令 |
   |---|---|
   | L0 | 查询类：`setting_query`、`voltage_query`、`current_query`、`on_off_query`、`device_id_query`、`lease_status`、`list_clients` |
   | L1 | L0 + `set_voltage`、`set_current` |
   | L2 | L1 + `set_on_off`、`open_device`、`close_device` |

   外部项目通常只需要 L0/L1；只有要切换输出通断时才申请 L2。串口通断一般仍由 GUI 管理，不建议外部客户端调用 `open_device` / `close_device`。

## 3. 安装与引用

推荐在集成方项目中安装桥包（它同时提供 `PsuClient`）：

```bash
pip install -e D:/git/powerSupplyMaster/packages/psu-mcp
```

然后：

```python
from psu_mcp.psu_client import PsuClient, PsuAccessDeniedError, PsuUnavailableError
```

如果集成方项目不希望引入 `psu-mcp` 的 MCP SDK 依赖，也可以**只复制** `psu_client.py` 一个文件到项目中，它不需要主仓库源码。仓库内的示例脚本还做了一个兜底：未安装时可直接从 `packages/psu-mcp/` 目录导入，便于在本仓库里直接运行。

## 4. 运行示例脚本

示例脚本：[`examples/psu_client_example.py`](../examples/psu_client_example.py)。默认只读状态；传 `--voltage` / `--current` 才下发设定值；只有显式加 `--enable-output` 才会接通输出，并在 `--hold` 秒后自动关闭。

在仓库根目录执行：

```bash
# 1) 只读：读限值、设备标识、当前电压/电流/输出状态
.venv/Scripts/python.exe examples/psu_client_example.py --client-id my-app

# 2) 设定 5 V / 0.5 A，但不接通输出
.venv/Scripts/python.exe examples/psu_client_example.py --client-id my-app --voltage 5 --current 0.5

# 3) 设值并接通输出 2 秒，然后自动关闭（需要 L2）
.venv/Scripts/python.exe examples/psu_client_example.py --client-id my-app --tier L2 --voltage 5 --current 0.5 --enable-output --hold 2
```

典型输出：

```text
服务端限值: 30.0 V / 5.0 A (上位机 0.4.2)
设备标识: RIGOL TECHNOLOGIES,DP832,DP8B...
控制权: 空闲
已设定电压 5.0 V
已设定电流 0.5 A
输出已接通，负载带电；保持 2.0 s
读回: 4.98 V / 0.00 A / 输出=ON
已自动关闭输出
```

脚本启动时会检查 `lease_status`：若控制权由其他 `client_id` 持有，直接退出而不尝试写设备。

## 5. API 速查

### 构造

```python
client = PsuClient(
    host="127.0.0.1",
    port=18888,
    timeout=5.0,            # 单次读写超时
    connection_timeout=5.0, # 建连超时
    client_id="my-app",     # 自报身份，决定准入与租约归属
    tier="L1",              # 申请等级，实际等级以服务端登记表为准
)
```

### 发请求

```python
response = await client.request("voltage_query")
# response -> {"status": "success", "value": 4.98, "request_id": "...", "timestamp": ...}
```

`request(request_type, **fields)` 返回解析后的 `dict`。务必自己检查 `status`：

```python
if response.get("status") != "success":
    raise RuntimeError(response.get("message") or response)
```

常用命令：

| `request_type` | 额外字段 | 等级 | 成功响应关键字段 |
|---|---|---|---|
| `setting_query` | 无 | L0 | `max_voltage`、`max_current`、`version` |
| `device_id_query` | 无 | L0 | `value`（设备标识字符串） |
| `voltage_query` | `cache: bool = False` | L0 | `value`（V） |
| `current_query` | `cache: bool = False` | L0 | `value`（A） |
| `on_off_query` | `cache: bool = False` | L0 | `value`（bool） |
| `lease_status` | 无 | L0 | `holder`、`remaining_seconds` |
| `set_voltage` | `value: float` | L1 | `value` |
| `set_current` | `value: float` | L1 | `value` |
| `set_on_off` | `value: bool` | L2 | 状态字段 |
| `release_lease` | 无 | L0 | 状态字段（仅持有者有效） |

### 异常

| 异常 | 含义 | 处理 |
|---|---|---|
| `PsuAccessDeniedError` | 登录被拒（未登记且无人批准、等级不足、无界面模式） | 检查 `config/clients.json` 或在 GUI 中准入 |
| `PsuUnavailableError` | 应用未运行、连接中断或重试后仍失败 | 启动/检查 powerSupplyMaster 与网络 |
| `PsuProtocolError` | 帧无法解析或 `request_id` 不匹配 | 通常是版本不匹配或线路异常；`request()` 多会转成 `PsuUnavailableError` |

## 6. 可靠性与安全约定

- **先读限值再写值**：`--max-voltage` / `--max-current` 由服务端强制（默认 30 V / 5 A），GUI、TCP、AI 共用同一套上限。先调用 `setting_query` 可给出更友好的提示。
- **写命令不重放**：`set_voltage`、`set_current`、`set_on_off` 超时或协议失败后直接抛错，不自动重试；应用侧如需重试，必须先确认设备状态。
- **控制权独占**：同一时刻只有一个 `client_id` 能写设备，归属按 `client_id` 而非连接；写成功后续期，默认闲置 120 秒后释放。他人持有时写请求返回 `controlled_by_other`。
- **接通输出要谨慎**：`set_on_off(value=True)` 会让负载立即带电。示例脚本只在显式 `--enable-output` 时执行，并在 `finally` 中尝试关闭。
- **没有公开 `close()`**：当前版本用 `await client._drop_connection()` 清理连接（私有方法）；长驻进程复用同一个 `PsuClient` 实例即可。
- **不要共享一个 `client_id` 给多个进程**：控制权与准入都按 `client_id` 归属，重复身份会互相抢租约。MCP 桥默认用 `mcp-bridge`，你的项目应换一个名字。

## 7. 常见错误

| 提示 / `reason` | 含义 | 处理 |
|---|---|---|
| `电源控制应用未运行` / `PsuUnavailableError` | 连不上 `127.0.0.1:18888` | 启动 powerSupplyMaster；跨机需显式 `--listen` 且仅限隔离可信网络 |
| `device not connected` | 服务在跑但串口未开 | 在 GUI 中选择串口并连接 |
| `no_approver` | `--no-gui` 下申请 L1/L2 | 预先写登记表，或带界面准入一次 |
| `insufficient_tier` | 命令等级高于生效等级 | 在登记表中提高该 `client_id` 的等级 |
| `controlled_by_other` | 控制权被他人持有 | 等租约到期、请对方 `release_lease`，或请用户在面板吊销 |
| `voltage/current ... out of allowed range` | 超过服务端安全限值 | 按 `setting_query` 返回的范围调整 |
| `request_id mismatch` | 响应与请求不匹配 | 检查服务端版本/线路，避免旧版协议实现 |

## 8. 相关文件

- [README.md](../README.md) — 项目总览与快速开始
- [client_access.md](client_access.md) — 准入、等级、控制权完整语义
- [mcp_integration.md](mcp_integration.md) — AI/MCP 接入
- [`packages/psu-mcp/psu_mcp/psu_client.py`](../packages/psu-mcp/psu_mcp/psu_client.py) — 客户端实现
- [`examples/psu_client_example.py`](../examples/psu_client_example.py) — 可直接运行的示例脚本
- [`src/server/protocal/protocal.py`](../src/server/protocal/protocal.py) — 请求/响应契约（非 Python 语言参考）
