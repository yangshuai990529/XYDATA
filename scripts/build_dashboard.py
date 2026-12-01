#!/usr/bin/env python3
"""
Standardized TV Chassis Analytics Dashboard Generator.
Generates a 100% offline, self-contained interactive HTML dashboard from a JSON payload.

Usage:
    python3 build_dashboard.py --input payload.json --output dashboard.html
    python3 build_dashboard.py --input payload.json --validate-only
"""

from __future__ import annotations

import argparse
import datetime as dt
import html
import json
import sys
from pathlib import Path
from typing import Any, Dict, List

REQUIRED_KPI_FIELDS = [
    "pv",
    "uv",
    "tested",
    "all3",
    "fault",
    "recov",
    "fault_mday",
    "ok_only",
    "ok_mday",
]


def validate_and_normalize(data: Dict[str, Any]) -> Dict[str, Any]:
    """Validate payload structure and auto-fill missing weekday (wd) fields."""
    errors: List[str] = []

    if not isinstance(data, dict):
        raise ValueError("Payload root must be a JSON object.")

    meta = data.get("meta")
    if not isinstance(meta, dict):
        errors.append("Missing required object: 'meta'")
    else:
        for f in ("title", "period"):
            if not meta.get(f):
                errors.append(f"Missing required meta field: 'meta.{f}'")

    kpis = data.get("kpis")
    daily = data.get("daily")
    if not isinstance(kpis, dict) or not kpis:
        errors.append("Missing or empty required object: 'kpis'")
    if not isinstance(daily, dict) or not daily:
        errors.append("Missing or empty required object: 'daily'")

    series_order = data.get("series")
    if not series_order:
        # Infer series order from kpis keys
        series_order = [{"key": k, "label": k} for k in (kpis or {}).keys()]
    elif not isinstance(series_order, list):
        errors.append("'series' must be a list of {key, label} objects")

    if isinstance(kpis, dict) and isinstance(daily, dict) and isinstance(series_order, list):
        for item in series_order:
            key = item.get("key") if isinstance(item, dict) else None
            if not key:
                errors.append(f"Invalid series item (missing 'key'): {item}")
                continue
            if key not in kpis:
                errors.append(f"Series '{key}' missing from 'kpis'")
            else:
                kobj = kpis[key]
                for field in REQUIRED_KPI_FIELDS:
                    if field not in kobj or not isinstance(kobj[field], (int, float)):
                        errors.append(f"kpis['{key}'].{field} must be a number")
            if key not in daily or not isinstance(daily[key], list) or not daily[key]:
                errors.append(f"Series '{key}' missing or empty in 'daily'")
            else:
                for idx, row in enumerate(daily[key]):
                    d_str = row.get("d")
                    if not d_str:
                        errors.append(f"daily['{key}'][{idx}] missing 'd' (YYYY-MM-DD)")
                        continue
                    if "wd" not in row or row["wd"] is None:
                        try:
                            row["wd"] = dt.datetime.strptime(d_str[:10], "%Y-%m-%d").weekday()
                        except ValueError:
                            errors.append(
                                f"daily['{key}'][{idx}].d='{d_str}' is not valid YYYY-MM-DD"
                            )
                    for mf in ("uv", "fault", "pv"):
                        if mf not in row or not isinstance(row[mf], (int, float)):
                            errors.append(f"daily['{key}'][{idx}].{mf} must be a number")

    if errors:
        raise ValueError("Payload validation failed:\n  - " + "\n  - ".join(errors))

    normalized = dict(data)
    normalized["series"] = series_order
    if "default_series" not in normalized or normalized["default_series"] not in kpis:
        normalized["default_series"] = series_order[0]["key"]
    return normalized


HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>__PAGE_TITLE__</title>
<style>
  :root {
    --bg: #f8fafc;
    --card: #ffffff;
    --border: #e2e8f0;
    --fg: #0f172a;
    --muted: #64748b;
    --primary: #2563eb;
    --primary-fg: #ffffff;
    --secondary: #f1f5f9;
    --success: #16a34a;
    --warning: #ca8a04;
    --error: #dc2626;
    --chart-1: #2563eb;
    --chart-2: #0ea5e9;
    --chart-3: #c2590a;
    --chart-ma: #a18a2a;
    --shadow: 0 1px 2px rgba(15, 23, 42, 0.05);
  }
  @media (prefers-color-scheme: dark) {
    :root {
      --bg: #0b1120;
      --card: #111827;
      --border: #1f2937;
      --fg: #f1f5f9;
      --muted: #94a3b8;
      --primary: #3b82f6;
      --primary-fg: #ffffff;
      --secondary: #1e293b;
      --success: #22c55e;
      --warning: #eab308;
      --error: #ef4444;
      --chart-1: #3b82f6;
      --chart-2: #38bdf8;
      --chart-3: #ea580c;
      --chart-ma: #eab308;
      --shadow: 0 1px 3px rgba(0, 0, 0, 0.35);
    }
  }
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body {
    background: var(--bg);
    color: var(--fg);
    font-family: -apple-system, BlinkMacSystemFont, "PingFang SC", "Microsoft YaHei", "Segoe UI", Roboto, sans-serif;
    -webkit-font-smoothing: antialiased;
    padding: 20px;
    line-height: 1.5;
  }
  .container { max-width: 1220px; margin: 0 auto; display: flex; flex-direction: column; gap: 18px; }
  .card {
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 16px 18px;
    box-shadow: var(--shadow);
  }
  .tabular { font-variant-numeric: tabular-nums; }
  .muted { color: var(--muted); }
  .mono { font-family: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace; }

  /* Header */
  .header {
    display: flex;
    flex-wrap: wrap;
    align-items: flex-end;
    justify-content: space-between;
    gap: 12px;
    padding-bottom: 14px;
    border-bottom: 1px solid var(--border);
  }
  .meta-row { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; font-size: 12px; margin-bottom: 6px; }
  .badge {
    display: inline-block;
    padding: 2px 8px;
    border-radius: 6px;
    background: rgba(37, 99, 235, 0.12);
    color: var(--primary);
    font-weight: 600;
  }
  .source-pill {
    font-size: 11px;
    color: var(--muted);
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: 8px;
    padding: 4px 10px;
  }
  h1 { font-size: 22px; font-weight: 700; letter-spacing: -0.01em; }
  h2 { font-size: 15px; font-weight: 600; }

  /* Buttons */
  .btn-group { display: flex; flex-wrap: wrap; gap: 6px; align-items: center; }
  .seg-btn {
    cursor: pointer;
    padding: 5px 11px;
    border-radius: 8px;
    font-size: 12px;
    font-weight: 500;
    border: 1px solid var(--border);
    background: var(--card);
    color: var(--fg);
    transition: all 0.14s ease;
  }
  .seg-btn:hover { border-color: var(--primary); }
  .seg-btn.active {
    background: var(--primary);
    color: var(--primary-fg);
    border-color: var(--primary);
  }

  /* Grids */
  .kpi-grid { display: grid; grid-template-columns: repeat(5, minmax(0, 1fr)); gap: 12px; }
  .main-grid { display: grid; grid-template-columns: minmax(0, 7fr) minmax(0, 5fr); gap: 16px; }
  .mod-grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 14px; }
  @media (max-width: 1024px) {
    .kpi-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
    .main-grid { grid-template-columns: 1fr; }
    .mod-grid { grid-template-columns: 1fr; }
  }

  /* KPI Cards */
  .kpi-card { display: flex; flex-direction: column; justify-content: space-between; min-height: 110px; }
  .kpi-label { font-size: 12px; color: var(--muted); }
  .kpi-val { font-size: 26px; font-weight: 700; margin: 6px 0; line-height: 1.15; }
  .kpi-sub { font-size: 12px; color: var(--muted); }

  /* Chart */
  .chart-head { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: flex-start; gap: 10px; margin-bottom: 12px; }
  .chart-wrap { position: relative; width: 100%; }
  #bar-svg { width: 100%; height: 260px; display: block; overflow: visible; }
  .tooltip-box {
    pointer-events: none;
    position: absolute;
    opacity: 0;
    transition: opacity 0.12s ease;
    background: var(--card);
    border: 1px solid var(--border);
    border-radius: 8px;
    padding: 8px 10px;
    font-size: 12px;
    box-shadow: 0 6px 18px rgba(0, 0, 0, 0.14);
    z-index: 30;
    min-width: 190px;
  }
  .chart-footer {
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    align-items: center;
    gap: 10px;
    padding-top: 12px;
    margin-top: 10px;
    border-top: 1px solid var(--border);
    font-size: 12px;
    color: var(--muted);
  }
  .legend { display: flex; flex-wrap: wrap; gap: 14px; align-items: center; }
  .legend-item { display: inline-flex; align-items: center; gap: 6px; }
  .swatch { width: 10px; height: 10px; border-radius: 2px; display: inline-block; }
  .swatch-line { width: 14px; height: 2px; display: inline-block; }

  /* Funnel */
  .funnel-list { display: flex; flex-direction: column; gap: 14px; margin-top: 14px; }
  .funnel-row-head { display: flex; justify-content: space-between; font-size: 12px; margin-bottom: 4px; }
  .bar-track { height: 9px; border-radius: 999px; background: var(--secondary); overflow: hidden; }
  .bar-fill { height: 100%; border-radius: 999px; transition: width 0.25s ease; }
  .funnel-sub { font-size: 11px; color: var(--muted); margin-top: 3px; }
  .funnel-footer {
    margin-top: 16px;
    padding-top: 12px;
    border-top: 1px solid var(--border);
    font-size: 12px;
    display: flex;
    flex-direction: column;
    gap: 6px;
  }
  .kv-line { display: flex; justify-content: space-between; gap: 8px; }

  /* Module cards */
  .mod-head { display: flex; justify-content: space-between; align-items: center; margin-bottom: 10px; }
  .mod-pill { font-size: 11px; font-weight: 700; padding: 2px 8px; border-radius: 6px; }
  .mod-lines { display: flex; flex-direction: column; gap: 5px; font-size: 12px; margin-bottom: 10px; }

  /* Table */
  .table-wrap { overflow-x: auto; }
  table { width: 100%; border-collapse: collapse; font-size: 12px; }
  th {
    text-align: right;
    padding: 8px 10px;
    color: var(--muted);
    font-weight: 500;
    border-bottom: 1px solid var(--border);
    white-space: nowrap;
  }
  th:first-child, td:first-child { text-align: left; padding-left: 4px; }
  td {
    text-align: right;
    padding: 9px 10px;
    border-bottom: 1px solid var(--border);
    white-space: nowrap;
  }
  tbody tr { transition: background 0.12s ease; }
  tbody tr.clickable { cursor: pointer; }
  tbody tr.clickable:hover { background: var(--secondary); }
  tbody tr.row-highlight { font-weight: 600; background: var(--secondary); }
  tbody tr.row-active td:first-child { color: var(--primary); font-weight: 700; }

  /* Notes */
  .notes-list { list-style: disc; padding-left: 18px; font-size: 13px; display: flex; flex-direction: column; gap: 6px; margin-top: 8px; }

  svg text { user-select: none; }
