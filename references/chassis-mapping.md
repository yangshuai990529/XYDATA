# 电视机芯与平台码映射口径字典

在星云数仓查询或本地 Excel/CSV 分析中，统一使用以下机芯名称与匹配规则。判断优先级：**精确平台码/机芯关键字 (`devicetype`) 优先，固件前缀 (`tclosversion`) 兜底**。

## 一、标准机芯映射表

| 标准机芯名 | 平台码 | `devicetype` 匹配特征 | `tclosversion` 兜底特征 | 备注 |
|---|---|---|---|---|
| **MT9653-U** | `0012` | 含 `MT9653` 或 `-0012-` | 含 `V8-T653T11` / `V8-T653T12` / `0012T` | 国内 & 海外主力机芯 |
| **TC8000-GL** | `0013` | 含 `TC8000` 或 `-0013-` | 含 `V8-T800T11` / `V8-T800T12` / `V8-0013T16` / `V8-0013T17` | 重点关注视频/音画异常率 |
| **MT9655-U** | `0015` | 含 `MT9655` 或 `-0015-` | 含 `V8-0015T11` / `0015T` | 国内新旗舰主力（T7L/T7M/Q9L 等） |
| **RT2881-GL** | `0016` | 含 `RT2881` 或 `-0016-` | 含 `0016T` | 主要在海外有样本；国内表可能为 0 |
| **T966D5** | `0018` | 含 `T966D5` 或 `-0018-` | 含 `V8-0018T11` / `V8-0018T12` / `0018T` | 国内新平台（S11MPRO 等） |
| **RT2875P** | `0008` | 含 `RT2875` 或 `-0008-` | 含 `V8-R75PT` / `0008T` | 海外五大机芯之一（历史归入 OTHER 的主力） |

> 若业务新增机芯（如新型号芯片/平台码），在执行 SQL 前先跑一条 `GROUP BY devicetype, substr(tclosversion, 1, 12)` 的分布探测查询，确认实际字符串后再补充进本表。

---

## 二、标准 SQL `CASE WHEN` 片段（StarRocks / Hive / Spark 通用）

```sql
CASE
  WHEN UPPER(COALESCE(devicetype, '')) LIKE '%MT9653%'
    OR COALESCE(devicetype, '') LIKE '%-0012-%'
    OR UPPER(COALESCE(tclosversion, '')) LIKE '%T653T%'
    OR UPPER(COALESCE(tclosversion, '')) LIKE '%0012T%'
    THEN 'MT9653-U'
  WHEN UPPER(COALESCE(devicetype, '')) LIKE '%MT9655%'
    OR COALESCE(devicetype, '') LIKE '%-0015-%'
    OR UPPER(COALESCE(tclosversion, '')) LIKE '%0015T%'
    THEN 'MT9655-U'
  WHEN UPPER(COALESCE(devicetype, '')) LIKE '%TC8000%'
    OR COALESCE(devicetype, '') LIKE '%-0013-%'
    OR UPPER(COALESCE(tclosversion, '')) LIKE '%T800T%'
    OR UPPER(COALESCE(tclosversion, '')) LIKE '%0013T%'
    THEN 'TC8000-GL'
  WHEN UPPER(COALESCE(devicetype, '')) LIKE '%RT2881%'
    OR COALESCE(devicetype, '') LIKE '%-0016-%'
    OR UPPER(COALESCE(tclosversion, '')) LIKE '%0016T%'
    THEN 'RT2881-GL'
  WHEN UPPER(COALESCE(devicetype, '')) LIKE '%T966D5%'
    OR COALESCE(devicetype, '') LIKE '%-0018-%'
    OR UPPER(COALESCE(tclosversion, '')) LIKE '%0018T%'
    THEN 'T966D5'
  WHEN UPPER(COALESCE(devicetype, '')) LIKE '%RT2875%'
    OR COALESCE(devicetype, '') LIKE '%-0008-%'
    OR UPPER(COALESCE(tclosversion, '')) LIKE '%R75PT%'
    OR UPPER(COALESCE(tclosversion, '')) LIKE '%0008T%'
    THEN 'RT2875P'
  ELSE 'OTHER'
END AS chassis
```

## 三、Python 本地清洗等价函数（用于 Excel / CSV）

```python
def map_chassis(devicetype: str = "", tclosversion: str = "") -> str:
    dt = str(devicetype or "").upper()
    osv = str(tclosversion or "").upper()
    if "MT9653" in dt or "-0012-" in dt or "T653T" in osv or "0012T" in osv:
        return "MT9653-U"
    if "MT9655" in dt or "-0015-" in dt or "0015T" in osv:
        return "MT9655-U"
    if "TC8000" in dt or "-0013-" in dt or "T800T" in osv or "0013T" in osv:
        return "TC8000-GL"
    if "RT2881" in dt or "-0016-" in dt or "0016T" in osv:
        return "RT2881-GL"
    if "T966D5" in dt or "-0018-" in dt or "0018T" in osv:
        return "T966D5"
    if "RT2875" in dt or "-0008-" in dt or "R75PT" in osv or "0008T" in osv:
        return "RT2875P"
    return "OTHER"
```

## 四、常见注意事项

1. **海外导表缺失陷阱**：部分离线导出的海外 Excel 表中 `device_model` 缺失率高达 99%+，此时优先改查星云 `europe-aws-prod` 原始表，利用 `devicetype` + `tclosversion` 识别机芯。
2. **归类前先看 `OTHER` 占比**：若 `OTHER` 占比超过 15%，务必顺手查一次 `OTHER` 下的 Top 10 `devicetype` 与 `tclosversion`，避免遗漏主力机芯（例如海外表中 `RT2875P` 曾占近 30%）。
