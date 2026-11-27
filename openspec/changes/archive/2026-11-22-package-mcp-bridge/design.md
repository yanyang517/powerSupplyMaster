# Design

## Context

MCP 桥（原 `src/mcp_server/`）已随 add-mcp-server 合入 master，此后又被两个 change 扩展：
控制端口从 8888 迁到 18888、client_id/tier 登录握手与 L2 准入（e003bdd）、setting_query 上报
应用版本（83a86e3）。本 change 的迁移基线是当前 master 上的桥代码，包含上述全部行为。

当前代码有两处与主仓库源码耦合，独立打包前必须解开：

- `src/mcp_server/psu_client.py:13`：`from server.runtime_config import SERVER_PORT`
  （运行时依赖主仓库包，`pip install` 后无法导入）。
- `src/mcp_server/test_bridge.py`：集成测试直接实例化真实 `SocketServer` 及
  `server.access/registry/session` 等内部模块。

桥的运行时真实依赖只有 `mcp` SDK（tools.py、psu_client.py、__main__.py 的其余 import 均为
stdlib），满足独立小包的前提。

## Goals / Non-Goals

**Goals:**
- AI 客户端使用者无需拉取源码：离线篮子 `pip install` 后一条 `psu-mcp` 命令即可被
  Qoder 等 MCP 客户端配置。
- 主仓库与应用源码是桥的唯一权威代码源；`src/mcp_server/` 不复存在。
- 桥与主应用之间的线上协议兼容承诺有据可查（CHANGELOG + 本文档）。

**Non-Goals:**
- 不改变桥的任何对外行为（4 个工具、限值语义、错误话术、登录握手均保持现状）。
- 不发布到公共 PyPI，也不提供 GitHub git+subdirectory 直装（渠道收敛见 D7）；
  不做签名、私有 index、pip 之外的安装形态（pipx 只是文档层面提及）。
- 不为桥引入配置系统（hosts/ports 仍走命令行参数与环境默认值）。

## Decisions

### D1 仓库内子包目录 `packages/psu-mcp/`，而非独立仓库

- 桥协议与 `src/server/protocal/` 逐字节耦合，同仓才能保证每次协议改动同 PR 检查桥侧；
  独立仓库会立刻产生跨仓同步税。
- 子目录布局不绑死渠道：离线篮子在本仓库内即可构建；若未来恢复 GitHub 直装，
  `#subdirectory=packages/psu-mcp` 天然可用，无需迁移代码。
- 备选：独立仓库（协议漂移风险高，放弃）；主仓库根目录直接放 pyproject（会把应用依赖
  PySide6 等拖进桥的依赖树，放弃）。

### D2 包名 `psu-mcp`，模块名 `psu_mcp`，代码整体平移改名

`src/mcp_server/{__init__,__main__,psu_client,tools}.py` →
`packages/psu-mcp/psu_mcp/` 同名文件，仅做两处机械改动（见 D3、D4）；内部相对导入
（`from .tools import mcp`）不受影响。模块名与目录名不同的原因是 `mcp_server` 语义太泛且
`mcp_server` 易与 SDK 的 `mcp` 包混淆；`psu_mcp` 与 console script `psu-mcp` 对应。

### D3 断开 `SERVER_PORT` 依赖：包内自带默认值

`psu_client.py` 改为 `DEFAULT_HOST = "127.0.0.1"`、`DEFAULT_PORT = 18888` 包内常量。
端口单一事实源仍在主应用 `runtime_config`；两侧一致性由主仓库保留的集成回归测试
（D5）兜底——它同时起真实 SocketServer 和桥客户端，端口对不上会直接失败。
备选：entry-point 反向依赖主仓库（安装物被污染，放弃）；读 app 生成的配置文件
（引入新文件格式，超出需要，放弃）。

### D4 构建 setuptools + 静态依赖声明；console script + `-m` 双入口

- `pyproject.toml` + `setuptools.build_meta`：桥只有 4 个源文件，无需 hatch/flit 等新工具。
- `[project.scripts] psu-mcp = "psu_mcp.__main__:main"`；`__main__.py` 提供可调用的
  `main()`（现在直接执行 `mcp.run`），保证 `psu-mcp` 与 `python -m psu_mcp` 等价。
- `dependencies = ["mcp==2.3.0"]`：钉死到实测通过的版本；MCP SDK 2.x 已有多次破坏性改名
  （fastmcp→mcpserver），浮动的 `>=` 会把用户装进未验证的 API。升版走改包+换 wheel 的
  正式流程，代价可控。
- 版本单一来源：`psu_mcp/__init__.py` 的 `__version__`，pyproject 用
  `dynamic = ["version"]` 读取；发布以 wheel 文件名与 CHANGELOG 条目为版本凭据。

### D5 测试一分为二：单元随包走，集成留主仓

