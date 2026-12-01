# XYDATA · 机芯数仓查数与标准化看板 Skill (`$xydata`)

面向电视业务团队的标准化 Codex Skill：支持通过**星云数仓（协同 `dc-data-query`）**或**本地 Excel / CSV**，按统一机芯口径（`MT9653-U` / `MT9655-U` / `TC8000-GL` / `RT2881-GL` / `T966D5` / `RT2875P`）自动查数、指标验收，并一键生成**100% 离线可打开的交互式 HTML 可视化看板**（支持 Windows & macOS）。

---

## 一、最简单安装方式（直接发给 Codex）

复制下面这句话发给 Codex，它会自动装好并提示需要给哪些权限：

> 帮我安装这个 GitHub 上的 Skill：https://github.com/yangshuai990529/XYDATA ，克隆到 Codex 全局目录 `~/.codex/skills/xydata`（Windows 为 `%USERPROFILE%\.codex\skills\xydata`）。装好后运行 `scripts/check_env.py` 帮我自检环境，告诉我还需要提供或放行哪些权限。

或者手动在终端执行一行命令：

- **Windows（PowerShell）**：
  ```powershell
  git clone https://github.com/yangshuai990529/XYDATA.git "$env:USERPROFILE\.codex\skills\xydata"
  ```
- **macOS / Linux**：
  ```bash
  git clone https://github.com/yangshuai990529/XYDATA.git ~/.codex/skills/xydata
  ```

> **后续更新**：在安装目录执行 `git pull`。

---

## 二、使用方式（装完重启 Codex，时间/区域/机芯按需自填）

- **首次使用，检查环境与权限**：
  > `$xydata 检查权限`
- **星云数仓按机芯查数 + 出看板**：
  > `$xydata 查[国内/海外]星云 [开始日期] 到 [结束日期] [目标机芯] 数据，生成可视化看板`
- **本地 Excel / CSV 直接出看板**：
  > `$xydata 分析我本地的 [xxx.xlsx]，按机芯生成可视化看板`

> 首次运行时，Codex 会自动执行 `scripts/check_env.py` 做权限自检（不读取密钥明文），并列出需要你放行的权限（如联网权限、命令执行权限、星云 Key 本地路径、数仓表只读权限）。