</style>
</head>
<body>
<div class="container">

  <!-- Header -->
  <header class="header">
    <div>
      <div class="meta-row">
        <span class="badge" id="meta-badge"></span>
        <span class="muted" id="meta-period"></span>
        <span class="source-pill mono" id="meta-source" style="display:none"></span>
      </div>
      <h1 id="meta-title"></h1>
    </div>
    <div class="btn-group" id="chassis-selector"></div>
  </header>

  <!-- Row 1: 5 KPI Cards -->
  <section class="kpi-grid" id="kpi-strip"></section>

  <!-- Row 2: Daily Trend + Device-Level Funnel -->
  <section class="main-grid">
    <div class="card" style="display:flex;flex-direction:column;justify-content:space-between;">
      <div>
        <div class="chart-head">
          <div>
            <h2 id="trend-title">每日使用与故障检出趋势</h2>
            <p class="muted tabular" style="font-size:12px;margin-top:2px;" id="trend-sub"></p>
          </div>
          <div class="btn-group" id="metric-toggle">
            <button data-m="uv" class="seg-btn active">总设备 UV</button>
            <button data-m="fault" class="seg-btn">故障设备</button>
            <button data-m="pv" class="seg-btn">总上报 PV</button>
          </div>
        </div>
        <div class="chart-wrap" id="chart-wrap">
          <svg id="bar-svg"></svg>
          <div id="bar-tip" class="tooltip-box"></div>
        </div>
      </div>
      <div class="chart-footer">
        <div class="legend">
          <span class="legend-item"><span class="swatch" style="background:var(--chart-1)"></span>工作日</span>
          <span class="legend-item"><span class="swatch" style="background:var(--chart-3)"></span>周末（周六/日）</span>
          <span class="legend-item"><span class="swatch-line" style="background:var(--chart-ma)"></span>7日移动均值</span>
        </div>
        <div class="tabular" style="font-weight:500;" id="half-summary"></div>
      </div>
    </div>

    <div class="card" style="display:flex;flex-direction:column;justify-content:space-between;">
      <div>
        <h2>用户态价值漏斗（设备级）</h2>
        <p class="muted" style="font-size:12px;margin-top:2px;">衡量“触达 → 完成诊断 → 发现问题 → 疑似恢复”</p>
        <div class="funnel-list" id="funnel-bars"></div>
      </div>
      <div class="funnel-footer tabular" id="funnel-footer"></div>
    </div>
  </section>

  <!-- Optional Row 3: Module Breakdown -->
  <section class="mod-grid" id="modules-section" style="display:none;"></section>

  <!-- Optional Row 4: Multi-Chassis Comparison Table -->
  <section class="card" id="table-section" style="display:none;">
    <div style="display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:8px;margin-bottom:10px;">
      <h2 id="table-title">各机芯核心指标对照表</h2>
      <span class="muted" style="font-size:12px;" id="table-hint">点击任意行可联动切换上方图表与漏斗</span>
    </div>
    <div class="table-wrap">
      <table class="tabular">
        <thead>
          <tr>
            <th>机芯 / 分组</th>
            <th>触达 UV</th>
            <th>总上报 PV</th>
            <th>完成检测 (≥1项)</th>
            <th>三项全检</th>
            <th>故障检出 (占完成)</th>
            <th>疑似复测恢复</th>
            <th>故障 / 正常跨日复访</th>
          </tr>
        </thead>
        <tbody id="summary-tbody"></tbody>
      </table>
    </div>
  </section>

  <!-- Optional Row 5: Key Insights / Quality Alerts -->
  <section class="card" id="notes-section" style="display:none;">
    <h2>核心结论与质量预警</h2>
    <ul class="notes-list" id="notes-list"></ul>
  </section>

