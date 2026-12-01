# 星云数仓标准化 SQL 模板

使用前请将以下占位符替换为当前任务的真实值（务必先用 `dc-data-query schema` 确认真实字段名）：
- `{{TABLE}}`：目标表名，如 `report.tb_ee1ad15811574934919ca0fc4659dec6_3b0e795258`
- `{{DID}}`：设备去重键，国内通常为 `dnum`，海外通常为 `autodid`
- `{{DT}}`：日期字段（如 `dt` 或 `substr(event_time, 1, 10)`，确保格式为 `YYYY-MM-DD`）
- `{{START_DT}}` / `{{END_DT}}`：统计起止日期，如 `'2026-10-18'` 与 `'2026-11-20'`
- `{{CHASSIS_CASE}}`：来自 [chassis-mapping.md](./chassis-mapping.md) 的标准 `CASE WHEN ... END` 表达式

---

## 模板 1：数据质检与实际有数区间探查（必跑）

快速确认表内真实日期范围、总 PV/UV 以及各机芯分布，防止漏掉未映射的主力机芯：

```sql
SELECT
  {{CHASSIS_CASE}} AS chassis,
  MIN({{DT}}) AS min_dt,
  MAX({{DT}}) AS max_dt,
  COUNT(DISTINCT {{DT}}) AS active_days,
  COUNT(*) AS pv,
  COUNT(DISTINCT {{DID}}) AS uv
FROM {{TABLE}}
WHERE {{DT}} BETWEEN {{START_DT}} AND {{END_DT}}
GROUP BY 1
ORDER BY uv DESC
```

---

## 模板 2：分机芯核心 KPI + 漏斗 + 复测恢复 + 跨日复访（一次出全量 `kpis`）

> 将设备先按 `(chassis, did)` 聚合，再按 `chassis` 汇总，确保与看板 `PAYLOAD.kpis` 100% 对应。

```sql
WITH base AS (
  SELECT
    {{CHASSIS_CASE}} AS chassis,
    {{DID}} AS did,
    {{DT}} AS dt,
    errorcode
  FROM {{TABLE}}
  WHERE {{DT}} BETWEEN {{START_DT}} AND {{END_DT}}
    AND {{DID}} IS NOT NULL AND {{DID}} <> ''
),
dev_agg AS (
  SELECT
    chassis,
    did,
    COUNT(*) AS dev_pv,
    COUNT(DISTINCT dt) AS active_days,
    MAX(CASE WHEN errorcode = 'SYS_PIC_UNERR' THEN 1 ELSE 0 END) AS pic_ok,
    MAX(CASE WHEN errorcode = 'SYS_PIC_100001' THEN 1 ELSE 0 END) AS pic_err,
    MAX(CASE WHEN errorcode = 'SYS_VEDIO_UNERR' THEN 1 ELSE 0 END) AS vid_ok,
    MAX(CASE WHEN errorcode = 'SYS_VEDIO_200001' THEN 1 ELSE 0 END) AS vid_err,
    MAX(CASE WHEN errorcode = 'SYS_AUDIO_UNERR' THEN 1 ELSE 0 END) AS aud_ok,
    MAX(CASE WHEN errorcode LIKE 'SYS_AUDIO_3%' THEN 1 ELSE 0 END) AS aud_err
  FROM base
  GROUP BY chassis, did
),
dev_flags AS (
  SELECT
    chassis,
    did,
    dev_pv,
    active_days,
    CASE WHEN (pic_ok + pic_err + vid_ok + vid_err + aud_ok + aud_err) > 0 THEN 1 ELSE 0 END AS is_tested,
    CASE WHEN (pic_ok + pic_err) > 0 AND (vid_ok + vid_err) > 0 AND (aud_ok + aud_err) > 0 THEN 1 ELSE 0 END AS is_all3,
    CASE WHEN (pic_err + vid_err + aud_err) > 0 THEN 1 ELSE 0 END AS is_fault,
    CASE WHEN (pic_err = 1 AND pic_ok = 1) OR (vid_err = 1 AND vid_ok = 1) OR (aud_err = 1 AND aud_ok = 1) THEN 1 ELSE 0 END AS is_recov
  FROM dev_agg
)
SELECT
  chassis,
  SUM(dev_pv) AS pv,
  COUNT(*) AS uv,
  SUM(is_tested) AS tested,
  SUM(is_all3) AS all3,
  SUM(is_fault) AS fault,
  SUM(is_recov) AS recov,
  SUM(CASE WHEN is_fault = 1 AND active_days >= 2 THEN 1 ELSE 0 END) AS fault_mday,
  SUM(CASE WHEN is_tested = 1 AND is_fault = 0 THEN 1 ELSE 0 END) AS ok_only,
  SUM(CASE WHEN is_tested = 1 AND is_fault = 0 AND active_days >= 2 THEN 1 ELSE 0 END) AS ok_mday
FROM dev_flags
GROUP BY chassis
ORDER BY uv DESC
```

