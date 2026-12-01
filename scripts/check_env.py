#!/usr/bin/env python3
"""
Safe, read-only preflight check for xydata (OpenAI Codex / Universal Agents).
Checks Python environment, Excel libs, dc-data-query installation, and whether Xingyun API key is configured.
NEVER reads or prints API key contents.

Usage:
    python3 check_env.py
    python3 check_env.py --json
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
import platform
import sys
import webbrowser
from pathlib import Path
from typing import Dict, List, Optional

KEY_MANAGE_URL = "https://platform-eaglelab.tcl.com/skill-page/manage/keys"
SKILL_HUB_URL = "https://platform-eaglelab.tcl.com/skill-page/"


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


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")

    parser = argparse.ArgumentParser(description="Preflight check for xydata")
    parser.add_argument("--json", action="store_true", help="Output result as JSON")
    parser.add_argument(
        "--open-missing",
        action="store_true",
        help="Automatically open browser pages for missing Xingyun key / dc-data-query",
    )
    args = parser.parse_args()

    is_windows = platform.system().lower().startswith("win")
    dc_script = find_dc_data_query()
    key_status = check_key_configured()
    has_pandas = importlib.util.find_spec("pandas") is not None
    has_openpyxl = importlib.util.find_spec("openpyxl") is not None

    missing_for_xingyun: List[str] = []
    if not dc_script:
        missing_for_xingyun.append(
            f"未检测到 dc-data-query Skill：请打开 {SKILL_HUB_URL} 安装 dc-data-query"
        )
    if not key_status["any_configured"]:
        missing_for_xingyun.append(
            f"未检测到星云个人密钥：请打开 {KEY_MANAGE_URL} 获取 Key 并写入本地配置文件"
        )

    missing_for_excel: List[str] = []
    if not has_openpyxl:
        missing_for_excel.append("未安装 openpyxl（读取 .xlsx 需要，执行 pip install openpyxl；CSV 不受影响）")

    key_setup_cmd = (
        'New-Item -ItemType Directory -Force "$env:USERPROFILE\\.env" | Out-Null; '
        'Set-Content -Path "$env:USERPROFILE\\.env\\skill-hub-user-key" '
        '-Value "TCL_SKILL_USER_KEY=替换成你的Key" -Encoding UTF8'
        if is_windows
        else "mkdir -p ~/.env && echo 'TCL_SKILL_USER_KEY=替换成你的Key' > ~/.env/skill-hub-user-key && chmod 600 ~/.env/skill-hub-user-key"
    )

    opened_urls: List[str] = []
    if args.open_missing:
        if not key_status["any_configured"]:
            if webbrowser.open(KEY_MANAGE_URL):
                opened_urls.append(KEY_MANAGE_URL)
        if not dc_script:
            if webbrowser.open(SKILL_HUB_URL):
                opened_urls.append(SKILL_HUB_URL)

    result = {
        "os": platform.system(),
        "python_version": f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}",
        "dc_data_query_script": dc_script,
        "xingyun_key": key_status,
        "excel_libs": {
            "pandas": has_pandas,
            "openpyxl": has_openpyxl,
        },
        "ready_for_xingyun": len(missing_for_xingyun) == 0,
        "ready_for_excel": has_openpyxl,
        "ready_for_csv": True,
        "urls": {
            "key_manage": KEY_MANAGE_URL,
            "skill_hub": SKILL_HUB_URL,
        },
        "opened_urls": opened_urls,
        "key_setup_cmd": key_setup_cmd,
        "missing_for_xingyun": missing_for_xingyun,
        "missing_for_excel": missing_for_excel,
        "required_runtime_permissions": [
            "本地命令执行权限（运行 check_env.py、build_dashboard.py 及 dataquery.py）",
            "网络访问权限（星云数仓直查时，Codex 沙箱需放行访问星云 API）",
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
    print(f"- dc-data-query    : {dc_script if dc_script else '❌ 未找到'}")
    if key_status["any_configured"]:
        src = []
        if key_status["env_var_set"]:
            src.append("环境变量 TCL_SKILL_USER_KEY")
        if key_status["key_file_exists"]:
            src.append("~/.env/skill-hub-user-key")
        print(f"- 星云 API 密钥    : ✅ 已配置（{' + '.join(src)}）")
    else:
        print("- 星云 API 密钥    : ❌ 未配置")

    print(
        f"- 本地 Excel 支持  : {'✅ openpyxl 可用' if has_openpyxl else '⚠️ 缺少 openpyxl（仅支持 CSV）'}"
        + (f" / pandas {'✅' if has_pandas else '⚠️ 未安装'}")
    )

    if opened_urls:
        print("\n🌐 已自动为你打开浏览器页面：")
        for u in opened_urls:
            print(f"  - {u}")

    if missing_for_xingyun:
        print("\n⚠️ 星云直查缺项（请直接复制下面步骤给用户）：")
        for m in missing_for_xingyun:
            print(f"  - {m}")
        if not key_status["any_configured"]:
            print(f"\n  [复制执行配置密钥（{'Windows PowerShell' if is_windows else 'Mac/Linux 终端'}）]")
            print(f"  {key_setup_cmd}")

    print("\n--- 需向用户确认的运行权限 ---")
    for item in result["required_runtime_permissions"]:
        print(f"  • {item}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
