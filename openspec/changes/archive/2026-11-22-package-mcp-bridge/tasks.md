# Tasks

## 1. 建立独立包骨架（worktree）

- [x] 1.1 从当前 master 用 git worktree 切出 `feature/package-mcp-bridge`（工作目录如 `D:/git/wt/package-mcp-bridge`，后续所有任务在 worktree 内完成）。验证：`git worktree list` 可见新目录，`openspec` 约束满足。
- [x] 1.2 创建 `packages/psu-mcp/`：`pyproject.toml`（setuptools 后端、`dependencies=["mcp==2.3.0"]`、`[project.scripts] psu-mcp="psu_mcp.__main__:main"`、`dynamic=["version"]` 读取 `psu_mcp/__init__.py:__version__`=0.1.0）、README、CHANGELOG（首条记录协议要求：login 握手、端口 18888、setting_query 的 version 字段，及"旧 `python -m mcp_server` 配置失效"的 breaking 标注）。验证：`python -m build -w` 在构建环境产出 wheel。
- [x] 1.3 平移 `src/mcp_server/{__init__,__main__,psu_client,tools}.py` → `packages/psu-mcp/psu_mcp/` 同名文件；`psu_client.py` 删除 `from server.runtime_config import SERVER_PORT`，改为包内 `DEFAULT_HOST="127.0.0.1"`、`DEFAULT_PORT=18888`（design D3）。验证：在 worktree 内 `pip install -e packages/psu-mcp` 后，于任意 cwd 执行 `python -c "import psu_mcp.tools"` 成功（不依赖主仓 src 路径）。

## 2. 测试拆分

- [x] 2.1 新增 `packages/psu-mcp/tests/test_psu_client.py`：测试内自写假 TCP 对端（长度前缀+JSON，模拟 login 放行/拒绝与各 request_type 应答），覆盖组帧、request_id 校验、error 帧无 request_id 的接受路径、断线透明重连一次、`PsuAccessDeniedError`。验证：在 `packages/psu-mcp` 下 `python -m pytest tests` 全绿且不引用主仓库任何模块。
- [x] 2.2 新增 `packages/psu-mcp/tests/test_tools.py`：monkeypatch PsuClient 覆盖 4 个工具的错误话术映射（应用未运行/设备未连接/超限透传）与 get_status 聚合结构（含 limits/server_version 字段）。验证：同 2.1 命令全绿。
- [x] 2.3 主仓 `src/mcp_server/test_bridge.py` 改造为纯线上协议回归：导入改为 `psu_mcp` 包（`from psu_mcp import tools` / `from psu_mcp.psu_client import ...`），保留真实 SocketServer+准入+租约+版本上报用例；删除已迁走逻辑的重复用例。验证：`src/` 下 `python -m pytest mcp_server/test_bridge.py` 全绿（需 1.3 的 editable 安装）。

## 3. 主仓库清理

- [x] 3.1 删除 `src/mcp_server/` 中已迁走的 `__init__.py`、`__main__.py`、`psu_client.py`、`tools.py`（仅留 test_bridge.py），确认 `grep -rn "mcp_server" src --include=*.py` 无残留引用（测试目录自身除外）。
- [x] 3.2 精简 `requirements.txt`：移除仅为桥引入的 mcp 依赖闭包（mcp、mcp-types、anyio、attrs、cffi、click、cryptography、h11、httpcore、httpx、idna、jsonschema、jsonschema-specifications、opentelemetry-api、pycparser、pyjwt、python-multipart、referencing、rpds-py、sse-starlette、starlette、truststore、uvicorn 等），保留 pytest-asyncio（server/test_client.py 仍依赖）。验证：`python -m pytest server mcp_server`（在 src/ 下）结果与基线一致（仅 test_client.py 既有 6F/4E）。
- [x] 3.3 更新 `doc/mcp_integration.md`：Qoder JSON 示例改为 `"command": "psu-mcp"`（附 `python -m psu_mcp` 等价写法，不再需要 cwd/PYTHONPATH）；新增离线篮子安装说明一节（含同平台构建警示，不出现 git 直装命令）；补充开发者 `pip install -e packages/psu-mcp` 说明。

## 4. 分发渠道验证（离线单一渠道）

- [x] 4.1 离线渠道实演：worktree 内 `python -m build -w` → `pip download -d basket dist/psu_mcp-*.whl` → 新建纯净 venv `pip install --no-index --find-links=basket psu-mcp` → `psu-mcp --help` 或直接 stdio initialize 握手冒烟成功。
- [x] 4.2 Qoder 实接回归：将本机 Qoder MCP 配置改为 `psu-mcp` 命令（4.1 的纯净 venv 路径），确认 power-supply 4 个工具 list 可见且 get_status/set_voltage 走通。验证：真实调用一次 get_status 返回 limits 与 server_version。

## 5. 合并与收尾

- [x] 5.1 worktree 内跑全量回归（包测试 + `src/` 下 `python -m pytest server mcp_server`），提交。
- [x] 5.2 `git merge --no-ff feature/package-mcp-bridge` 合入 master 并向用户汇报合并提交号；清理该 worktree 与分支。

## Workflow follow-up

- 归档本 change 由用户在 Spec 面板执行（`/opsx:archive`）。
- 主仓 master 合并后，若后续应用协议再变，需在 `packages/psu-mcp/CHANGELOG.md` 同步兼容矩阵（spec 已 MUST 约束）。
