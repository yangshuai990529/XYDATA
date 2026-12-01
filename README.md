# XYDATA · 机芯数仓查数与标准化看板 Skill (`$xydata`)

面向电视业务团队的标准化 **OpenAI Codex Skill**：支持通过**星云数仓（按同事个人账号权限直查）**或**本地 Excel / CSV**，按统一机芯口径（`MT9653-U` / `MT9655-U` / `TC8000-GL` / `RT2881-GL` / `T966D5` / `RT2875P`）自动查数、价值验收，并一键生成**100% 离线可打开的交互式 HTML 可视化看板**（支持 Windows & macOS）。

---

## 一、全自动安装与初始化（只需发一句话给 Codex）

把下面这句话直接复制发给 **Codex**，剩下全部自动引导完成：

> 帮我安装这个 GitHub 上的 Skill：https://github.com/yangshuai990529/XYDATA ，克隆到 Codex 全局目录 `~/.codex/skills/xydata`（Windows 为 `%USERPROFILE%\.codex\skills\xydata`）。装好后按它的第 0 步流程执行 `scripts/check_env.py --open-missing`：如果缺星云密钥，自动帮我打开密钥网页和终端/PowerShell让我一键复制运行；密钥配好后自动帮我安装 `dc-data-query` 同步到 Codex。

### 自动初始化会做什么？

1. **自动配置个人星云密钥**：检测到未配置时，自动打开 https://platform-eaglelab.tcl.com/skill-page/manage/keys 并弹出 **Mac 终端 / Windows PowerShell**，你只需在网页点击黑色按钮 **「复制密钥配置命令」** → 在终端粘贴回车即可。
2. **自动安装 `dc-data-query`**：密钥就绪后，Codex 自动执行 EagleLab 官方安装命令（同步至 `codex`），无需手动去网页搜索：
   - **macOS / Linux**：
     ```bash
     curl -fsSL 'https://platform-eaglelab.tcl.com/tcl-skills-hub-api/cli/install/skill-install.sh' | bash -s -- --skill 'dc-data-query' --version 'latest' --sync-tools codex
     ```
   - **Windows PowerShell**：
     ```powershell
     powershell -NoProfile -ExecutionPolicy Bypass -Command "iex (irm -UseBasicParsing 'https://platform-eaglelab.tcl.com/tcl-skills-hub-api/cli/install/skill-install.ps1'); Install-TclSkillHubSkill -SkillName 'dc-data-query' -Version 'latest' -SyncTools 'codex'"
     ```

---

## 二、使用方式（装完重启 Codex，时间/区域/机芯按需自填）

- **星云数仓按机芯查数 + 出看板**：
  > `$xydata 查[国内/海外]星云 [开始日期] 到 [结束日期] [目标机芯] 数据，生成可视化看板`
- **本地 Excel / CSV 直接出看板**：
  > `$xydata 分析我本地的 [xxx.xlsx]，按机芯生成可视化看板`

> **后续更新**：在 `~/.codex/skills/xydata` 目录执行 `git pull`。
