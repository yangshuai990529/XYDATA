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

### 第 0 步：权限与环境自检（导入后首次使用必做，缺权限先向用户申请）

每次启动本 Skill 时，先运行只读自检脚本（不会读取或打印密钥明文）；若用户准备查星云且缺少密钥或 `dc-data-query`，加上 `--open-missing` **直接帮用户在浏览器打开对应网站**，同时清楚告诉用户在页面上要获取/安装什么：

```bash
# macOS / Linux 用 python3；Windows 若未配置 python3，改用 python 或 py -3
python3 <skill_dir>/scripts/check_env.py --open-missing
```

随后**必须根据自检结果与用户当前需求，主动向用户说明已打开的页面需要操作什么、还需要提供或放行哪些权限**，不可静默报错或跳过：

1. **若走「星云数仓直查」**，逐项确认；**凡是缺失的网页配置，直接帮用户打开对应网页并说明要拿什么 + 给出可复制粘贴的命令**：
   - **① 星云个人密钥（只配置到本地，不要粘贴在聊天里）**：
     - 若自检未检测到 `TCL_SKILL_USER_KEY` 且 `~/.env/skill-hub-user-key` 不存在：
       1. 通过 `--open-missing`（或直接用系统浏览器打开）为用户打开 **https://platform-eaglelab.tcl.com/skill-page/manage/keys**。
       2. 明确告诉用户：**“已帮你打开密钥管理页，请点击创建/复制你的个人 Key，然后复制下面这行命令把 `替换成你的Key` 改掉粘贴到终端执行即可（不要把 Key 直接发在聊天框里）”**：
       - **Windows（PowerShell）**：
         ```powershell
         New-Item -ItemType Directory -Force "$env:USERPROFILE\.env" | Out-Null; Set-Content -Path "$env:USERPROFILE\.env\skill-hub-user-key" -Value "TCL_SKILL_USER_KEY=替换成你的Key" -Encoding UTF8
         ```
       - **Mac / Linux（终端）**：
         ```bash
         mkdir -p ~/.env && echo 'TCL_SKILL_USER_KEY=替换成你的Key' > ~/.env/skill-hub-user-key && chmod 600 ~/.env/skill-hub-user-key
         ```
   - **② `dc-data-query` Skill**：
     - 若自检未找到 `dataquery.py`：
       1. 通过 `--open-missing` 为用户直接打开 **https://platform-eaglelab.tcl.com/skill-page/**。
       2. 明确告诉用户：**“已帮你打开公司 Skill 平台页，请在页面搜索并安装 `dc-data-query`，安装完成后回复我继续。”**
   - **③ 星云平台环境与表只读权限**：
     - 查数自动使用用户自己的星云 Key 及对应账号权限；若接口返回无表权限，将原始报错告知用户并提示其在星云平台申请对应环境（`tencent-prod` / `europe-aws-prod`）与表的只读权限。
   - **④ Codex 沙箱运行与联网权限**：
     - 当 Codex 需要联网查星云、执行 Python 脚本或写入看板文件时，明确提示用户在审批弹窗点击放行（或告知用户直接粘贴确认）。
2. **若走「本地 Excel / CSV 分析」**，确认并提示用户：
   - 请用户提供本地 `.xlsx` / `.csv` 文件路径（或将其放入当前工作区）。
   - 若为 `.xlsx` 且自检缺少 `openpyxl`，直接给出可复制命令 `pip install openpyxl`（或提示改传 `.csv` 文件）。
   - 放行工作区写文件权限（用于输出 `.html` 看板和 `.md` 报告）。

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
