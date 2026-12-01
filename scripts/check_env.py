#!/usr/bin/env python3
"""
Safe preflight & automated setup helper for xydata (OpenAI Codex, Windows & macOS).
- Checks Python, Excel libs, dc-data-query installation, and Xingyun API key status.
- NEVER reads or prints API key contents.
- --open-missing: opens missing EagleLab pages in browser AND launches native Terminal / PowerShell.
- --install-dc-query: runs official EagleLab installer to install dc-data-query synced to Codex.

Usage:
    python3 check_env.py
    python3 check_env.py --open-missing
    python3 check_env.py --install-dc-query
    python3 check_env.py --json
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
import platform
import subprocess
import sys
import webbrowser
from pathlib import Path
from typing import Dict, List, Optional

KEY_MANAGE_URL = "https://platform-eaglelab.tcl.com/skill-page/manage/keys"
SKILL_HUB_URL = "https://platform-eaglelab.tcl.com/skill-page/"

DC_INSTALL_CMD_UNIX = (
    "curl -fsSL 'https://platform-eaglelab.tcl.com/tcl-skills-hub-api/cli/install/skill-install.sh' "
    "| bash -s -- --skill 'dc-data-query' --version 'latest' --sync-tools codex"
)
DC_INSTALL_CMD_WIN = (
    'powershell -NoProfile -ExecutionPolicy Bypass -Command '
    '"iex (irm -UseBasicParsing \'https://platform-eaglelab.tcl.com/tcl-skills-hub-api/cli/install/skill-install.ps1\'); '
    'Install-TclSkillHubSkill -SkillName \'dc-data-query\' -Version \'latest\' -SyncTools \'codex\'"'
)


def find_dc_data_query() -> Optional[str]:
    home = Path.home()
    cwd = Path.cwd()
    candidates = [
        cwd / ".codex" / "skills" / "dc-data-query" / "scripts" / "dataquery.py",
        cwd / ".agents" / "skills" / "dc-data-query" / "scripts" / "dataquery.py",
        home / ".codex" / "skills" / "dc-data-query" / "scripts" / "dataquery.py",
        home / ".agents" / "skills" / "dc-data-query" / "scripts" / "dataquery.py",
        home / ".gemini" / "config" / "skills" / "dc-data-query" / "scripts" / "dataquery.py",
    ]
    for path in candidates:
        if path.is_file():
            return str(path)
    return None


def check_key_configured() -> Dict[str, bool]:
    env_set = bool(os.environ.get("TCL_SKILL_USER_KEY", "").strip())
    key_file = Path.home() / ".env" / "skill-hub-user-key"
    file_exists = key_file.is_file() and key_file.stat().st_size > 0
    return {
        "env_var_set": env_set,
        "key_file_exists": file_exists,
        "any_configured": env_set or file_exists,
    }


def open_native_terminal(is_windows: bool) -> bool:
    """Open native PowerShell (Windows) or Terminal.app (macOS) for easy paste & run."""
    try:
        if is_windows:
            subprocess.Popen(
                ["cmd", "/c", "start", "powershell", "-NoExit"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            return True
        if platform.system() == "Darwin":
            subprocess.Popen(
                ["open", "-a", "Terminal"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            return True
    except Exception:
        return False
    return False


def install_dc_data_query(is_windows: bool) -> int:
    """Run official EagleLab installer for dc-data-query synced to Codex."""
    cmd = DC_INSTALL_CMD_WIN if is_windows else DC_INSTALL_CMD_UNIX
    print(f"正在自动安装 dc-data-query（同步到 Codex）...\n执行命令: {cmd}\n")
    proc = subprocess.run(cmd, shell=True)
    return proc.returncode


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")

    parser = argparse.ArgumentParser(description="Preflight & setup helper for xydata")
    parser.add_argument("--json", action="store_true", help="Output result as JSON")
    parser.add_argument(
        "--open-missing",
        action="store_true",
        help="Open browser pages AND native Terminal/PowerShell for missing key or dc-data-query",
    )
    parser.add_argument(
        "--install-dc-query",
        action="store_true",
        help="Automatically run official EagleLab command to install dc-data-query into Codex",
    )
    args = parser.parse_args()

    is_windows = platform.system().lower().startswith("win")
    dc_script = find_dc_data_query()
    key_status = check_key_configured()
    has_pandas = importlib.util.find_spec("pandas") is not None
    has_openpyxl = importlib.util.find_spec("openpyxl") is not None

    if args.install_dc_query:
        if not key_status["any_configured"]:
            print("❌ 请先完成星云个人密钥配置，再安装 dc-data-query。", file=sys.stderr)
            return 1
        rc = install_dc_data_query(is_windows)
        if rc == 0:
            new_path = find_dc_data_query()
            print(f"✅ dc-data-query 安装完成: {new_path or '已同步至 codex'}")
        else:
            print(f"❌ 自动安装失败（退出码 {rc}），请手动在终端/PowerShell 运行上述命令。", file=sys.stderr)
        return rc

    missing_for_xingyun: List[str] = []
    if not key_status["any_configured"]:
        missing_for_xingyun.append(
            f"1) 星云个人密钥未配置：请在 {KEY_MANAGE_URL} 点击「复制密钥配置命令」，粘贴到终端/PowerShell 回车运行"
        )
    if not dc_script:
        missing_for_xingyun.append(
            f"2) dc-data-query 未安装：密钥配好后可自动执行官方安装命令，或在 {SKILL_HUB_URL} 选择 Codex 复制命令运行"
        )

    dc_install_cmd = DC_INSTALL_CMD_WIN if is_windows else DC_INSTALL_CMD_UNIX

    opened_urls: List[str] = []
    terminal_opened = False
    if args.open_missing and missing_for_xingyun:
        if not key_status["any_configured"]:
            if webbrowser.open(KEY_MANAGE_URL):
                opened_urls.append(KEY_MANAGE_URL)
            terminal_opened = open_native_terminal(is_windows)
        elif not dc_script:
            if webbrowser.open(SKILL_HUB_URL):
                opened_urls.append(SKILL_HUB_URL)
            terminal_opened = open_native_terminal(is_windows)

    result = {
        "os": platform.system(),
        "python_version": f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}",
        "dc_data_query_script": dc_script,
        "xingyun_key": key_status,
        "excel_libs": {"pandas": has_pandas, "openpyxl": has_openpyxl},
        "ready_for_xingyun": len(missing_for_xingyun) == 0,
        "ready_for_excel": has_openpyxl,
        "ready_for_csv": True,
        "urls": {"key_manage": KEY_MANAGE_URL, "skill_hub": SKILL_HUB_URL},
        "opened_urls": opened_urls,
        "terminal_opened": terminal_opened,
        "dc_install_cmd": dc_install_cmd,
        "missing_for_xingyun": missing_for_xingyun,
        "required_runtime_permissions": [
            "本地命令执行权限（运行 check_env.py、build_dashboard.py、安装命令及 dataquery.py）",
            "网络访问权限（安装 Skill 及直查星云数仓时，Codex 需放行联网）",
            "星云数仓表只读权限（目标环境 tencent-prod / europe-aws-prod 及对应业务表）",
            "工作区文件读写权限（读取本地 Excel/CSV 及写入生成的 HTML 看板/MD 报告）",
        ],
    }

    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0

    print("=== xydata 环境与权限自检 ===")
    print(f"- 操作系统         : {result['os']}")
    print(f"- Python 版本      : {result['python_version']} ✅")
    if key_status["any_configured"]:
        src = []
        if key_status["env_var_set"]:
            src.append("环境变量 TCL_SKILL_USER_KEY")
        if key_status["key_file_exists"]:
            src.append("~/.env/skill-hub-user-key")
        print(f"- 星云 API 密钥    : ✅ 已配置（{' + '.join(src)}）")
    else:
        print("- 星云 API 密钥    : ❌ 未配置")
    print(f"- dc-data-query    : {dc_script if dc_script else '❌ 未找到'}")
    print(
        f"- 本地 Excel 支持  : {'✅ openpyxl 可用' if has_openpyxl else '⚠️ 缺少 openpyxl（仅支持 CSV）'}"
        + (f" / pandas {'✅' if has_pandas else '⚠️ 未安装'}")
    )

    if opened_urls or terminal_opened:
        print("\n🚀 已为你自动打开：")
        for u in opened_urls:
            print(f"  - 浏览器页面: {u}")
        if terminal_opened:
            print(f"  - 系统终端  : {'Windows PowerShell' if is_windows else 'macOS 终端 (Terminal)'}")

    if missing_for_xingyun:
        print("\n⚠️ 下一步操作（全自动引导）：")
        for m in missing_for_xingyun:
            print(f"  - {m}")
        if key_status["any_configured"] and not dc_script:
            print("\n  [可直接自动安装 dc-data-query，或复制以下官方命令运行]")
            print(f"  {dc_install_cmd}")

    print("\n--- 需向用户确认的运行权限 ---")
    for item in result["required_runtime_permissions"]:
        print(f"  • {item}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
