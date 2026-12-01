#!/usr/bin/env python3
"""
Safe, read-only preflight check for tv-chassis-analytics (Antigravity / Codex / Universal Agents).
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
import sys
from pathlib import Path
from typing import Dict, List, Optional


def find_dc_data_query() -> Optional[str]:
    home = Path.home()
    cwd = Path.cwd()
    candidates = [
        cwd / ".agents" / "skills" / "dc-data-query" / "scripts" / "dataquery.py",
        cwd / ".codex" / "skills" / "dc-data-query" / "scripts" / "dataquery.py",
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

    parser = argparse.ArgumentParser(description="Preflight check for tv-chassis-analytics")
    parser.add_argument("--json", action="store_true", help="Output result as JSON")
    args = parser.parse_args()

    dc_script = find_dc_data_query()
    key_status = check_key_configured()
    has_pandas = importlib.util.find_spec("pandas") is not None
    has_openpyxl = importlib.util.find_spec("openpyxl") is not None

    missing_for_xingyun: List[str] = []
    if not dc_script:
        missing_for_xingyun.append("未检测到 dc-data-query Skill（星云数仓直查必需）")
    if not key_status["any_configured"]:
        missing_for_xingyun.append(
            "未检测到星云个人密钥（需配置环境变量 TCL_SKILL_USER_KEY 或文件 ~/.env/skill-hub-user-key）"
        )

    missing_for_excel: List[str] = []
    if not has_openpyxl:
        missing_for_excel.append("未安装 openpyxl（读取 .xlsx 需要，CSV 不受影响）")

    result = {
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
        "missing_for_xingyun": missing_for_xingyun,
        "missing_for_excel": missing_for_excel,
        "required_runtime_permissions": [
            "本地命令执行权限（运行 check_env.py、build_dashboard.py 及 dataquery.py）",
            "网络访问权限（星云数仓直查时，Codex/沙箱需放行访问星云 API 域名）",
            "星云数仓表只读权限（目标环境 tencent-prod / europe-aws-prod 及对应业务表）",
            "工作区文件读写权限（读取本地 Excel/CSV 及写入生成的 HTML 看板/MD 报告）",
        ],
    }

    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0

    print("=== tv-chassis-analytics 环境与权限自检 ===")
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
        print("- 星云 API 密钥    : ❌ 未配置（环境变量 TCL_SKILL_USER_KEY 与 ~/.env/skill-hub-user-key 均缺失）")
    print(
        f"- 本地 Excel 支持  : {'✅ openpyxl 可用' if has_openpyxl else '⚠️ 缺少 openpyxl（仅支持 CSV）'}"
        + (f" / pandas {'✅' if has_pandas else '⚠️ 未安装'}")
    )
    print("\n--- 需向用户确认的权限清单 ---")
    for item in result["required_runtime_permissions"]:
        print(f"  • {item}")
    if missing_for_xingyun:
        print("\n⚠️ 星云直查缺项（需用户补充后才能查数）：")
        for m in missing_for_xingyun:
            print(f"  - {m}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
