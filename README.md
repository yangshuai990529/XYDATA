# XYDATA · 机芯数仓查数与标准化看板 Skill (`$xydata`)

面向电视业务团队的标准化 **OpenAI Codex Skill**：支持通过**星云数仓（按同事个人账号权限直查）**或**本地 Excel / CSV**，按统一机芯口径（`MT9653-U` / `MT9655-U` / `TC8000-GL` / `RT2881-GL` / `T966D5` / `RT2875P`）自动查数、价值验收，并一键生成**100% 离线可打开的交互式 HTML 可视化看板**（支持 Windows & macOS）。

---

## 一、同事 3 步快速上手（Codex）

### 第 1 步：获取并配置个人星云密钥（只需配一次）

打开 https://platform-eaglelab.tcl.com/skill-page/manage/keys 获取你的个人 Key，然后把下面命令里的 `替换成你的Key` 改掉并复制执行（**不要发在聊天窗口里**）：

- **Windows（PowerShell）**：
  ```powershell
  New-Item -ItemType Directory -Force "$env:USERPROFILE\.env" | Out-Null; Set-Content -Path "$env:USERPROFILE\.env\skill-hub-user-key" -Value "TCL_SKILL_USER_KEY=替换成你的Key" -Encoding UTF8
  ```
- **macOS / Linux（终端）**：
  ```bash
  mkdir -p ~/.env && echo 'TCL_SKILL_USER_KEY=替换成你的Key' > ~/.env/skill-hub-user-key && chmod 600 ~/.env/skill-hub-user-key
  ```

### 第 2 步：安装星云查数基础 Skill（`dc-data-query`）

打开 https://platform-eaglelab.tcl.com/skill-page/ 找到并安装 **`dc-data-query`**。

### 第 3 步：安装本 Skill（直接把下面这句话发给 Codex）

> 帮我安装这个 GitHub 上的 Skill：https://github.com/yangshuai990529/XYDATA ，克隆到 Codex 全局目录 `~/.codex/skills/xydata`（Windows 为 `%USERPROFILE%\.codex\skills\xydata`）。装好后运行 `scripts/check_env.py --open-missing` 帮我自检环境，如果缺密钥或 `dc-data-query` 直接帮我打开对应网页并告诉我需要获取什么、复制什么命令。

> **后续更新**：在 `~/.codex/skills/xydata` 目录执行 `git pull`。

---

## 二、使用方式（装完重启 Codex，时间/区域/机芯按需自填）

- **首次自检权限**：
  > `$xydata 检查权限`
- **星云数仓按机芯查数 + 出看板**：
  > `$xydata 查[国内/海外]星云 [开始日期] 到 [结束日期] [目标机芯] 数据，生成可视化看板`
- **本地 Excel / CSV 直接出看板**：
  > `$xydata 分析我本地的 [xxx.xlsx]，按机芯生成可视化看板`

> 每次缺权限或配置时，Codex 会自动把**可直接复制粘贴的链接或命令**发给你；查星云时全程自动走**你自己的星云账号权限**。