- `packages/psu-mcp/tests/`（随包发布、`pip install` 后即可本地跑）：
  `psu_client` 的组帧/请求 ID 校验/断线重连一次/login 被拒，以及 tools 的错误话术映射——
  用测试内自写的假 TCP 对端（长度前缀 + JSON，模拟 login 与各 request_type 应答），
  不依赖主仓库任何模块。
- 主仓库 `src/mcp_server/test_bridge.py` 原样保留为线上协议回归（它覆盖真实
  SocketServer、准入、租约、版本上报），仅把 `from . import tools` / `.psu_client` 改为
  `psu_mcp` 包导入；开发者以 `pip install -e packages/psu-mcp` 获得可导入的包。它同时是
  D3 端口一致性的兜底。
- 备选：全部塞进包里（包测试需要 PySide6？不——但需要 server/*，等于没解耦，放弃）；
  全留主仓（包发布物无自测，放弃）。

### D6 离线篮子构建配方写进包 README 与集成文档

在有网、与目标机同 OS/Python 版本的机器上：

    python -m build -w                  # 产出 dist/psu_mcp-X.Y.Z-py3-none-any.whl
    pip download -d basket dist/psu_mcp-*.whl   # 递归拉齐 mcp 依赖闭包
    zip -r psu-mcp-offline-X.Y.Z.zip basket     # 或目录直接拷走

目标机：`pip install --no-index --find-links=basket psu-mcp`。风险点在平台匹配：
`rpds-py`、`cffi` 等含二进制轮子，篮子必须在与目标同平台/同大版本 Python 上构建，
文档需明示（跨平台时用 `pip download --platform win_amd64 --python-version 312
--only-binary=:all:`）。`build` 仅是构建机 dev 工具，不进桥运行时。

### D7 唯一发布渠道：离线篮子（用户确认收敛，移除 GitHub 直装）

原设计并行两条渠道，用户确认只保留离线 wheel 篮子：目标机常无 git、且 git+tag 安装
仍要联网访问 PyPI 拉依赖，与"离线可交付"的初衷冲突；单渠道也免去兼容矩阵双份维护。
不承诺 `git+<repo>#subdirectory` 与 GitHub Release 附件；文档不得给出直装命令。
版本锁定由"篮子 zip 文件名含版本号"实现（接入方保管对应版本的 zip 即锁定版本）。

### D8 主仓库清理与文档迁移

- 删除 `src/mcp_server/` 中已迁走的 4 个源文件（test_bridge.py 按 D5 留存改造）。
- `requirements.txt`：移除仅为桥引入的 mcp 依赖闭包（mcp、mcp-types、anyio、click、
  jsonschema、uvicorn 等约 20 项）；`pytest-asyncio` 因 `server/test_client.py` 仍在用而保留。
  主仓开发者环境需额外 `pip install -e packages/psu-mcp`（写入开发文档）。
- `doc/mcp_integration.md`：Qoder 配置示例从"python.exe -m mcp_server + cwd/PYTHONPATH"
  改为 `"command": "psu-mcp"`（或 `python -m psu_mcp`，无需 cwd）；新增离线篮子安装说明
  一节（不含任何 git 直装命令）。
- `packages/psu-mcp/CHANGELOG.md`：记录协议要求（login 握手、setting_query 的 version 字段、
  端口 18888）对应的最低应用版本，兑现 spec 的兼容承诺。

## Risks / Trade-offs

- [旧 JSON 配置（`python -m mcp_server` + cwd）在 `src/mcp_server` 删除后直接失效] →
  CHANGELOG 顶部显著标注 breaking change，doc/mcp_integration.md 给出改法；本机 Qoder 配置
  由本次实施者自己同步更新并实测。
- [端口/协议常量双源（app 的 runtime_config 与包内常量）] → D5 集成回归测试同时验证两侧；
  协议变更必须同 PR 改包并发新 tag，写进 config.yaml 之外的约定只能靠 CHANGELOG 纪律，
  spec 已用 MUST 约束。
- [离线篮子与目标 Python 平台不匹配导致安装失败] → D6 文档给出同平台构建要求与
  `--platform/--python-version` 逃生方式；这是 pip 生态通病，属可接受的运维约束。
- [mcp==2.3.0 钉版与主仓其他依赖潜在版本冲突（如都装了 anyio）] → 桥依赖已从主仓
  requirements 移除，正常互不干扰；用户在同一 venv 混装时由 pip 自行解析。

## Migration Plan

1. worktree 从当前 master 切出 `feature/package-mcp-bridge`。
2. 建包平移 → 解 D3 耦合 → 测试拆分（D5）→ 主仓清理（D8）。
3. 验证矩阵：包内 pytest；主仓集成回归（editable 安装态）；`python -m build` +
   本机 venv `pip install` wheel 后 `psu-mcp` 冒烟；Qoder 实接一次 tools/list。
4. `git merge --no-ff` 回 master（按仓库约束汇报合并记录）。
5. 回滚策略：合并前一切在分支上；合并后若发现问题，revert 合并提交即可
   （`src/mcp_server` 与被删的 requirements 条目随 revert 一并复活）。