</div>

<script>
const PAYLOAD = __PAYLOAD_JSON__;
const WD_NAMES = ['周一', '周二', '周三', '周四', '周五', '周六', '周日'];

let curKey = PAYLOAD.default_series || PAYLOAD.series[0].key;
let curMetric = 'uv';

function pct(a, b) {
  return b > 0 ? (a / b * 100).toFixed(1) : '0.0';
}

function fmt(n) {
  return Number(n || 0).toLocaleString();
}

function esc(s) {
  return String(s ?? '').replace(/[&<>"']/g, c => ({
    '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'
  }[c]));
}

function initHeader() {
  const m = PAYLOAD.meta || {};
  document.getElementById('meta-badge').textContent = m.badge || '价值验收 · 机芯看板';
  document.getElementById('meta-period').textContent = '统计周期：' + (m.period || '');
  document.getElementById('meta-title').textContent = m.title || '机芯数据分析看板';
  if (m.source) {
    const el = document.getElementById('meta-source');
    el.textContent = m.source;
    el.style.display = 'inline-block';
  }

  const sel = document.getElementById('chassis-selector');
  if (PAYLOAD.series.length > 1) {
    sel.innerHTML = PAYLOAD.series.map(s => `
      <button data-ch="${esc(s.key)}" class="seg-btn ${s.key === curKey ? 'active' : ''}">${esc(s.label)}</button>
    `).join('');
    sel.querySelectorAll('.seg-btn').forEach(btn => {
      btn.addEventListener('click', () => {
        setActiveSeries(btn.dataset.ch);
      });
    });
  } else {
    sel.style.display = 'none';
  }
}

function setActiveSeries(key) {
  if (!PAYLOAD.kpis[key]) return;
  curKey = key;
  document.querySelectorAll('#chassis-selector .seg-btn').forEach(b => {
    b.classList.toggle('active', b.dataset.ch === curKey);
  });
  renderAll();
}

document.querySelectorAll('#metric-toggle .seg-btn').forEach(btn => {
  btn.addEventListener('click', () => {
    document.querySelectorAll('#metric-toggle .seg-btn').forEach(b => b.classList.remove('active'));
    btn.classList.add('active');
    curMetric = btn.dataset.m;
    drawChart();
  });
});

