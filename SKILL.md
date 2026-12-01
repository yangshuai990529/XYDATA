---
name: xydata
description: >-
  电视业务按机芯（MT9653/MT9655/TC8000/RT2881/T966D5/RT2875P 等）进行星云数仓查数、本地 Excel/CSV 数据分析、
  需求价值验收及标准化交互式 HTML 可视化看板生成（适配 OpenAI Codex）。
  当用户需要按机芯或平台码（0012/0013/0015/0016/0018/0008 等）查询国内或海外星云数仓、对比多机芯核心指标、
  做全面诊断/电视模块价值验收，或生成交互式数据分析看板与验收报告时使用。
---

# xydata · 机芯数仓查数与标准化看板

本 Skill 用于将「权限与环境自检 → 星云数仓查数 / 本地数据清洗 → 按机芯口径聚合分析 → 标准化交互式 HTML 看板与验收报告生成」固化为可复用的团队标准流程，支持在 **OpenAI Codex** 中通过 `$xydata` 快速调用。

## 适用场景

- 通过星云数仓（协同 `dc-data-query`）查询国内（`tencent-prod`）或海外（`europe-aws-prod` / `us-azure-prod`）数据，按机芯拆解核心指标
- 对本地导出的 Excel（`.xlsx`）或 CSV 文件按统一机芯口径进行清洗、统计与价值验收
- 生成风格统一、完全离线可打开的**单文件交互式 HTML 可视化看板**（支持单机芯专项与多机芯切换对比）
- 输出结构化的 Markdown 需求价值验收/机芯对比分析报告

---

## 标准执行流程（6 步）

### 第 0 步：全自动环境自检、打开网页/终端与依赖安装（首次运行必做）

每次启动本 Skill 时，先运行只读自检脚本（不会读取或打印密钥明文）；若缺少密钥或 `dc-data-query`，直接加 `--open-missing` **自动打开对应网页并弹出本机终端 / PowerShell**：

```bash
# macOS / Linux 用 python3；Windows 若未配置 python3，改用 python 或 py -3
python3 <skill_dir>/scripts/check_env.py --open-missing
```

然后严格按**先配密钥 → 再装 `dc-data-query` → 最后查数**的顺序全自动引导执行：

1. **① 缺少星云个人密钥（`~/.env/skill-hub-user-key` / `TCL_SKILL_USER_KEY` 均缺失）**：
   - 脚本已自动打开 **https://platform-eaglelab.tcl.com/skill-page/manage/keys** 并弹出 **Mac 终端 / Windows PowerShell**。
   - 直接告诉用户：**“已为你打开密钥管理页和本机终端/PowerShell！请在网页下方「本机密钥文件（推荐）」里点击对应系统的黑色按钮「复制密钥配置命令」，切到刚打开的终端/PowerShell 粘贴并回车执行，完成后回复我继续（不要把密钥粘贴在聊天框里）。”**
   - 用户回复完成后，重新运行 `check_env.py` 确认密钥变为 `✅`。
2. **② 密钥已就绪，但缺少 `dc-data-query` Skill（自动执行官方命令安装）**：
   - 先直接调用脚本全自动安装 `dc-data-query` 并同步到 `codex`（提示用户在 Codex 弹窗点击允许执行与联网）：
     ```bash
     python3 <skill_dir>/scripts/check_env.py --install-dc-query
     ```
     其底层执行的是 EagleLab 官方命令：
     - **macOS / Linux**：
       ```bash
       curl -fsSL 'https://platform-eaglelab.tcl.com/tcl-skills-hub-api/cli/install/skill-install.sh' | bash -s -- --skill 'dc-data-query' --version 'latest' --sync-tools codex
       ```
     - **Windows（PowerShell）**：
       ```powershell
       powershell -NoProfile -ExecutionPolicy Bypass -Command "iex (irm -UseBasicParsing 'https://platform-eaglelab.tcl.com/tcl-skills-hub-api/cli/install/skill-install.ps1'); Install-TclSkillHubSkill -SkillName 'dc-data-query' -Version 'latest' -SyncTools 'codex'"
       ```
   - 若因沙箱禁网无法自动安装，则运行 `check_env.py --open-missing` 为用户打开 **https://platform-eaglelab.tcl.com/skill-page/** 和本机终端/PowerShell，并把上面对应系统的官方安装命令发给用户直接粘贴回车执行（也可在网页勾选 `Codex` 后点击「复制」粘贴执行）。
3. **③ 星云表权限与 Codex 联网审批**：
   - 查数全程自动走用户本机 Key 对应的个人星云账号权限；Codex 弹出联网/命令执行/文件读写审批时提示用户点允许。若星云接口返回无某表权限，直接展示报错并提示用户去星云平台申请该表只读权限。
4. **④ 若仅走「本地 Excel / CSV 分析」**：
   - 无需配置星云密钥与 `dc-data-query`，只需用户提供 `.xlsx` / `.csv` 路径；若读 `.xlsx` 缺少 `openpyxl`，自动执行或提示用户执行 `pip install openpyxl`。