> **注意**：若需要全盘合计（`ALL`），建议把 `chassis` 替换为 `'ALL'` 再跑一次（或用 `GROUPING SETS`），避免极少数设备因固件/机型字段变更跨机芯被重复计数。

---

## 模板 3：分机芯每日趋势（对应看板 `PAYLOAD.daily`）

```sql
SELECT
  {{CHASSIS_CASE}} AS chassis,
  {{DT}} AS d,
  COUNT(*) AS pv,
  COUNT(DISTINCT {{DID}}) AS uv,
  COUNT(DISTINCT CASE
    WHEN errorcode IN ('SYS_PIC_100001', 'SYS_VEDIO_200001') OR errorcode LIKE 'SYS_AUDIO_3%'
    THEN {{DID}} END
  ) AS fault
FROM {{TABLE}}
WHERE {{DT}} BETWEEN {{START_DT}} AND {{END_DT}}
  AND {{DID}} IS NOT NULL AND {{DID}} <> ''
GROUP BY 1, 2
ORDER BY 1, 2
```

> 同理，去掉 `chassis` 分组即可得到 `ALL` 的每日精确趋势。日期的 `wd`（0=周一..6=周日）可在 Python 组装 `payload.json` 时由 `datetime.strptime(d, "%Y-%m-%d").weekday()` 自动计算，避免不同 SQL 引擎 `DAYOFWEEK` 起始日不一致。

---

## 模板 4：三大核心模块（画/视/音）正常与异常明细（对应看板 `PAYLOAD.modules`）

```sql
SELECT
  {{CHASSIS_CASE}} AS chassis,
  errorcode,
  COUNT(*) AS pv,
  COUNT(DISTINCT {{DID}}) AS uv
FROM {{TABLE}}
WHERE {{DT}} BETWEEN {{START_DT}} AND {{END_DT}}
  AND (
    errorcode IN ('SYS_PIC_UNERR', 'SYS_PIC_100001', 'SYS_VEDIO_UNERR', 'SYS_VEDIO_200001', 'SYS_AUDIO_UNERR')
    OR errorcode LIKE 'SYS_AUDIO_3%'
  )
GROUP BY 1, 2
ORDER BY 1, pv DESC
```

---

## 模板 5：机型 / 固件异常率下钻排查（质量预警 Top N）

用于定位特定机芯下的高异常率机型或固件版本（按需把 `devicetype` 替换为 `tclosversion` 或 `country`）：

```sql
WITH dev AS (
  SELECT
    {{CHASSIS_CASE}} AS chassis,
    devicetype,
    {{DID}} AS did,
    MAX(CASE WHEN errorcode IN ('SYS_PIC_UNERR','SYS_PIC_100001','SYS_VEDIO_UNERR','SYS_VEDIO_200001','SYS_AUDIO_UNERR') OR errorcode LIKE 'SYS_AUDIO_3%' THEN 1 ELSE 0 END) AS is_tested,
    MAX(CASE WHEN errorcode IN ('SYS_PIC_100001','SYS_VEDIO_200001') OR errorcode LIKE 'SYS_AUDIO_3%' THEN 1 ELSE 0 END) AS is_fault
  FROM {{TABLE}}
  WHERE {{DT}} BETWEEN {{START_DT}} AND {{END_DT}}
    AND {{DID}} IS NOT NULL AND {{DID}} <> ''
  GROUP BY 1, 2, 3
)
SELECT
  chassis,
  devicetype,
  COUNT(*) AS uv,
  SUM(is_tested) AS tested_uv,
  SUM(is_fault) AS fault_uv,
  ROUND(SUM(is_fault) * 100.0 / NULLIF(SUM(is_tested), 0), 2) AS fault_rate_pct
FROM dev
GROUP BY 1, 2
HAVING COUNT(*) >= 30
ORDER BY fault_rate_pct DESC, uv DESC
LIMIT 30
```
