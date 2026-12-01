# XYDATA · 机芯数仓查数与标准化可视化看板 Skill (`tv-chassis-analytics`)

面向电视业务团队的标准化 Agent Skill：支持通过**星云数仓（协同 `dc-data-query`）**或**本地 Excel / CSV**，按统一机芯口径（`MT9653-U` / `MT9655-U` / `TC8000-GL` / `RT2881-GL` / `T966D5` / `RT2875P`）自动查数、指标验收，并一键生成**100% 离线可打开的交互式 HTML 可视化看板**。

已完整适配 **Windows / macOS**，支持 **OpenAI Codex、Antigravity、Claude Code、Cursor** 等主流工具。

---

## 一、极简一键安装（复制粘贴即可）

### Windows（PowerShell）

- **OpenAI Codex**：
  ```powershell
  git clone https://github.com/yangshuai990529/XYDATA.git "$env:USERPROFILE\.codex\skills\tv-chassis-analytics"
  ```
- **Antigravity**：
  ```powershell
  git clone https://github.com/yangshuai990529/XYDATA.git "$env:USERPROFILE\.gemini\config\skills\tv-chassis-analytics"
  ```
- **通用 Agent Skills（Claude Code / Cursor 等）**：
  ```powershell
  git clone https://github.com/yangshuai990529/XYDATA.git "$env:USERPROFILE\.agents\skills\tv-chassis-analytics"
  ```

### macOS / Linux（终端）

- **OpenAI Codex**：
  ```bash
  git clone https://github.com/yangshuai990529/XYDATA.git ~/.codex/skills/tv-chassis-analytics
  ```
- **Antigravity**：
  ```bash
  git clone https://github.com/yangshuai990529/XYDATA.git ~/.gemini/config/skills/tv-chassis-analytics
  ```
- **通用 Agent Skills**：
  ```bash
  git clone https://github.com/yangshuai990529/XYDATA.git ~/.agents/skills/tv-chassis-analytics
  ```

### 没装 Git 的同事（网页下载）

1. 点击本页面右上角绿色 **`Code`** → **`Download ZIP`**。
2. 解压后把文件夹重命名为 `tv-chassis-analytics`，拖进对应目录：
   - Windows Codex：`%USERPROFILE%\.codex\skills\`
   - Windows Antigravity：`%USERPROFILE%\.gemini\config\skills\`
   - Mac Codex：`~/.codex/skills/`
   - Mac Antigravity：`~/.gemini/config/skills/`

> **后续更新**：在已安装目录执行 `git pull` 即可同步最新机芯口径与看板模板。

---

## 二、首次使用：权限自检与授权

重启 Codex / Antigravity 后，直接发这句话：

> `$tv-chassis-analytics` 帮我检查一下当前环境和权限，告诉我还需要提供或放行哪些权限。

助手会自动运行只读自检脚本 `scripts/check_env.py`（**绝不读取或打印密钥明文**），并提示你补齐或放行以下权限：

| 权限 / 配置项 | 本地 Excel/CSV | 星云数仓直查 | 如何提供 / 放行 |
|---|---|---|---|
| **命令执行 & 文件读写** | 必需 | 必需 | 在客户端弹出的审批框点击允许 |
| **网络访问权限（Codex 沙箱）** | 不需要 | **必需** | 查星云时在 Codex 审批提示中放行联网 |
| **`dc-data-query` Skill** | 不需要 | **必需** | 同目录放入 `dc-data-query` Skill |
| **星云个人 API Key** | 不需要 | **必需** | **勿发在聊天里！** 配置环境变量 `TCL_SKILL_USER_KEY` 或写入 `~/.env/skill-hub-user-key`（Windows 为 `%USERPROFILE%\.env\skill-hub-user-key`） |
| **星云表只读权限** | 不需要 | **必需** | 确认星云账号已开通目标环境与业务表查询权限 |
| **`openpyxl`** | 读 `.xlsx` 需要 | 不需要 | 缺失时执行 `pip install openpyxl`（读 `.csv` 零依赖） |

---

## 三、常用提问示例

1. **多机芯星云直查 + 对比看板**：
   > `$tv-chassis-analytics` 查海外星云正式环境（`europe-aws-prod`）2026-10-18 到 2026-11-20 的全面诊断数据，按 MT9653-U、TC8000-GL、MT9655-U、RT2881-GL、RT2875P 五大机芯对比，生成交互式 HTML 看板。
2. **单机芯专项验收**：
   > `$tv-chassis-analytics` 查国内星云（`tencent-prod`）最近 30 天 T966D5（0018 平台）的全面诊断表现，生成验收看板并按固件版本排查高异常率 Top 10。
3. **本地 Excel / CSV 一键出看板**：
   > `$tv-chassis-analytics` 分析当前目录下的 `国内全面诊断数据.xlsx`，按四大机芯拆解核心指标，生成交互式 HTML 看板和 Markdown 验收报告。

---

## 四、仓库结构

```text
XYDATA/
├── SKILL.md                         # Skill 主工作流（含第 0 步权限自检与 5 步分析出图流程）
├── README.md                        # 安装与使用指南
├── agents/openai.yaml               # OpenAI Codex 技能元数据
├── references/
│   ├── chassis-mapping.md           # 标准机芯/平台码映射字典（SQL + Python）
│   ├── metrics-and-schema.md        # KPI/漏斗定义、错误码字典与国内/海外字段差异
│   └── sql-templates.md             # 星云数仓 5 套标准聚合 SQL 模板
├── scripts/
│   ├── check_env.py                 # 跨平台环境与权限只读自检脚本（Windows/Mac）
│   └── build_dashboard.py           # 零依赖离线交互式 HTML 看板生成器
└── examples/
    └── sample_payload.json          # 标准看板 JSON 输入示例
```