> **权限沟通原则**：一次性把缺失项和需要用户放行的权限用简洁清单列出来，让用户确认/补齐后再进入查数；切勿把完整密钥写入对话、日志、SQL 或输出文件。

### 第 1 步：明确分析范围（缺项先确认，不猜测）

确认以下 4 项要素；若用户未说明，与第 0 步权限清单合并一次询问：
1. **数据来源与环境**：星云数仓直查（国内 `tencent-prod` / 海外 `europe-aws-prod` / `us-azure-prod`）或本地 `.xlsx` / `.csv` 路径
2. **目标机芯 / 平台范围**：如单机芯（`T966D5 / 0018`）、四大机芯（`MT9653 / MT9655 / TC8000 / RT2881`）、五大机芯（含 `RT2875P`）或全盘
3. **统计时间周期**：完全由用户自行指定起止日期（或“最近 N 天”）；若用户未提供，务必先询问，严禁套用历史固定日期。
4. **交付物要求**：默认产出「交互式 HTML 看板」；如需同步产出 Markdown 验收报告，一并生成

### 第 2 步：加载口径与取数

- **核对机芯映射口径**：读取 [references/chassis-mapping.md](./references/chassis-mapping.md)，确保 `CASE WHEN` 规则与团队统一口径一致，严禁手写臆测的匹配规则。
- **核对指标与字段口径**：读取 [references/metrics-and-schema.md](./references/metrics-and-schema.md)，特别注意国内（`dnum`）与海外（`autodid`）设备去重键差异、错误码集合及数据质检项。
- **方式 A：星云数仓直查（推荐）**：
  1. 使用第 0 步 `check_env.py` 探测到的 `dc-data-query` 脚本路径，严格遵循 `dc-data-query` Skill 规范：先调 `sources` 验证数据源与引擎，必要时用 `schema` 核实字段名，绝不猜表名或列名。
  2. 参考 [references/sql-templates.md](./references/sql-templates.md) 组装聚合 SQL（优先在数仓侧完成 `GROUP BY` 聚合，避免拉取全量明细）。
  3. 仅当需要全量明细且超过同步上限时，先向用户确认再使用 `submit` + `poll` 异步导出。
- **方式 B：本地 Excel / CSV 分析**：
  1. 使用 Python（`pandas` / `openpyxl` / `csv`）读取文件，先检查列名、时间范围、空值比例与半日截断情况。
  2. 复用 [references/chassis-mapping.md](./references/chassis-mapping.md) 的规则打上标准 `chassis` 标签，并按 [references/metrics-and-schema.md](./references/metrics-and-schema.md) 计算相同结构的汇总与日趋势指标。

### 第 3 步：数据质检与口径披露

生成看板或报告前，必须核对以下 5 项，并在看板副标题或报告开头如实注明：
1. **实际有数区间**：表内 `MIN(dt) ~ MAX(dt)` 是否短于用户指定周期，或首尾日是否为半日截断数据（月度/前后半程对比一律以**日均口径**为准）。
2. **机芯覆盖率**：目标机芯 UV/PV 占全盘比例，未命中（`OTHER`）部分的主要构成。
3. **设备去重键**：明确注明按 `dnum`（国内）还是 `autodid`（海外）去重。
4. **版本/字段缺失异常**：例如老版本缺失启动埋点、或某些海外导表 `device_model` 缺失时，必须披露剔除或兜底逻辑。
5. **数值零误差核对**：各机芯相加是否等于 `ALL`/合计（注意跨日 UV 汇总与去重总 UV 的差异，严禁将日 UV 直接相加作为周期总 UV）。

### 第 4 步：组装标准 JSON 并生成交互式 HTML 看板

1. 将统计结果整理为标准 `payload.json`（字段格式参考 [examples/sample_payload.json](./examples/sample_payload.json)）。
2. 运行内置生成器脚本生成**完全离线、零外链依赖**的单文件 HTML 看板：
   ```bash
   python3 <skill_dir>/scripts/build_dashboard.py \
     --input <payload.json> \
     --output <输出路径.html>
   ```
3. 校验生成结果：
   - 确认脚本退出码为 `0` 且输出 `✅ Dashboard generated`
   - 确认输出文件非空且不包含未替换的占位符

### 第 5 步：输出交付物与核心结论

- 给出生成的 HTML 看板文件路径（以及可选的 Markdown 报告路径）。
- 用 3–5 条简明要点总结核心数据结论（规模与增长、完成率/全检率、故障检出与复测恢复、高风险机芯/机型/固件预警）。
- 如调用了 `dc-data-query`，务必按其要求完成对应的调用上报。

---

## 约束与红线

- **绝不编造数据**：所有 KPI、日趋势、漏斗和错误码必须来自星云真实查询结果或本地文件计算结果；0 样本机芯如实标 `0` 或 `—`。
- **绝不泄露密钥**：严禁在回复、日志、SQL、JSON 或 HTML 中读取、复述或打印 `TCL_SKILL_USER_KEY` 或 `~/.env/skill-hub-user-key` 明文。
- **默认离线可用**：生成的 HTML 看板不得依赖外网 CDN（如 `gstatic.com`、`jsdelivr.net`），确保同事在内网/无代理环境下双击浏览器即可完整呈现。
