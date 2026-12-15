#!/usr/bin/env python3
"""PsuClient 接入示例：读状态、设电压/电流、可选接通输出。

默认只读取状态，不接通输出。传 --voltage/--current 才下发设定值；
只有显式传 --enable-output 才接通输出，并在 --hold 秒后自动关闭。

可直接在本仓库根目录运行；若已执行
    pip install -e packages/psu-mcp
则本脚本也可以复制到任何项目中单独运行。

运行前请确认：
  1. powerSupplyMaster 正在运行（默认 127.0.0.1:18888）；
  2. 已在 GUI 中连接好电源串口；
  3. --client-id 已在 config/clients.json 登记，或首次在 GUI 弹窗中批准。
"""
from __future__ import annotations

import argparse
import asyncio
import sys
from pathlib import Path
from typing import Any

try:
    from psu_mcp.psu_client import (
        PsuAccessDeniedError,
        PsuClient,
        PsuProtocolError,
        PsuUnavailableError,
    )
except ModuleNotFoundError:
    # 未安装 psu-mcp 时，允许在仓库内直接运行本脚本。
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "packages" / "psu-mcp"))
    from psu_mcp.psu_client import (
        PsuAccessDeniedError,
        PsuClient,
        PsuProtocolError,
        PsuUnavailableError,
    )


def check(response: dict[str, Any]) -> dict[str, Any]:
    """把服务端的错误响应抛成异常，避免静默失败。"""
    if response.get("status") != "success":
        raise RuntimeError(response.get("message") or str(response))
    return response


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="通过 PsuClient 读取/设定 powerSupplyMaster 管理的 SCPI 电源"
    )
    parser.add_argument("--host", default="127.0.0.1", help="服务端地址（默认 127.0.0.1）")
    parser.add_argument("--port", type=int, default=18888, help="服务端端口（默认 18888）")
    parser.add_argument(
        "--client-id", default="example-client",
        help="自报身份；需登记，或首次在 GUI 弹窗中批准",
    )
    parser.add_argument(
        "--tier", default="L1", choices=["L0", "L1", "L2"],
        help="申请等级：只读 L0，设值 L1，切换输出 L2（默认 L1）",
    )
    parser.add_argument("--voltage", type=float, help="要设定的电压（V）")
    parser.add_argument("--current", type=float, help="要设定的电流限流值（A）")
    parser.add_argument(
        "--enable-output", action="store_true",
        help="接通输出；负载会立即带电。需 --tier L2",
    )
    parser.add_argument(
        "--hold", type=float, default=2.0,
        help="接通输出后的保持秒数（默认 2 秒）",
    )
    parser.add_argument("--timeout", type=float, default=5.0, help="单次请求超时（秒）")
    return parser.parse_args()


async def run(args: argparse.Namespace) -> None:
    client = PsuClient(
        host=args.host,
        port=args.port,
        client_id=args.client_id,
        tier=args.tier,
        timeout=args.timeout,
    )
    output_on = False

    try:
        # 1. 读取服务端生效限值，写值前先做本地校验。
        setting = check(await client.request("setting_query"))
        max_v = float(setting["max_voltage"])
        max_a = float(setting["max_current"])
        version = setting.get("version", "unknown")
        print(f"服务端限值: {max_v} V / {max_a} A (上位机 {version})")

        # 2. 检查控制权，避免与他人同时操作设备。
        lease = check(await client.request("lease_status"))
        holder = lease.get("holder")
        if holder and holder != args.client_id:
            remaining = lease.get("remaining_seconds", 0)
            raise RuntimeError(
                f"电源正由 {holder} 控制（剩余约 {remaining:.0f} 秒）；"
                "请等待、请对方释放，或请用户在面板吊销控制权"
            )
        print(f"控制权: {'空闲' if not holder else holder}")

        identifier = check(await client.request("device_id_query")).get("value")
        print(f"设备标识: {identifier}")

        # 3. 等级预检，给出比服务端更明确的提示。
        if (args.voltage is not None or args.current is not None) and args.tier == "L0":
            raise RuntimeError("设定电压/电流需要 --tier L1 或 L2")
        if args.enable_output and args.tier != "L2":
            raise RuntimeError("--enable-output 需要 --tier L2")

        # 4. 下发设定值（不自动重试写命令）。
        if args.voltage is not None:
            if not 0 <= args.voltage <= max_v:
                raise ValueError(f"电压 {args.voltage} V 超出 0 ~ {max_v} V")
            check(await client.request("set_voltage", value=args.voltage))
            print(f"已设定电压 {args.voltage} V")

        if args.current is not None:
            if not 0 <= args.current <= max_a:
                raise ValueError(f"电流 {args.current} A 超出 0 ~ {max_a} A")
            check(await client.request("set_current", value=args.current))
            print(f"已设定电流 {args.current} A")

        # 5. 可选接通输出；结束后自动关闭。
        if args.enable_output:
            check(await client.request("set_on_off", value=True))
            output_on = True
            print(f"输出已接通，负载带电；保持 {args.hold} 秒")
            await asyncio.sleep(args.hold)

        # 6. 读回实际状态。
        voltage = check(await client.request("voltage_query"))["value"]
        current = check(await client.request("current_query"))["value"]
        on_off = check(await client.request("on_off_query"))["value"]
        print(f"读回: {voltage} V / {current} A / 输出={'ON' if on_off else 'OFF'}")

    except PsuAccessDeniedError as exc:
        raise SystemExit(f"准入/权限被拒：{exc}") from exc
    except PsuUnavailableError as exc:
        raise SystemExit(f"无法连接电源控制应用：{exc}") from exc
    except PsuProtocolError as exc:
        raise SystemExit(f"协议错误：{exc}") from exc
    except (RuntimeError, ValueError, KeyError) as exc:
        raise SystemExit(f"请求失败：{exc}") from exc
    finally:
        # 无论成功失败都尝试关输出，避免负载一直带电。
        if output_on:
            try:
                check(await client.request("set_on_off", value=False))
                print("已自动关闭输出")
            except Exception as exc:  # noqa: BLE001 - 清理路径不能吞掉原始异常
                print(f"警告：关闭输出失败，请检查设备状态：{exc}", file=sys.stderr)

        # 当前版本没有公开 close()，用私有方法清理连接。
        await client._drop_connection()


if __name__ == "__main__":
    asyncio.run(run(parse_args()))
