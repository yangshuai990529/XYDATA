# XYDATA · 机芯数仓查数与标准化看板 Skill (`$xydata`)

面向电视业务团队的标准化 Agent Skill：支持通过**星云数仓（协同 `dc-data-query`）**或**本地 Excel / CSV**，按统一机芯口径（`MT9653-U` / `MT9655-U` / `TC8000-GL` / `RT2881-GL` / `T966D5` / `RT2875P`）自动查数、指标验收，并一键生成**100% 离线可打开的交互式 HTML 可视化看板**。

已完整适配 **Windows / macOS**，支持 **OpenAI Codex（`$xydata`）、Antigravity、Claude Code、Cursor**。

---

## 一、一键安装（复制一行即可）

### Windows（PowerShell）

- **Codex**：
  ```powershell
  git clone https://github.com/yangshuai990529/XYDATA.git "$env:USERPROFILE\.codex\skills\xydata"
  ```
- **Antigravity**：
  ```powershell
  git clone https://github.com/yangshuai990529/XYDATA.git "$env:USERPROFILE\.gemini\config\skills\xydata"
  ```

### macOS / Linux（终端）

- **Codex**：
  ```bash
  git clone https://github.com/yangshuai990529/XYDATA.git ~/.codex/skills/xydata
  ```
- **Antigravity**：
  ```bash
  git clone https://github.com/yangshuai990529/XYDATA.git ~/.gemini/config/skills/xydata
  ```

### 没装 Git 的同事

点击右上角 **`Code`** → **`Download ZIP`**，解压后改名为 `xydata`，拖进对应的 `skills` 目录即可。

> **后续更新**：在安装目录执行 `git pull`。

---

## 二、使用方式（超短命令 `$xydata`）

1. **首次使用，先查权限**：
   > `$xydata` 检查权限
2. **星云多机芯对比 + 看板**：
   > `$xydata` 查海外星云 2026-10-18 到 2026-11-20 五大机芯全面诊断数据，生成看板
3. **单机芯专项验收**：
   > `$xydata` 查国内星云最近 30 天 T966D5（0018）数据，出验收看板并排查固件异常 Top 10
4. **本地 Excel / CSV 直接出看板**：
   > `$xydata` 分析 `国内全面诊断数据.xlsx`，按四大机芯出看板和报告

> 首次运行时，助手会自动执行 `scripts/check_env.py` 做权限自检（不读取密钥明文），并列出需要放行的权限（如 Codex 联网、命令执行、星云 Key 本地路径、表只读权限）。