function renderKPIs() {
  const k = PAYLOAD.kpis[curKey];
  const arr = PAYLOAD.daily[curKey] || [];
  const avgUv = arr.length ? (arr.reduce((s, x) => s + x.uv, 0) / arr.length).toFixed(1) : '0.0';
  const mid = Math.max(1, Math.floor(arr.length / 2));
  const h1 = arr.slice(0, mid).reduce((s, x) => s + x.uv, 0) / mid;
  const h2 = arr.length > mid ? arr.slice(mid).reduce((s, x) => s + x.uv, 0) / (arr.length - mid) : h1;
  const hDiff = h1 > 0 ? ((h2 - h1) / h1 * 100) : 0;
  const hStr = (hDiff >= 0 ? '+' : '') + hDiff.toFixed(1) + '%';
  const onlyEnter = Math.max(0, k.uv - k.tested);

  document.getElementById('kpi-strip').innerHTML = `
    <div class="card kpi-card">
      <div class="kpi-label">触达独立设备 (UV)</div>
      <div class="kpi-val tabular">${fmt(k.uv)}</div>
      <div class="kpi-sub tabular">日均 <strong style="color:var(--fg)">${avgUv}</strong> 台 · 后半程 <strong style="color:${hDiff >= 0 ? 'var(--success)' : 'var(--muted)'}">${hStr}</strong></div>
    </div>
    <div class="card kpi-card">
      <div class="kpi-label">诊断完成率 (≥1项)</div>
      <div class="kpi-val tabular" style="color:var(--chart-1)">${pct(k.tested, k.uv)}%</div>
      <div class="kpi-sub tabular">${fmt(k.tested)} 台完成检测 · ${fmt(onlyEnter)} 台仅进入</div>
    </div>
    <div class="card kpi-card">
      <div class="kpi-label">三项全检率 (音/视/图)</div>
      <div class="kpi-val tabular" style="color:var(--chart-3)">${pct(k.all3, k.uv)}%</div>
      <div class="kpi-sub tabular">${fmt(k.all3)} 台完成完整三项检测</div>
    </div>
    <div class="card kpi-card">
      <div class="kpi-label">真实故障检出率</div>
      <div class="kpi-val tabular" style="color:var(--warning)">${pct(k.fault, k.tested)}%</div>
      <div class="kpi-sub tabular">${fmt(k.fault)} 台检出故障（占完成检测）</div>
    </div>
    <div class="card kpi-card">
      <div class="kpi-label">疑似复测恢复率</div>
      <div class="kpi-val tabular" style="color:var(--success)">${pct(k.recov, k.fault)}%</div>
      <div class="kpi-sub tabular">${fmt(k.recov)}/${fmt(k.fault)} 台同模块既报故障又报正常</div>
    </div>
  `;
}

function renderFunnel() {
  const k = PAYLOAD.kpis[curKey];
  const steps = [
    { label: '进入/触发诊断', sub: `全部上报设备（总上报 ${fmt(k.pv)} PV）`, val: k.uv, p: 100, col: 'var(--chart-1)' },
    { label: '完成至少 1 项检测', sub: '有效产出诊断结果', val: k.tested, p: k.uv ? k.tested / k.uv * 100 : 0, col: 'var(--chart-3)' },
    { label: '完成音/视/图全检', sub: '完整“一站式”检测体验', val: k.all3, p: k.uv ? k.all3 / k.uv * 100 : 0, col: 'var(--success)' },
    { label: '检出真实硬件/系统故障', sub: `占完成检测的 ${pct(k.fault, k.tested)}%`, val: k.fault, p: k.uv ? k.fault / k.uv * 100 : 0, col: 'var(--warning)' },
    { label: '疑似自愈/复测通过', sub: `占故障设备的 ${pct(k.recov, k.fault)}%`, val: k.recov, p: k.uv ? k.recov / k.uv * 100 : 0, col: 'var(--success)' }
  ];

  document.getElementById('funnel-bars').innerHTML = steps.map(s => `
    <div>
      <div class="funnel-row-head">
        <span style="font-weight:600">${s.label}</span>
        <span class="tabular"><strong>${fmt(s.val)}</strong> <span class="muted">(${s.p.toFixed(1)}%)</span></span>
      </div>
      <div class="bar-track">
        <div class="bar-fill" style="width:${Math.max(s.p, s.val > 0 ? 1.5 : 0).toFixed(1)}%;background:${s.col}"></div>
      </div>
      <div class="funnel-sub">${s.sub}</div>
    </div>
  `).join('');

  const fRate = k.fault > 0 ? (k.fault_mday / k.fault * 100) : 0;
  const oRate = k.ok_only > 0 ? (k.ok_mday / k.ok_only * 100) : 0;
  const ratioText = oRate > 0
    ? `故障设备跨日复访率是正常设备的 <strong style="color:var(--fg)">${(fRate / oRate).toFixed(2)} 倍</strong>`
    : '样本中暂无正常设备跨日复访对比基数';

  document.getElementById('funnel-footer').innerHTML = `
    <div class="kv-line"><span class="muted">故障设备跨日复访率</span><strong>${fRate.toFixed(1)}% (${fmt(k.fault_mday)}/${fmt(k.fault)})</strong></div>
    <div class="kv-line"><span class="muted">全通过设备跨日复访率</span><strong>${oRate.toFixed(1)}% (${fmt(k.ok_mday)}/${fmt(k.ok_only)})</strong></div>
    <div class="muted" style="margin-top:2px;">${ratioText}</div>
  `;
}

function drawChart() {
  const arr = PAYLOAD.daily[curKey] || [];
  const svg = document.getElementById('bar-svg');
  const wrap = document.getElementById('chart-wrap');
  const tip = document.getElementById('bar-tip');

  document.getElementById('trend-title').textContent = `${arr.length} 天每日使用与故障检出趋势`;

  const wknd = arr.filter(x => x.wd >= 5);
  const wkdy = arr.filter(x => x.wd < 5);
  const wkndAvg = wknd.length ? wknd.reduce((s, x) => s + x[curMetric], 0) / wknd.length : 0;
  const wkdyAvg = wkdy.length ? wkdy.reduce((s, x) => s + x[curMetric], 0) / wkdy.length : 0;
  const wkDiff = wkdyAvg > 0 ? ((wkndAvg - wkdyAvg) / wkdyAvg * 100) : 0;
  const unit = curMetric === 'pv' ? '次' : '台';
  document.getElementById('trend-sub').textContent =
    `周末日均 ${wkndAvg.toFixed(1)} ${unit} vs 工作日日均 ${wkdyAvg.toFixed(1)} ${unit}（${wkDiff >= 0 ? '+' : ''}${wkDiff.toFixed(1)}%）`;

  const mid = Math.max(1, Math.floor(arr.length / 2));
  const h1 = arr.slice(0, mid).reduce((s, x) => s + x[curMetric], 0) / mid;
  const h2 = arr.length > mid ? arr.slice(mid).reduce((s, x) => s + x[curMetric], 0) / (arr.length - mid) : h1;
  document.getElementById('half-summary').textContent = `前半程日均 ${h1.toFixed(1)} → 后半程日均 ${h2.toFixed(1)}`;

  const W = wrap.clientWidth || 640;
  const H = 260;
  const pad = { t: 16, r: 12, b: 28, l: 42 };
  const cw = W - pad.l - pad.r;
  const ch = H - pad.t - pad.b;

  const vals = arr.map(x => x[curMetric]);
  const maxV = Math.max(...vals, 4) * 1.15;
  const slotW = arr.length ? cw / arr.length : cw;
  const barW = Math.max(Math.min(slotW * 0.62, 24), 4);

  let htmlStr = '';
  for (let i = 0; i <= 4; i++) {
    const v = Math.round(maxV / 4 * i);
    const y = pad.t + ch - (v / maxV) * ch;
    htmlStr += `<line x1="${pad.l}" y1="${y}" x2="${W - pad.r}" y2="${y}" stroke="var(--border)" stroke-dasharray="2,3"/>`;
    htmlStr += `<text x="${pad.l - 6}" y="${y + 4}" text-anchor="end" font-size="11" fill="var(--muted)">${v}</text>`;
  }

  const stepLabel = Math.max(1, Math.ceil(arr.length / 7));
  const centers = [];
  arr.forEach((item, idx) => {
    const cx = pad.l + idx * slotW + slotW / 2;
    const v = item[curMetric];
    const bh = (v / maxV) * ch;
    const y = pad.t + ch - bh;
    const fill = item.wd >= 5 ? 'var(--chart-3)' : 'var(--chart-1)';
    htmlStr += `<rect x="${cx - barW / 2}" y="${y}" width="${barW}" height="${Math.max(bh, 0)}" rx="3" fill="${fill}" opacity="0.92"/>`;
    centers.push(cx);
    if (idx === 0 || idx === arr.length - 1 || idx % stepLabel === 0) {
      htmlStr += `<text x="${cx}" y="${H - 8}" text-anchor="middle" font-size="11" fill="var(--muted)">${item.d.slice(5)}</text>`;
    }
  });

  const maPts = arr.map((_, idx) => {
    const start = Math.max(0, idx - 6);
    const slice = vals.slice(start, idx + 1);
    const avg = slice.reduce((a, b) => a + b, 0) / slice.length;
    const y = pad.t + ch - (avg / maxV) * ch;
    return [centers[idx], y, avg];
  });
  if (maPts.length > 1) {
    const maPath = maPts.map((p, i) => (i === 0 ? `M${p[0]},${p[1]}` : `L${p[0]},${p[1]}`)).join(' ');
    htmlStr += `<path d="${maPath}" fill="none" stroke="var(--chart-ma)" stroke-width="2" stroke-linejoin="round"/>`;
  }

  arr.forEach((_, idx) => {
    htmlStr += `<rect x="${pad.l + idx * slotW}" y="${pad.t}" width="${slotW}" height="${ch}" fill="transparent" class="bar-hit" data-idx="${idx}"/>`;
  });

  svg.setAttribute('viewBox', `0 0 ${W} ${H}`);
  svg.innerHTML = htmlStr;

  svg.querySelectorAll('.bar-hit').forEach(el => {
    el.addEventListener('mouseenter', () => {
      const idx = +el.dataset.idx;
      const item = arr[idx];
      tip.innerHTML = `
        <div style="font-weight:600">${esc(item.d)} (${WD_NAMES[item.wd] || ''})</div>
        <div class="tabular" style="margin-top:3px;">UV: <strong>${fmt(item.uv)}</strong> · 故障: <strong>${fmt(item.fault)}</strong> · PV: <strong>${fmt(item.pv)}</strong></div>
        <div class="muted tabular">7日移动均值: ${maPts[idx][2].toFixed(1)}</div>
      `;
      tip.style.opacity = '1';
      tip.style.left = Math.min(Math.max(centers[idx] - 95, 8), Math.max(8, W - 210)) + 'px';
      tip.style.top = '8px';
    });
    el.addEventListener('mouseleave', () => { tip.style.opacity = '0'; });
  });
}

function renderModules() {
  const sec = document.getElementById('modules-section');
  const raw = PAYLOAD.modules;
  if (!raw) { sec.style.display = 'none'; return; }
  const mods = Array.isArray(raw) ? raw : (raw[curKey] || null);
  if (!mods || !mods.length) { sec.style.display = 'none'; return; }

  sec.style.display = 'grid';
  sec.innerHTML = mods.map((m, idx) => {
    const totalPv = (m.ok_pv || 0) + (m.err_pv || 0);
    const errRate = totalPv > 0 ? (m.err_pv / totalPv * 100) : 0;
    const okPct = Math.max(0, 100 - errRate).toFixed(2);
    const barColor = idx === 0 ? 'var(--chart-1)' : (idx === 1 ? 'var(--chart-3)' : 'var(--chart-2)');
    const pillBg = errRate >= 8 ? 'rgba(220,38,38,0.14)' : 'rgba(202,138,4,0.15)';
    const pillFg = errRate >= 8 ? 'var(--error)' : 'var(--warning)';
    return `
      <div class="card">
        <div class="mod-head">
          <span style="font-size:14px;font-weight:600;">${esc(m.name)}</span>
          <span class="mod-pill tabular" style="background:${pillBg};color:${pillFg}">异常率 ${errRate.toFixed(2)}%</span>
        </div>
        <div class="mod-lines tabular">
          <div class="kv-line"><span class="muted">正常 (${esc(m.ok_code || 'UNERR')})</span><strong>${fmt(m.ok_pv)} PV${m.ok_uv != null ? ' / ' + fmt(m.ok_uv) + ' UV' : ''}</strong></div>
          <div class="kv-line"><span class="muted">故障 (${esc(m.err_code || 'ERR')})</span><strong style="color:var(--warning)">${fmt(m.err_pv)} PV${m.err_uv != null ? ' / ' + fmt(m.err_uv) + ' UV' : ''}</strong></div>
        </div>
        <div class="bar-track" style="height:7px;">
          <div class="bar-fill" style="width:${okPct}%;background:${barColor}"></div>
        </div>
      </div>
    `;
  }).join('');
}

function renderTable() {
  const sec = document.getElementById('table-section');
  const rows = PAYLOAD.table_rows || (PAYLOAD.series.length > 1 ? PAYLOAD.series : []);
  if (!rows.length) { sec.style.display = 'none'; return; }

  sec.style.display = 'block';
  if (PAYLOAD.meta && PAYLOAD.meta.table_title) {
    document.getElementById('table-title').textContent = PAYLOAD.meta.table_title;
  }

  const tbody = document.getElementById('summary-tbody');
  tbody.innerHTML = rows.map(r => {
    const k = PAYLOAD.kpis[r.key];
    if (!k) return '';
    const isTotal = Boolean(r.highlight) || r.key === 'ALL' || r.key === 'TOTAL';
    const isActive = r.key === curKey;
    const cls = [
      'clickable',
      isTotal ? 'row-highlight' : '',
      isActive ? 'row-active' : ''
    ].filter(Boolean).join(' ');
    return `
      <tr class="${cls}" data-ch="${esc(r.key)}">
        <td>${esc(r.label)}</td>
        <td style="font-weight:600">${fmt(k.uv)}</td>
        <td>${fmt(k.pv)}</td>
        <td>${fmt(k.tested)} (${pct(k.tested, k.uv)}%)</td>
        <td>${fmt(k.all3)} (${pct(k.all3, k.uv)}%)</td>
        <td>${fmt(k.fault)} (${pct(k.fault, k.tested)}%)</td>
        <td>${fmt(k.recov)} (${pct(k.recov, k.fault)}%)</td>
        <td>${pct(k.fault_mday, k.fault)}% / ${pct(k.ok_mday, k.ok_only)}%</td>
      </tr>
    `;
  }).join('');

  tbody.querySelectorAll('tr.clickable').forEach(tr => {
    tr.addEventListener('click', () => setActiveSeries(tr.dataset.ch));
  });
}

function renderNotes() {
  const notes = PAYLOAD.notes;
  const sec = document.getElementById('notes-section');
  if (!Array.isArray(notes) || !notes.length) {
    sec.style.display = 'none';
    return;
  }
  sec.style.display = 'block';
  document.getElementById('notes-list').innerHTML = notes.map(n => `<li>${esc(n)}</li>`).join('');
}

function renderAll() {
  renderKPIs();
  renderFunnel();
  drawChart();
  renderModules();
  renderTable();
}

initHeader();
renderNotes();
renderAll();
window.addEventListener('resize', drawChart);
</script>
</body>
</html>
"""


def build_html(payload: Dict[str, Any]) -> str:
    page_title = html.escape(
        f"{payload['meta']['title']} ({payload['meta']['period']})", quote=True
    )
    payload_json = json.dumps(payload, ensure_ascii=False).replace("</", "<\\/")
    return (
        HTML_TEMPLATE.replace("__PAGE_TITLE__", page_title)
        .replace("__PAYLOAD_JSON__", payload_json)
    )


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")

    parser = argparse.ArgumentParser(
        description="Generate a standalone interactive TV chassis analytics HTML dashboard."
    )
    parser.add_argument("--input", "-i", required=True, help="Path to input JSON payload")
    parser.add_argument("--output", "-o", help="Path to output HTML file")
    parser.add_argument(
        "--validate-only",
        action="store_true",
        help="Validate payload JSON without writing HTML",
    )
    args = parser.parse_args()

    in_path = Path(args.input).expanduser().resolve()
    if not in_path.is_file():
        print(f"ERROR: Input file not found: {in_path}", file=sys.stderr)
        return 1

    try:
        raw = json.loads(in_path.read_text(encoding="utf-8"))
        normalized = validate_and_normalize(raw)
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    if args.validate_only:
        print(f"✅ Payload valid: {len(normalized['series'])} series")
        return 0

    if not args.output:
        print("ERROR: --output is required unless --validate-only is set", file=sys.stderr)
        return 1

    out_path = Path(args.output).expanduser().resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_html = build_html(normalized)
    out_path.write_text(out_html, encoding="utf-8")
    print(f"✅ Dashboard generated: {out_path} ({len(out_html):,} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
