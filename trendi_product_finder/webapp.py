from __future__ import annotations

import argparse
import json
import threading
import webbrowser
from dataclasses import asdict
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any
from textwrap import wrap

from .decision import evaluate_launch
from .demand_capture import (
    DemandSnapshot,
    parse_demand_snapshot_from_json_text,
    parse_demand_snapshot_from_text,
    parse_data_url_image,
)
from .economics import EconomicsInputs, calculate_product_economics
from .env import load_env_file
from .service import MarketResearchService
from .cli import build_listing_providers


HTML_PAGE = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Trendi Product Finder</title>
  <style>
    :root {
      --bg: #f4f1ea;
      --panel: rgba(255, 255, 255, 0.82);
      --panel-strong: #ffffff;
      --ink: #19161d;
      --muted: #5f5a66;
      --line: rgba(25, 22, 29, 0.12);
      --brand: #0f5fff;
      --brand-2: #f97316;
      --good: #157f3b;
      --warn: #b45309;
      --bad: #b91c1c;
      --shadow: 0 18px 50px rgba(17, 24, 39, 0.12);
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      font-family: "Trebuchet MS", "Segoe UI", sans-serif;
      color: var(--ink);
      background:
        radial-gradient(circle at top left, rgba(15, 95, 255, 0.20), transparent 28%),
        radial-gradient(circle at top right, rgba(249, 115, 22, 0.16), transparent 24%),
        linear-gradient(180deg, #fffdf8 0%, var(--bg) 45%, #f6f1e6 100%);
    }
    .shell {
      max-width: 1440px;
      margin: 0 auto;
      padding: 24px;
    }
    .hero {
      display: flex;
      flex-wrap: wrap;
      justify-content: space-between;
      gap: 16px;
      align-items: end;
      padding: 28px;
      border: 1px solid var(--line);
      border-radius: 28px;
      background: linear-gradient(135deg, rgba(255,255,255,0.96), rgba(255,255,255,0.72));
      box-shadow: var(--shadow);
      margin-bottom: 20px;
    }
    .hero h1 {
      margin: 0 0 8px;
      font-size: clamp(30px, 4vw, 50px);
      letter-spacing: -0.04em;
    }
    .hero p {
      margin: 0;
      max-width: 74ch;
      color: var(--muted);
      line-height: 1.5;
    }
    .chip-row {
      display: flex;
      gap: 8px;
      flex-wrap: wrap;
      margin-top: 14px;
    }
    .chip {
      display: inline-flex;
      gap: 8px;
      align-items: center;
      padding: 8px 12px;
      border-radius: 999px;
      background: rgba(15, 95, 255, 0.10);
      color: #1447c7;
      border: 1px solid rgba(15, 95, 255, 0.16);
      font-size: 13px;
    }
    .grid {
      display: grid;
      grid-template-columns: repeat(12, minmax(0, 1fr));
      gap: 16px;
    }
    .card {
      grid-column: span 12;
      border: 1px solid var(--line);
      border-radius: 24px;
      background: var(--panel);
      backdrop-filter: blur(14px);
      box-shadow: var(--shadow);
      overflow: hidden;
    }
    .card .head {
      padding: 18px 20px 14px;
      border-bottom: 1px solid var(--line);
      background: linear-gradient(180deg, rgba(255,255,255,0.9), rgba(255,255,255,0.6));
    }
    .card .head h2 {
      margin: 0 0 6px;
      font-size: 22px;
      letter-spacing: -0.02em;
    }
    .card .head p {
      margin: 0;
      color: var(--muted);
    }
    .card .body {
      padding: 20px;
    }
    .two-up {
      display: grid;
      grid-template-columns: 1.1fr 0.9fr;
      gap: 16px;
      align-items: start;
    }
    .stack {
      display: grid;
      gap: 12px;
      align-content: start;
    }
    label {
      display: block;
      font-size: 13px;
      font-weight: 700;
      margin-bottom: 6px;
      color: #29232f;
    }
    input, textarea, select, button {
      font: inherit;
    }
    input[type="text"],
    input[type="number"],
    textarea,
    select {
      width: 100%;
      border: 1px solid rgba(25, 22, 29, 0.16);
      border-radius: 14px;
      padding: 12px 14px;
      background: rgba(255,255,255,0.96);
      color: var(--ink);
      outline: none;
    }
    textarea {
      min-height: 180px;
      resize: vertical;
      line-height: 1.45;
    }
    .row {
      display: grid;
      grid-template-columns: repeat(2, minmax(0, 1fr));
      gap: 12px;
    }
    .row-3 {
      display: grid;
      grid-template-columns: repeat(3, minmax(0, 1fr));
      gap: 12px;
    }
    .row-4 {
      display: grid;
      grid-template-columns: repeat(4, minmax(0, 1fr));
      gap: 12px;
    }
    .actions {
      display: flex;
      flex-wrap: wrap;
      gap: 10px;
      margin-top: 12px;
      align-items: flex-start;
    }
    button {
      display: inline-flex;
      align-items: center;
      justify-content: center;
      flex: 0 0 auto;
      border: 0;
      border-radius: 14px;
      padding: 11px 16px;
      background: var(--brand);
      color: #fff;
      font-weight: 700;
      cursor: pointer;
      box-shadow: 0 12px 28px rgba(15,95,255,0.24);
      white-space: nowrap;
      min-height: 44px;
    }
    button.secondary {
      background: #fff;
      color: var(--ink);
      border: 1px solid rgba(25,22,29,0.16);
      box-shadow: none;
    }
    button.ghost {
      background: transparent;
      color: var(--brand);
      border: 1px solid rgba(15,95,255,0.22);
      box-shadow: none;
    }
    .result {
      border-radius: 20px;
      border: 1px solid rgba(25, 22, 29, 0.10);
      background: rgba(255,255,255,0.82);
      padding: 16px;
      min-height: 140px;
      max-height: 520px;
      overflow: auto;
    }
    .kpis {
      display: grid;
      grid-template-columns: repeat(4, minmax(0, 1fr));
      gap: 12px;
      margin-bottom: 14px;
    }
    .kpi {
      padding: 14px;
      border-radius: 18px;
      background: linear-gradient(180deg, #fff, #f9f7f0);
      border: 1px solid rgba(25,22,29,0.08);
    }
    .kpi .label {
      display: block;
      font-size: 12px;
      color: var(--muted);
      margin-bottom: 4px;
      font-weight: 700;
    }
    .kpi .value {
      display: block;
      font-size: 22px;
      font-weight: 800;
      letter-spacing: -0.03em;
    }
    .muted { color: var(--muted); }
    pre {
      white-space: pre-wrap;
      word-break: break-word;
      margin: 0;
      font-family: "SFMono-Regular", Consolas, monospace;
      font-size: 12px;
      line-height: 1.45;
    }
    details.raw {
      margin-top: 12px;
      border: 1px solid rgba(25,22,29,0.10);
      border-radius: 14px;
      background: rgba(255,255,255,0.9);
      overflow: hidden;
    }
    details.raw > summary {
      cursor: pointer;
      list-style: none;
      padding: 12px 14px;
      font-weight: 700;
      color: var(--ink);
      border-bottom: 1px solid rgba(25,22,29,0.08);
    }
    details.raw > summary::-webkit-details-marker {
      display: none;
    }
    details.raw .raw-body {
      padding: 12px 14px;
      max-height: 220px;
      overflow: auto;
    }
    .provider-list {
      display: grid;
      gap: 10px;
    }
    .provider-card {
      border: 1px solid rgba(25,22,29,0.10);
      border-radius: 18px;
      padding: 14px;
      background: rgba(255,255,255,0.94);
    }
    .provider-card h3 {
      margin: 0 0 4px;
      font-size: 16px;
    }
    .provider-card p {
      margin: 4px 0;
      color: var(--muted);
    }
    .badge {
      display: inline-block;
      padding: 4px 10px;
      border-radius: 999px;
      font-size: 12px;
      font-weight: 700;
      background: rgba(21, 127, 59, 0.12);
      color: var(--good);
    }
    .badge.warn {
      background: rgba(180, 83, 9, 0.12);
      color: var(--warn);
    }
    .badge.bad {
      background: rgba(185, 28, 28, 0.12);
      color: var(--bad);
    }
    .small {
      font-size: 12px;
    }
    .full {
      grid-column: span 12;
    }
    @media (max-width: 1024px) {
      .two-up, .row, .row-3, .row-4, .kpis { grid-template-columns: 1fr; }
    }
  </style>
</head>
<body>
  <div class="shell">
    <section class="hero">
      <div>
        <h1>Trendi Product Finder</h1>
        <p>Load a demand snapshot or JSON, compare marketplace signals from Google Shopping, Amazon, and eBay, then run the unit economics for a launch decision.</p>
        <div class="chip-row">
          <span class="chip">Manual demand input</span>
          <span class="chip">JSON import</span>
          <span class="chip">Google Shopping</span>
          <span class="chip">Amazon Search</span>
          <span class="chip">Margin calculator</span>
        </div>
      </div>
      <div class="chip-row">
        <span class="chip">No backend framework</span>
        <span class="chip">Local browser app</span>
      </div>
    </section>

    <div class="grid">
      <section class="card">
        <div class="head">
          <h2>1. Demand Capture</h2>
          <p>Paste the Semrush JSON or text snapshot that describes it.</p>
        </div>
        <div class="body two-up">
          <div class="stack">
            <div class="row">
              <div>
                <label for="demandImage">Screenshot image</label>
                <input id="demandImage" type="file" accept="image/*" />
              </div>
              <div>
                <label for="sourceHint">Source hint</label>
                <select id="sourceHint">
                  <option value="auto">Auto detect</option>
                  <option value="semrush">Semrush</option>
                </select>
              </div>
            </div>
            <div>
              <label for="demandJson">Demand JSON or text</label>
              <textarea id="demandJson" placeholder='Paste JSON or Semrush text here.'></textarea>
            </div>
            <div class="actions">
              <button id="parseDemandBtn">Parse demand</button>
              <button id="downloadDemandBtn" class="secondary" type="button">Download JSON</button>
            </div>
          </div>
          <div class="result" id="demandResult">
            <p class="muted">No demand snapshot loaded yet.</p>
          </div>
        </div>
      </section>

      <section class="card">
        <div class="head">
          <h2>2. Market Scan</h2>
          <p>Use the keyword from the snapshot or type a new one. Google Shopping, Amazon, MercadoLibre, and eBay are the default live sources when configured.</p>
        </div>
        <div class="body two-up">
          <div class="stack">
            <div class="row-3">
              <div>
                <label for="marketKeyword">Keyword</label>
                <input id="marketKeyword" type="text" value="minimalist wallet" />
              </div>
              <div>
                <label for="marketCountry">Country</label>
                <input id="marketCountry" type="text" value="AT" />
              </div>
              <div>
                <label for="liveMode">Mode</label>
                <select id="liveMode">
                  <option value="false">Demo</option>
                  <option value="true">Live</option>
                </select>
              </div>
            </div>
            <div class="actions">
              <button id="analyzeMarketBtn">Run market scan</button>
              <button id="downloadMarketBtn" class="secondary" type="button">Download JSON</button>
            </div>
          </div>
          <div class="result" id="marketResult">
            <p class="muted">No market scan has been run yet.</p>
          </div>
        </div>
      </section>

      <section class="card">
        <div class="head">
          <h2>3. Unit Economics Calculator</h2>
          <p>Estimate what you can charge, what you keep, and whether the margin is worth it.</p>
        </div>
        <div class="body two-up">
          <div class="stack">
            <div class="provider-card">
              <h3>How this works</h3>
              <p class="small muted">Enter your real or estimated costs, then compare a tested price against the break-even and target-margin prices.</p>
              <p class="small muted">The app uses the same calculation every time so the output stays transparent and easy to audit.</p>
            </div>
            <div class="row-4">
              <div><label for="landedCost">Landed cost</label><input id="landedCost" type="number" step="0.01" value="0" /></div>
              <div><label for="packagingCost">Packaging</label><input id="packagingCost" type="number" step="0.01" value="0" /></div>
              <div><label for="shippingCost">Shipping</label><input id="shippingCost" type="number" step="0.01" value="0" /></div>
              <div><label for="otherCosts">Other costs</label><input id="otherCosts" type="number" step="0.01" value="0" /></div>
            </div>
            <div class="row-4">
              <div><label for="platformFeePct">Platform fee %</label><input id="platformFeePct" type="number" step="0.01" value="0" /></div>
              <div><label for="adSpendPct">Ad spend %</label><input id="adSpendPct" type="number" step="0.01" value="0" /></div>
              <div><label for="targetMarginPct">Target margin %</label><input id="targetMarginPct" type="number" step="0.01" value="40" /></div>
              <div><label for="sellingPrice">Test selling price</label><input id="sellingPrice" type="number" step="0.01" placeholder="Optional" /></div>
            </div>
            <div class="actions">
              <button id="calcEconomicsBtn">Calculate economics</button>
              <button id="downloadEconomicsBtn" class="secondary" type="button">Download JSON</button>
            </div>
          </div>
          <div class="result" id="economicsResult">
            <p class="muted">No economics calculation has been run yet.</p>
          </div>
        </div>
      </section>

      <section class="card full">
        <div class="head">
          <h2>Launch Decision</h2>
          <p>Combine demand, market, and economics into one readout.</p>
        </div>
        <div class="body two-up">
          <div class="stack">
            <div class="actions">
              <button id="buildReportBtn">Build launch report</button>
              <button id="downloadReportBtn" class="secondary" type="button">Download report JSON</button>
              <button id="downloadReportPdfBtn" class="secondary" type="button">Download report PDF</button>
            </div>
            <div class="small muted">This combines the last parsed demand snapshot, the market scan results, and the economics calculator.</div>
          </div>
          <div class="result" id="reportResult">
            <p class="muted">No launch decision yet.</p>
          </div>
        </div>
      </section>
    </div>
  </div>

  <script>
    const state = {
      demand: null,
      market: null,
      economics: null,
      report: null,
    };

    function money(value) {
      if (value === null || value === undefined || Number.isNaN(value)) return "n/a";
      return new Intl.NumberFormat(undefined, { style: "currency", currency: "USD" }).format(value);
    }

    function number(value) {
      if (value === null || value === undefined || Number.isNaN(value)) return "n/a";
      return new Intl.NumberFormat().format(value);
    }

    function percentile(value) {
      if (value === null || value === undefined || Number.isNaN(value)) return "n/a";
      return `${value.toFixed(2)}%`;
    }

    function setResult(targetId, html) {
      document.getElementById(targetId).innerHTML = html;
    }

    function renderDemand(snapshot) {
      const topQueries = (snapshot.top_queries || []).map(q => `<li>${escapeHtml(q.query)}${q.change_text ? ` <span class="muted">(${escapeHtml(q.change_text)})</span>` : ""}</li>`).join("");
      const risingQueries = (snapshot.rising_queries || []).map(q => `<li>${escapeHtml(q.query)}${q.change_text ? ` <span class="muted">(${escapeHtml(q.change_text)})</span>` : ""}</li>`).join("");
      const html = `
        <div class="kpis">
          <div class="kpi"><span class="label">Keyword</span><span class="value">${escapeHtml(snapshot.keyword || "n/a")}</span></div>
          <div class="kpi"><span class="label">Country</span><span class="value">${escapeHtml(snapshot.country || "n/a")}</span></div>
          <div class="kpi"><span class="label">Volume</span><span class="value">${number(snapshot.volume)}</span></div>
          <div class="kpi"><span class="label">Global Volume</span><span class="value">${number(snapshot.global_volume)}</span></div>
        </div>
        <div class="row-3">
          <div class="provider-card"><h3>Intent</h3><p>${escapeHtml(snapshot.intent || "n/a")}</p></div>
          <div class="provider-card"><h3>Keyword Difficulty</h3><p>${snapshot.keyword_difficulty !== null && snapshot.keyword_difficulty !== undefined ? snapshot.keyword_difficulty.toFixed(2) : "n/a"}</p></div>
          <div class="provider-card"><h3>CPC</h3><p>${money(snapshot.cpc)}</p></div>
        </div>
        <div class="row-3" style="margin-top:12px;">
          <div class="provider-card"><h3>Competitive Density</h3><p>${snapshot.competitive_density !== null && snapshot.competitive_density !== undefined ? snapshot.competitive_density.toFixed(2) : "n/a"}</p></div>
          <div class="provider-card"><h3>Top Queries</h3><p>${topQueries ? `<ul>${topQueries}</ul>` : "<span class='muted'>No rows parsed</span>"}</p></div>
          <div class="provider-card"><h3>Rising Queries</h3><p>${risingQueries ? `<ul>${risingQueries}</ul>` : "<span class='muted'>No rows parsed</span>"}</p></div>
        </div>
        <details class="raw">
          <summary>Raw snapshot</summary>
          <div class="raw-body"><pre>${escapeHtml(JSON.stringify(snapshot, null, 2))}</pre></div>
        </details>
      `;
      setResult("demandResult", html);
    }

    function renderMarket(payload) {
      const providers = (payload.comparison || []).map(entry => {
        const opp = entry.opportunity || {};
        const signal = entry.signal || {};
        const listings = (entry.top_listings || []).slice(0, 5).map(item => `<li>${escapeHtml(item.title)}${item.price !== null && item.price !== undefined ? ` <span class="muted">(${money(item.price)})</span>` : ""}</li>`).join("");
        return `
          <div class="provider-card">
            <h3>${escapeHtml(entry.provider || "provider")} <span class="badge">${number(opp.opportunity_score)}</span></h3>
            <p>Listings: ${number(signal.listing_count)} | Competition: ${number(signal.competition_score)} | Demand: ${number(signal.demand_score)}</p>
            <p>Median price: ${money(signal.median_price)}</p>
            <p class="muted">${escapeHtml((signal.notes || []).join(" · "))}</p>
            <ul>${listings}</ul>
          </div>
        `;
      }).join("");
      const best = payload.best || {};
      const html = `
        <div class="kpis">
          <div class="kpi"><span class="label">Keyword</span><span class="value">${escapeHtml(payload.keyword || "n/a")}</span></div>
          <div class="kpi"><span class="label">Country</span><span class="value">${escapeHtml(payload.country || "n/a")}</span></div>
          <div class="kpi"><span class="label">Mode</span><span class="value">${payload.live ? "Live" : "Demo"}</span></div>
          <div class="kpi"><span class="label">Best Opportunity</span><span class="value">${number(best.opportunity_score)}</span></div>
        </div>
        <div class="provider-list">${providers || "<p class='muted'>No provider results yet.</p>"}</div>
        <details class="raw">
          <summary>Raw market payload</summary>
          <div class="raw-body"><pre>${escapeHtml(JSON.stringify(payload, null, 2))}</pre></div>
        </details>
      `;
      setResult("marketResult", html);
    }

    function renderEconomics(payload) {
      const result = payload.result || {};
      const testedPrice = result.tested_selling_price ?? result.selling_price;
      const html = `
        <div class="kpis">
          <div class="kpi"><span class="label">Total Unit Cost</span><span class="value">${money(result.total_unit_cost)}</span></div>
          <div class="kpi"><span class="label">Tested Price</span><span class="value">${money(testedPrice)}</span></div>
          <div class="kpi"><span class="label">Gross Margin</span><span class="value">${percentile(result.gross_margin_pct)}</span></div>
          <div class="kpi"><span class="label">Break-even Price</span><span class="value">${money(result.break_even_price)}</span></div>
        </div>
        <div class="provider-card">
          <h3>Pricing</h3>
          <p>Recommended: ${money(result.recommended_price)}${result.rounded_recommended_price ? ` <span class="muted">(rounded: ${money(result.rounded_recommended_price)})</span>` : ""}</p>
          <p>Tested: ${money(testedPrice)}${result.gross_profit !== null && result.gross_profit !== undefined ? ` <span class="muted">(gross profit ${money(result.gross_profit)})</span>` : ""}</p>
          <p class="muted">${escapeHtml((result.notes || []).join(" · "))}</p>
        </div>
        <details class="raw">
          <summary>Raw economics payload</summary>
          <div class="raw-body"><pre>${escapeHtml(JSON.stringify(payload, null, 2))}</pre></div>
        </details>
      `;
      setResult("economicsResult", html);
    }

    function renderReport(payload) {
      const decision = payload.decision || {};
      const badgeClass = decision.verdict && decision.verdict.toLowerCase().includes("worth") ? "" : decision.verdict && decision.verdict.toLowerCase().includes("needs") ? "bad" : "warn";
      const html = `
        <div class="kpis">
          <div class="kpi"><span class="label">Launch Score</span><span class="value">${number(decision.score)}</span></div>
          <div class="kpi"><span class="label">Verdict</span><span class="value"><span class="badge ${badgeClass}">${escapeHtml(decision.verdict || "n/a")}</span></span></div>
          <div class="kpi"><span class="label">Keyword</span><span class="value">${escapeHtml(payload.keyword || "n/a")}</span></div>
          <div class="kpi"><span class="label">Best Provider</span><span class="value">${escapeHtml(payload.best_provider || "n/a")}</span></div>
        </div>
        <div class="row-3">
          <div class="provider-card">
            <h3>Reasons</h3>
            <ul>${(decision.reasons || []).map(item => `<li>${escapeHtml(item)}</li>`).join("") || "<li class='muted'>None</li>"}</ul>
          </div>
          <div class="provider-card">
            <h3>Risks</h3>
            <ul>${(decision.risks || []).map(item => `<li>${escapeHtml(item)}</li>`).join("") || "<li class='muted'>None</li>"}</ul>
          </div>
          <div class="provider-card">
            <h3>Summary</h3>
            <p>${escapeHtml(decision.summary || "n/a")}</p>
            <p class="muted">${escapeHtml(payload.summary || "")}</p>
          </div>
        </div>
        <details class="raw">
          <summary>Raw launch report</summary>
          <div class="raw-body"><pre>${escapeHtml(JSON.stringify(payload, null, 2))}</pre></div>
        </details>
      `;
      setResult("reportResult", html);
    }

    async function readImageAsDataUrl(file) {
      return await new Promise((resolve, reject) => {
        const reader = new FileReader();
        reader.onload = () => resolve(reader.result);
        reader.onerror = () => reject(reader.error);
        reader.readAsDataURL(file);
      });
    }

    function escapeHtml(value) {
      return String(value)
        .replaceAll("&", "&amp;")
        .replaceAll("<", "&lt;")
        .replaceAll(">", "&gt;")
        .replaceAll('"', "&quot;")
        .replaceAll("'", "&#39;");
    }

    async function postJson(path, payload) {
      const response = await fetch(path, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      const data = await response.json();
      if (!response.ok) {
        throw new Error(data.error || "Request failed");
      }
      return data;
    }

    function downloadJson(filename, payload) {
      downloadBlob(filename, JSON.stringify(payload, null, 2), "application/json");
    }

    function downloadBlob(filename, payload, mimeType) {
      const blob = payload instanceof Blob ? payload : new Blob([payload], { type: mimeType });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = filename;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
    }

    async function downloadReportPdf() {
      if (!state.report) {
        throw new Error("Build the launch report first.");
      }
      const response = await fetch("/api/report/pdf", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ report: state.report }),
      });
      if (!response.ok) {
        const message = await response.text();
        throw new Error(message || "PDF export failed");
      }
      const blob = await response.blob();
      downloadBlob("launch-report.pdf", blob, "application/pdf");
    }

    document.getElementById("parseDemandBtn").addEventListener("click", async (event) => {
      event.preventDefault();
      try {
        const fileInput = document.getElementById("demandImage");
        const jsonText = document.getElementById("demandJson").value.trim();
        const sourceHint = document.getElementById("sourceHint").value;
        let payload;
        if (fileInput.files && fileInput.files[0]) {
          const dataUrl = await readImageAsDataUrl(fileInput.files[0]);
          payload = await postJson("/api/demand/extract", { mode: "image", data_url: dataUrl, source_hint: sourceHint });
        } else if (jsonText) {
          payload = await postJson("/api/demand/extract", { mode: "text", text: jsonText, source_hint: sourceHint });
        } else {
          throw new Error("Choose an image or paste JSON/text first.");
        }
        state.demand = payload;
        renderDemand(payload.snapshot);
        if (payload.snapshot.keyword) {
          document.getElementById("marketKeyword").value = payload.snapshot.keyword;
        }
        if (payload.snapshot.country) {
          document.getElementById("marketCountry").value = payload.snapshot.country;
        }
        document.getElementById("demandJson").value = JSON.stringify(payload.snapshot, null, 2);
      } catch (error) {
        setResult("demandResult", `<p class="badge bad">Error</p><p>${escapeHtml(error.message)}</p>`);
      }
    });

    document.getElementById("downloadDemandBtn").addEventListener("click", () => {
      if (state.demand) downloadJson("demand-snapshot.json", state.demand);
    });

    document.getElementById("analyzeMarketBtn").addEventListener("click", async (event) => {
      event.preventDefault();
      try {
        const keyword = document.getElementById("marketKeyword").value.trim();
        const country = document.getElementById("marketCountry").value.trim();
        const live = document.getElementById("liveMode").value === "true";
        const payload = await postJson("/api/market/analyze", { keyword, country, live });
        state.market = payload;
        renderMarket(payload);
      } catch (error) {
        setResult("marketResult", `<p class="badge bad">Error</p><p>${escapeHtml(error.message)}</p>`);
      }
    });

    document.getElementById("downloadMarketBtn").addEventListener("click", () => {
      if (state.market) downloadJson("market-scan.json", state.market);
    });

    document.getElementById("calcEconomicsBtn").addEventListener("click", async (event) => {
      event.preventDefault();
      try {
        const payload = {
          landed_cost: parseFloat(document.getElementById("landedCost").value || "0"),
          packaging_cost: parseFloat(document.getElementById("packagingCost").value || "0"),
          shipping_cost: parseFloat(document.getElementById("shippingCost").value || "0"),
          other_costs: parseFloat(document.getElementById("otherCosts").value || "0"),
          platform_fee_pct: parseFloat(document.getElementById("platformFeePct").value || "0"),
          ad_spend_pct: parseFloat(document.getElementById("adSpendPct").value || "0"),
          target_margin_pct: parseFloat(document.getElementById("targetMarginPct").value || "0"),
          selling_price: document.getElementById("sellingPrice").value ? parseFloat(document.getElementById("sellingPrice").value) : null,
        };
        const response = await postJson("/api/economics/calculate", payload);
        state.economics = response;
        renderEconomics(response);
      } catch (error) {
        setResult("economicsResult", `<p class="badge bad">Error</p><p>${escapeHtml(error.message)}</p>`);
      }
    });

    document.getElementById("downloadEconomicsBtn").addEventListener("click", () => {
      if (state.economics) downloadJson("economics.json", state.economics);
    });

    document.getElementById("buildReportBtn").addEventListener("click", async (event) => {
      event.preventDefault();
      try {
        const payload = await postJson("/api/report", {
          demand: state.demand ? state.demand.snapshot : null,
          market: state.market,
          economics: state.economics ? state.economics.result : null,
        });
        state.report = payload;
        renderReport(payload);
      } catch (error) {
        setResult("reportResult", `<p class="badge bad">Error</p><p>${escapeHtml(error.message)}</p>`);
      }
    });

    document.getElementById("downloadReportBtn").addEventListener("click", () => {
      if (state.report) downloadJson("launch-report.json", state.report);
    });

    document.getElementById("downloadReportPdfBtn").addEventListener("click", async () => {
      try {
        await downloadReportPdf();
      } catch (error) {
        setResult("reportResult", `<p class="badge bad">Error</p><p>${escapeHtml(error.message)}</p>`);
      }
    });
  </script>
</body>
</html>
"""


class AppHandler(BaseHTTPRequestHandler):
    server_version = "TrendiProductFinder/1.0"

    def do_GET(self) -> None:
        if self.path in ("/", "/index.html"):
            self._send_html(HTML_PAGE)
            return
        if self.path == "/health":
            self._send_json({"ok": True})
            return
        self.send_error(HTTPStatus.NOT_FOUND, "Not found")

    def do_POST(self) -> None:
        try:
            body = self._read_json()
        except ValueError as exc:
            self._send_json({"error": str(exc)}, status=HTTPStatus.BAD_REQUEST)
            return

        if self.path == "/api/demand/extract":
            self._handle_demand_extract(body)
            return
        if self.path == "/api/market/analyze":
            self._handle_market_analyze(body)
            return
        if self.path == "/api/economics/calculate":
            self._handle_economics(body)
            return
        if self.path == "/api/report":
            self._handle_report(body)
            return
        if self.path == "/api/report/pdf":
            self._handle_report_pdf(body)
            return
        self.send_error(HTTPStatus.NOT_FOUND, "Not found")

    def log_message(self, format: str, *args: Any) -> None:
        return

    def _handle_demand_extract(self, body: dict[str, Any]) -> None:
        mode = str(body.get("mode") or "text")
        source_hint = str(body.get("source_hint") or "auto")
        if mode == "image":
            data_url = str(body.get("data_url") or "")
            if not data_url:
                raise ValueError("data_url is required for image mode")
            snapshot = parse_data_url_image(data_url, source_hint=source_hint)
        else:
            text = str(body.get("text") or body.get("json_text") or "")
            if not text.strip():
                raise ValueError("text or json_text is required")
            try:
                snapshot = parse_demand_snapshot_from_json_text(text)
            except Exception:
                snapshot = parse_demand_snapshot_from_text(text, source_hint=source_hint)

        self._send_json({"snapshot": snapshot.to_dict()})

    def _handle_market_analyze(self, body: dict[str, Any]) -> None:
        keyword = str(body.get("keyword") or "").strip()
        if not keyword:
            raise ValueError("keyword is required")
        country = str(body.get("country") or "AT").upper()
        live = bool(body.get("live"))
        payload = analyze_market(keyword=keyword, country=country, live=live)
        self._send_json(payload)

    def _handle_economics(self, body: dict[str, Any]) -> None:
        inputs = EconomicsInputs(
            landed_cost=_to_float(body.get("landed_cost")),
            packaging_cost=_to_float(body.get("packaging_cost")),
            shipping_cost=_to_float(body.get("shipping_cost")),
            other_costs=_to_float(body.get("other_costs")),
            platform_fee_pct=_to_float(body.get("platform_fee_pct")),
            ad_spend_pct=_to_float(body.get("ad_spend_pct")),
            target_margin_pct=_to_float(body.get("target_margin_pct")),
            selling_price=_to_optional_float(body.get("selling_price")),
        )
        result = calculate_product_economics(inputs)
        self._send_json({"inputs": asdict(inputs), "result": result.to_dict()})

    def _handle_report(self, body: dict[str, Any]) -> None:
        demand_payload = body.get("demand")
        market_payload = body.get("market") or {}
        economics_payload = body.get("economics")

        demand = None
        if isinstance(demand_payload, dict):
            demand = DemandSnapshot(**_coerce_snapshot_payload(demand_payload))
        best_market = _pick_best_market_result(market_payload)
        economics = None
        if isinstance(economics_payload, dict):
            economics = calculate_product_economics(EconomicsInputs(
                landed_cost=_to_float(economics_payload.get("landed_cost")),
                packaging_cost=_to_float(economics_payload.get("packaging_cost")),
                shipping_cost=_to_float(economics_payload.get("shipping_cost")),
                other_costs=_to_float(economics_payload.get("other_costs")),
                platform_fee_pct=_to_float(economics_payload.get("platform_fee_pct")),
                ad_spend_pct=_to_float(economics_payload.get("ad_spend_pct")),
                target_margin_pct=_to_float(economics_payload.get("target_margin_pct")),
                selling_price=_to_optional_float(
                    economics_payload.get("tested_selling_price")
                    if economics_payload.get("tested_selling_price") is not None
                    else economics_payload.get("selling_price")
                ),
            ))

        market_opportunity = None
        if best_market and isinstance(best_market.get("opportunity"), dict):
            opp = best_market["opportunity"]
            signal = best_market.get("signal") if isinstance(best_market.get("signal"), dict) else {}
            market_opportunity = {
                "keyword": opp.get("keyword"),
                "demand_score": opp.get("demand_score"),
                "competition_score": opp.get("competition_score"),
                "opportunity_score": opp.get("opportunity_score"),
                "listing_count": opp.get("listing_count"),
                "total_count": opp.get("total_count"),
                "avg_price": opp.get("avg_price"),
                "median_price": opp.get("median_price"),
                "avg_rating": signal.get("avg_rating"),
                "review_count": signal.get("review_count"),
                "rated_listing_count": signal.get("rated_listing_count"),
                "notes": opp.get("notes", []),
            }
        opportunity_obj = None
        if market_opportunity is not None:
            from .models import ProductOpportunity

            opportunity_obj = ProductOpportunity(
                keyword=str(market_opportunity.get("keyword") or ""),
                demand_score=_to_float(market_opportunity.get("demand_score")),
                competition_score=_to_float(market_opportunity.get("competition_score")),
                opportunity_score=_to_float(market_opportunity.get("opportunity_score")),
                listing_count=int(market_opportunity.get("listing_count") or 0),
                total_count=_to_optional_int(market_opportunity.get("total_count")),
                avg_price=_to_optional_float(market_opportunity.get("avg_price")),
                median_price=_to_optional_float(market_opportunity.get("median_price")),
                avg_rating=_to_optional_float(market_opportunity.get("avg_rating")),
                review_count=_to_optional_int(market_opportunity.get("review_count")),
                rated_listing_count=_to_optional_int(market_opportunity.get("rated_listing_count")),
                notes=[str(note) for note in market_opportunity.get("notes", []) if note is not None],
            )

        decision = evaluate_launch(demand, opportunity_obj, economics)
        demand_summary = _build_demand_summary(demand)
        market_summary = _build_market_summary(best_market, market_payload.get("comparison") if isinstance(market_payload, dict) else None)
        comparison_summary = _build_comparison_summary(market_payload.get("comparison") if isinstance(market_payload, dict) else None)
        economics_summary = _build_economics_summary(economics)
        market_guidance_summary = _build_market_guidance_summary(market_summary, comparison_summary, economics_summary)
        recommendation_summary = _build_recommendation_summary(
            keyword=(demand.keyword if demand else None) or (market_payload.get("keyword") if isinstance(market_payload, dict) else None),
            decision=decision,
            demand_summary=demand_summary,
            market_summary=market_summary,
            comparison_summary=comparison_summary,
            economics_summary=economics_summary,
        )
        payload = {
            "keyword": (demand.keyword if demand else None) or (market_payload.get("keyword") if isinstance(market_payload, dict) else None),
            "best_provider": best_market.get("provider") if best_market else None,
            "summary": "Launch report generated from the current demand, market, and economics inputs.",
            "demand": demand.to_dict() if demand else None,
            "market": market_payload,
            "best_market": best_market,
            "economics": economics.to_dict() if economics else None,
            "demand_summary": demand_summary,
            "market_summary": market_summary,
            "comparison_summary": comparison_summary,
            "economics_summary": economics_summary,
            "guidance_summary": market_guidance_summary,
            "recommendation_summary": recommendation_summary,
            "decision": decision.to_dict(),
        }
        self._send_json(payload)

    def _handle_report_pdf(self, body: dict[str, Any]) -> None:
        report_payload = body.get("report")
        if not isinstance(report_payload, dict):
            raise ValueError("report is required")
        pdf_bytes = build_report_pdf_bytes(report_payload)
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", "application/pdf")
        self.send_header("Content-Disposition", 'attachment; filename="launch-report.pdf"')
        self.send_header("Content-Length", str(len(pdf_bytes)))
        self.end_headers()
        self.wfile.write(pdf_bytes)

    def _send_html(self, html: str, status: HTTPStatus = HTTPStatus.OK) -> None:
        encoded = html.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(encoded)))
        self.end_headers()
        self.wfile.write(encoded)

    def _send_json(self, payload: dict[str, Any], status: HTTPStatus = HTTPStatus.OK) -> None:
        encoded = json.dumps(payload, indent=2, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(encoded)))
        self.end_headers()
        self.wfile.write(encoded)

    def _read_json(self) -> dict[str, Any]:
        content_length = int(self.headers.get("Content-Length", "0"))
        if content_length <= 0:
            return {}
        raw = self.rfile.read(content_length)
        try:
            payload = json.loads(raw.decode("utf-8"))
        except json.JSONDecodeError as exc:
            raise ValueError(f"Invalid JSON payload: {exc.msg}") from exc
        if not isinstance(payload, dict):
            raise ValueError("JSON payload must be an object")
        return payload


def analyze_market(keyword: str, country: str, live: bool) -> dict[str, Any]:
    listing_providers = build_listing_providers(live, country)
    results: list[dict[str, Any]] = []
    for provider_name, listing_provider in listing_providers:
        service = MarketResearchService(listing_provider=listing_provider, demand_provider=_demand_provider_for_mode(live))
        signal, opportunity, listings = service.analyze_keyword(keyword)
        results.append(
            {
                "provider": provider_name,
                "keyword": keyword,
                "country": country,
                "signal": asdict(signal),
                "opportunity": asdict(opportunity),
                "top_listings": [asdict(item) for item in listings[:10]],
            }
        )
    best = _pick_best_market_result({"comparison": results})
    market_summary = _build_market_summary(best, results)
    comparison_summary = _build_comparison_summary(results)
    market_guidance_summary = _build_market_guidance_summary(market_summary, comparison_summary)
    return {
        "keyword": keyword,
        "country": country,
        "live": live,
        "comparison": results,
        "best": best,
        "summary": market_summary,
        "comparison_summary": comparison_summary,
        "guidance_summary": market_guidance_summary,
        "notes": ["Google Shopping, Amazon, MercadoLibre, and eBay are the default live sources when configured."],
    }


def _demand_provider_for_mode(live: bool):
    from .providers.demo import DemoDemandProvider
    from .providers.static_demand import StaticDemandProvider

    return StaticDemandProvider() if live else DemoDemandProvider()


def _pick_best_market_result(payload: dict[str, Any]) -> dict[str, Any] | None:
    comparison = payload.get("comparison") or []
    if not isinstance(comparison, list) or not comparison:
        return None
    best: dict[str, Any] | None = None
    best_score = float("-inf")
    for entry in comparison:
        if not isinstance(entry, dict):
            continue
        opportunity = entry.get("opportunity") or {}
        score = _to_float(opportunity.get("opportunity_score"))
        if score is None:
            continue
        if score > best_score:
            best_score = score
            best = entry
    return best


def _build_demand_summary(demand: DemandSnapshot | None) -> dict[str, Any]:
    if demand is None:
        return {}
    return {
        "source": demand.source,
        "keyword": demand.keyword,
        "country": demand.country,
        "timeframe": demand.timeframe,
        "volume": demand.volume,
        "global_volume": demand.global_volume,
        "keyword_difficulty": demand.keyword_difficulty,
        "intent": demand.intent,
        "cpc": demand.cpc,
        "competitive_density": demand.competitive_density,
        "interest_change_vs_previous_24h": demand.interest_change_vs_previous_24h,
        "interest_change_vs_previous_week": demand.interest_change_vs_previous_week,
    }


def _build_market_summary(best_market: dict[str, Any] | None, comparison: Any = None) -> dict[str, Any]:
    if not isinstance(best_market, dict):
        return {}
    signal = best_market.get("signal") or {}
    opportunity = best_market.get("opportunity") or {}
    provider_count = len(comparison) if isinstance(comparison, list) else None
    return {
        "provider": best_market.get("provider"),
        "keyword": best_market.get("keyword"),
        "country": best_market.get("country"),
        "provider_count": provider_count,
        "listing_count": signal.get("listing_count"),
        "total_count": signal.get("total_count"),
        "competition_score": signal.get("competition_score"),
        "demand_score": signal.get("demand_score"),
        "opportunity_score": opportunity.get("opportunity_score"),
        "avg_price": signal.get("avg_price"),
        "median_price": signal.get("median_price"),
        "avg_rating": signal.get("avg_rating"),
        "review_count": signal.get("review_count"),
        "rated_listing_count": signal.get("rated_listing_count"),
    }


def _build_comparison_summary(comparison: Any = None) -> dict[str, Any]:
    if not isinstance(comparison, list) or not comparison:
        return {}

    rows: list[dict[str, Any]] = []
    for entry in comparison:
        if not isinstance(entry, dict):
            continue
        signal = entry.get("signal") or {}
        opportunity = entry.get("opportunity") or {}
        top_listings = entry.get("top_listings") if isinstance(entry.get("top_listings"), list) else []
        cheapest_listing: dict[str, Any] | None = None
        for listing in top_listings:
            if not isinstance(listing, dict):
                continue
            if _to_optional_float(listing.get("price")) is None:
                continue
            if cheapest_listing is None or _to_optional_float(listing.get("price")) < _to_optional_float(cheapest_listing.get("price")):
                cheapest_listing = listing
        rows.append(
            {
                "provider": entry.get("provider"),
                "country": entry.get("country"),
                "listing_count": _to_optional_int(signal.get("listing_count")),
                "competition_score": _to_optional_float(signal.get("competition_score")),
                "opportunity_score": _to_optional_float(opportunity.get("opportunity_score")),
                "avg_price": _to_optional_float(signal.get("avg_price")),
                "median_price": _to_optional_float(signal.get("median_price")),
                "avg_rating": _to_optional_float(signal.get("avg_rating")),
                "review_count": _to_optional_int(signal.get("review_count")),
                "cheapest_listing_title": (cheapest_listing or {}).get("title"),
                "cheapest_listing_price": _to_optional_float((cheapest_listing or {}).get("price")),
                "top_listing": top_listings[0] if top_listings else {},
            }
        )

    priced_rows = [row for row in rows if row["median_price"] is not None]
    competition_rows = [row for row in rows if row["competition_score"] is not None]
    opportunity_rows = [row for row in rows if row["opportunity_score"] is not None]
    if not rows:
        return {}

    cheapest = min(priced_rows, key=lambda row: row["median_price"]) if priced_rows else None
    most_expensive = max(priced_rows, key=lambda row: row["median_price"]) if priced_rows else None
    least_competitive = min(competition_rows, key=lambda row: row["competition_score"]) if competition_rows else None
    best_opportunity = max(opportunity_rows, key=lambda row: row["opportunity_score"]) if opportunity_rows else None
    highest_reviews = max((row for row in rows if row["review_count"] is not None), key=lambda row: row["review_count"], default=None)

    price_gap = None
    price_gap_pct = None
    if cheapest is not None and most_expensive is not None:
        price_gap = round(float(most_expensive["median_price"] - cheapest["median_price"]), 2)
        if cheapest["median_price"]:
            price_gap_pct = round((price_gap / float(cheapest["median_price"])) * 100.0, 2)

    avg_median_price = None
    if priced_rows:
        avg_median_price = round(sum(float(row["median_price"]) for row in priced_rows) / len(priced_rows), 2)

    avg_competition = None
    if competition_rows:
        avg_competition = round(sum(float(row["competition_score"]) for row in competition_rows) / len(competition_rows), 2)

    return {
        "provider_count": len(rows),
        "comparison_rows": rows,
        "cheapest_provider": cheapest.get("provider") if cheapest else None,
        "cheapest_median_price": cheapest.get("median_price") if cheapest else None,
        "cheapest_listing_title": (cheapest or {}).get("top_listing", {}).get("title") if cheapest else None,
        "cheapest_listing_price": (cheapest or {}).get("cheapest_listing_price") if cheapest else None,
        "most_expensive_provider": most_expensive.get("provider") if most_expensive else None,
        "most_expensive_median_price": most_expensive.get("median_price") if most_expensive else None,
        "least_competitive_provider": least_competitive.get("provider") if least_competitive else None,
        "lowest_competition_score": least_competitive.get("competition_score") if least_competitive else None,
        "best_opportunity_provider": best_opportunity.get("provider") if best_opportunity else None,
        "best_opportunity_score": best_opportunity.get("opportunity_score") if best_opportunity else None,
        "highest_review_provider": highest_reviews.get("provider") if highest_reviews else None,
        "highest_review_count": highest_reviews.get("review_count") if highest_reviews else None,
        "avg_median_price": avg_median_price,
        "avg_competition_score": avg_competition,
        "price_gap": price_gap,
        "price_gap_pct": price_gap_pct,
        "best_place_to_buy": cheapest.get("provider") if cheapest else None,
        "best_place_to_buy_title": (cheapest or {}).get("cheapest_listing_title"),
        "best_place_to_buy_price": (cheapest or {}).get("cheapest_listing_price"),
        "best_place_to_sell": best_opportunity.get("provider") if best_opportunity else None,
        "best_place_to_sell_score": best_opportunity.get("opportunity_score") if best_opportunity else None,
        "best_place_to_sell_listing_title": (best_opportunity or {}).get("top_listing", {}).get("title") if best_opportunity else None,
    }


def _build_economics_summary(economics: Any) -> dict[str, Any]:
    if economics is None:
        return {}
    return {
        "total_unit_cost": economics.total_unit_cost,
        "selling_price": economics.tested_selling_price if economics.tested_selling_price is not None else economics.selling_price,
        "recommended_price": economics.recommended_price,
        "rounded_recommended_price": economics.rounded_recommended_price,
        "break_even_price": economics.break_even_price,
        "gross_profit": economics.gross_profit,
        "gross_margin_pct": economics.gross_margin_pct,
        "target_margin_pct": economics.target_margin_pct,
    }


def _build_market_guidance_summary(
    market_summary: dict[str, Any],
    comparison_summary: dict[str, Any],
    economics_summary: dict[str, Any] | None = None,
) -> dict[str, Any]:
    market_summary = market_summary if isinstance(market_summary, dict) else {}
    comparison_summary = comparison_summary if isinstance(comparison_summary, dict) else {}
    economics_summary = economics_summary if isinstance(economics_summary, dict) else {}

    price_anchor = _to_optional_float(
        comparison_summary.get("avg_median_price")
        if comparison_summary.get("avg_median_price") is not None
        else market_summary.get("median_price")
    )
    if price_anchor is None:
        price_anchor = _to_optional_float(market_summary.get("avg_price"))

    price_low = _to_optional_float(comparison_summary.get("cheapest_median_price"))
    price_high = _to_optional_float(comparison_summary.get("most_expensive_median_price"))
    price_gap = _to_optional_float(comparison_summary.get("price_gap"))
    price_gap_pct = _to_optional_float(comparison_summary.get("price_gap_pct"))
    provider_count = _to_optional_int(comparison_summary.get("provider_count"))
    listing_count = _to_optional_int(market_summary.get("listing_count"))
    competition_score = _to_optional_float(market_summary.get("competition_score"))
    demand_score = _to_optional_float(market_summary.get("demand_score"))

    missing_inputs = [
        "landed cost",
        "packaging cost",
        "shipping cost",
        "platform fee %",
        "ad spend %",
        "target margin %",
    ]

    if economics_summary:
        missing_inputs = [item for item in missing_inputs if economics_summary.get(item) is None]

    inference_notes: list[str] = []
    if price_anchor is not None:
        inference_notes.append(f"market price anchor around ${price_anchor:.2f}")
    if price_low is not None and price_high is not None:
        inference_notes.append(f"price band from ${price_low:.2f} to ${price_high:.2f}")
    if price_gap is not None:
        inference_notes.append(f"spread of ${price_gap:.2f} between cheapest and priciest provider")
    if comparison_summary.get("best_place_to_buy") or comparison_summary.get("best_place_to_sell"):
        buy = comparison_summary.get("best_place_to_buy") or "n/a"
        sell = comparison_summary.get("best_place_to_sell") or "n/a"
        inference_notes.append(f"buy signal: {buy}, sell signal: {sell}")

    coverage_notes: list[str] = []
    if provider_count is not None:
        coverage_notes.append(f"{provider_count} providers compared")
    if listing_count is not None:
        coverage_notes.append(f"{listing_count} listings scanned on the best provider")
    if competition_score is not None:
        coverage_notes.append(f"competition score {competition_score:.2f}")
    if demand_score is not None:
        coverage_notes.append(f"demand score {demand_score:.2f}")

    reliability_note = "I can compare the current scan, but the economics answer gets much better once landed cost, shipping, fees, and margin are filled in."
    if provider_count is not None and provider_count >= 3 and listing_count is not None and listing_count >= 10:
        reliability_note = "The market scan coverage looks solid, but the pricing answer still needs your real costs to be trustworthy."
    elif provider_count is not None and provider_count < 3:
        reliability_note = "This scan is useful, but it is still a light comparison. More providers will make the recommendation more reliable."

    sell_price_anchor = price_anchor
    if sell_price_anchor is not None:
        sell_price_anchor = round(sell_price_anchor, 2)

    return {
        "price_anchor": sell_price_anchor,
        "price_low": price_low,
        "price_high": price_high,
        "price_gap": price_gap,
        "price_gap_pct": price_gap_pct,
        "missing_inputs": missing_inputs,
        "inference_notes": inference_notes,
        "coverage_notes": coverage_notes,
        "reliability_note": reliability_note,
        "specific_note": (
            "From the current scan, I can infer the likely buy source, the price band, and the spread between providers. "
            "If you add your real cost inputs, I can turn that into a much more reliable launch call."
        ),
    }


def _build_recommendation_summary(
    keyword: str | None,
    decision: Any,
    demand_summary: dict[str, Any],
    market_summary: dict[str, Any],
    comparison_summary: dict[str, Any],
    economics_summary: dict[str, Any],
) -> dict[str, Any]:
    if decision is None:
        return {}

    buy_score = _compute_buy_score(comparison_summary)
    sell_score = _compute_sell_score(comparison_summary)
    product_score = _to_optional_float(getattr(decision, "score", None))

    reasons: list[str] = []
    risks: list[str] = []
    if demand_summary.get("volume") is not None:
        reasons.append(f"demand volume {demand_summary.get('volume'):,}")
    if comparison_summary.get("price_gap") is not None:
        reasons.append(f"market price gap ${comparison_summary.get('price_gap'):.2f}")
    if market_summary.get("competition_score") is not None:
        reasons.append(f"market competition score {market_summary.get('competition_score'):.2f}")
    if economics_summary.get("gross_margin_pct") is not None:
        reasons.append(f"gross margin {economics_summary.get('gross_margin_pct'):.2f}%")
    if economics_summary.get("gross_profit") is not None and economics_summary.get("gross_profit") < 0:
        risks.append("tested price is not profitable")

    return {
        "keyword": keyword,
        "product_to_launch": keyword,
        "product_score": product_score,
        "product_verdict": getattr(decision, "verdict", None),
        "best_place_to_buy": comparison_summary.get("best_place_to_buy"),
        "best_place_to_buy_title": comparison_summary.get("best_place_to_buy_title"),
        "best_place_to_buy_price": comparison_summary.get("best_place_to_buy_price"),
        "best_place_to_buy_score": buy_score,
        "best_place_to_sell": comparison_summary.get("best_place_to_sell"),
        "best_place_to_sell_listing_title": comparison_summary.get("best_place_to_sell_listing_title"),
        "best_place_to_sell_score": sell_score,
        "confidence_score": _compute_confidence_score(product_score, buy_score, sell_score),
        "reasons": reasons,
        "risks": risks,
    }


def _compute_buy_score(comparison_summary: dict[str, Any]) -> float | None:
    if not isinstance(comparison_summary, dict):
        return None
    gap_pct = _to_optional_float(comparison_summary.get("price_gap_pct"))
    if gap_pct is None:
        return None
    return round(min(100.0, max(0.0, gap_pct)), 2)


def _compute_sell_score(comparison_summary: dict[str, Any]) -> float | None:
    if not isinstance(comparison_summary, dict):
        return None
    score = _to_optional_float(comparison_summary.get("best_place_to_sell_score"))
    if score is not None:
        return round(score, 2)
    score = _to_optional_float(comparison_summary.get("best_opportunity_score"))
    if score is not None:
        return round(score, 2)
    return None


def _compute_confidence_score(*values: float | None) -> float | None:
    filtered = [value for value in values if isinstance(value, (int, float))]
    if not filtered:
        return None
    return round(sum(float(value) for value in filtered) / len(filtered), 2)


def _coerce_snapshot_payload(payload: dict[str, Any]) -> dict[str, Any]:
    snapshot = dict(payload)
    if isinstance(snapshot.get("top_queries"), list):
        snapshot["top_queries"] = [
            item if isinstance(item, dict) else {"query": str(item)}
            for item in snapshot["top_queries"]
        ]
    if isinstance(snapshot.get("rising_queries"), list):
        snapshot["rising_queries"] = [
            item if isinstance(item, dict) else {"query": str(item)}
            for item in snapshot["rising_queries"]
        ]
    return {
        "source": snapshot.get("source") or "json",
        "keyword": snapshot.get("keyword"),
        "country": snapshot.get("country"),
        "timeframe": snapshot.get("timeframe"),
        "volume": snapshot.get("volume"),
        "global_volume": snapshot.get("global_volume"),
        "keyword_difficulty": snapshot.get("keyword_difficulty"),
        "intent": snapshot.get("intent"),
        "cpc": snapshot.get("cpc"),
        "competitive_density": snapshot.get("competitive_density"),
        "interest_change_vs_previous_24h": snapshot.get("interest_change_vs_previous_24h"),
        "interest_change_vs_previous_week": snapshot.get("interest_change_vs_previous_week"),
        "top_queries": snapshot.get("top_queries", []),
        "rising_queries": snapshot.get("rising_queries", []),
        "raw_text": snapshot.get("raw_text") or "",
        "notes": snapshot.get("notes", []),
    }


def _to_float(value: Any) -> float | None:
    try:
        if value is None:
            return None
        text = str(value).strip().replace(",", "")
        if text == "":
            return None
        return float(text)
    except (TypeError, ValueError):
        return None


def _to_optional_float(value: Any) -> float | None:
    return _to_float(value)


def _to_optional_int(value: Any) -> int | None:
    try:
        if value is None:
            return None
        return int(float(str(value).strip().replace(",", "")))
    except (TypeError, ValueError):
        return None


def build_report_pdf_bytes(report: dict[str, Any]) -> bytes:
    lines = _flatten_report_for_pdf(report)
    wrapped_lines: list[str] = []
    for line in lines:
        if not line:
            wrapped_lines.append("")
            continue
        wrapped_lines.extend(wrap(str(line), width=92) or [""])

    pages = [wrapped_lines[i : i + 44] for i in range(0, len(wrapped_lines), 44)] or [["No report data available"]]
    if len(pages) == 1 and not pages[0]:
        pages = [["No report data available"]]

    objects: list[bytes] = []
    font_obj = 1
    first_page_obj = 2
    page_count = len(pages)
    pages_obj = first_page_obj + page_count * 2
    catalog_obj = pages_obj + 1

    objects.append(_pdf_obj(font_obj, "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"))

    page_obj_ids: list[int] = []
    for index, page_lines in enumerate(pages):
        content_obj = first_page_obj + index * 2
        page_obj = content_obj + 1
        page_obj_ids.append(page_obj)
        content_stream = _build_pdf_page_stream(page_lines)
        objects.append(_pdf_stream_obj(content_obj, content_stream))
        page_body = (
            "<< /Type /Page /Parent {parent} 0 R /MediaBox [0 0 612 792] "
            "/Resources << /Font << /F1 1 0 R >> >> /Contents {content} 0 R >>"
        ).format(parent=pages_obj, content=content_obj)
        objects.append(_pdf_obj(page_obj, page_body))

    kids = " ".join(f"{obj_id} 0 R" for obj_id in page_obj_ids)
    objects.append(_pdf_obj(pages_obj, f"<< /Type /Pages /Kids [ {kids} ] /Count {page_count} >>"))
    objects.append(_pdf_obj(catalog_obj, f"<< /Type /Catalog /Pages {pages_obj} 0 R >>"))

    buffer = bytearray()
    buffer.extend(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offsets = [0]
    for obj in objects:
        offsets.append(len(buffer))
        buffer.extend(obj)

    xref_start = len(buffer)
    total_objects = len(objects) + 1
    buffer.extend(f"xref\n0 {total_objects}\n".encode("latin-1"))
    buffer.extend(b"0000000000 65535 f \n")
    for offset in offsets[1:]:
        buffer.extend(f"{offset:010d} 00000 n \n".encode("latin-1"))
    buffer.extend(
        (
            f"trailer\n<< /Size {total_objects} /Root {catalog_obj} 0 R >>\n"
            f"startxref\n{xref_start}\n%%EOF\n"
        ).encode("latin-1")
    )
    return bytes(buffer)


def _build_pdf_page_stream(lines: list[str]) -> bytes:
    content_lines = ["BT", "/F1 11 Tf", "14 TL", "50 760 Td"]
    for index, line in enumerate(lines):
        content_lines.append(f"({_pdf_escape_text(line)}) Tj")
        if index != len(lines) - 1:
            content_lines.append("T*")
    content_lines.append("ET")
    return "\n".join(content_lines).encode("utf-8")


def _flatten_report_for_pdf(report: dict[str, Any]) -> list[str]:
    lines = [
        "Trendi Product Finder Launch Report",
        "",
        f"Keyword: {report.get('keyword') or 'n/a'}",
        f"Best provider: {report.get('best_provider') or 'n/a'}",
        f"Summary: {report.get('summary') or 'n/a'}",
        "",
    ]

    demand_summary = report.get("demand_summary") or {}
    if isinstance(demand_summary, dict) and demand_summary:
        lines.extend(
            [
                "Demand summary",
                f"Source: {demand_summary.get('source') or 'n/a'}",
                f"Country: {demand_summary.get('country') or 'n/a'}",
                f"Keyword: {demand_summary.get('keyword') or 'n/a'}",
                f"Volume: {_pdf_value(demand_summary.get('volume'))}",
                f"Global volume: {_pdf_value(demand_summary.get('global_volume'))}",
                f"Keyword difficulty: {_pdf_value(demand_summary.get('keyword_difficulty'))}",
                f"Intent: {demand_summary.get('intent') or 'n/a'}",
                f"CPC: {_pdf_value(demand_summary.get('cpc'))}",
                f"Competitive density: {_pdf_value(demand_summary.get('competitive_density'))}",
                "",
            ]
        )

    demand = report.get("demand") or {}
    if isinstance(demand, dict) and demand:
        lines.extend(
            [
                "Demand snapshot",
                f"Source: {demand.get('source') or 'n/a'}",
                f"Country: {demand.get('country') or 'n/a'}",
                f"Timeframe: {demand.get('timeframe') or 'n/a'}",
                f"Keyword: {demand.get('keyword') or 'n/a'}",
                f"Volume: {_pdf_value(demand.get('volume'))}",
                f"Global volume: {_pdf_value(demand.get('global_volume'))}",
                f"Keyword difficulty: {_pdf_value(demand.get('keyword_difficulty'))}",
                f"Intent: {demand.get('intent') or 'n/a'}",
                f"CPC: {_pdf_value(demand.get('cpc'))}",
                f"Competitive density: {_pdf_value(demand.get('competitive_density'))}",
                "",
            ]
        )

    market = report.get("best_market") or {}
    if isinstance(market, dict) and market:
        signal = market.get("signal") or {}
        opp = market.get("opportunity") or {}
        lines.extend(
            [
                "Market scan",
                f"Provider: {market.get('provider') or 'n/a'}",
                f"Listings: {_pdf_value(signal.get('listing_count'))}",
                f"Competition: {_pdf_value(signal.get('competition_score'))}",
                f"Demand score: {_pdf_value(signal.get('demand_score'))}",
                f"Opportunity score: {_pdf_value(opp.get('opportunity_score'))}",
                f"Median price: {_pdf_value(signal.get('median_price'))}",
                "",
            ]
        )

    market_summary = report.get("market_summary") or {}
    if isinstance(market_summary, dict) and market_summary:
        lines.extend(
            [
                "Market summary",
                f"Provider count: {_pdf_value(market_summary.get('provider_count'))}",
                f"Listing count: {_pdf_value(market_summary.get('listing_count'))}",
                f"Total count: {_pdf_value(market_summary.get('total_count'))}",
                f"Competition score: {_pdf_value(market_summary.get('competition_score'))}",
                f"Opportunity score: {_pdf_value(market_summary.get('opportunity_score'))}",
                f"Average price: {_pdf_value(market_summary.get('avg_price'))}",
                f"Median price: {_pdf_value(market_summary.get('median_price'))}",
                f"Average rating: {_pdf_value(market_summary.get('avg_rating'))}",
                f"Review count: {_pdf_value(market_summary.get('review_count'))}",
                "",
            ]
        )

    economics = report.get("economics") or {}
    if isinstance(economics, dict) and economics:
        lines.extend(
            [
                "Unit economics",
                f"Total unit cost: {_pdf_value(economics.get('total_unit_cost'))}",
                f"Tested price: {_pdf_value(economics.get('tested_selling_price') if economics.get('tested_selling_price') is not None else economics.get('selling_price'))}",
                f"Recommended price: {_pdf_value(economics.get('recommended_price'))}",
                f"Rounded recommended price: {_pdf_value(economics.get('rounded_recommended_price'))}",
                f"Break-even price: {_pdf_value(economics.get('break_even_price'))}",
                f"Gross profit: {_pdf_value(economics.get('gross_profit'))}",
                f"Gross margin: {_pdf_value(economics.get('gross_margin_pct'))}",
                "",
            ]
        )

    comparison_summary = report.get("comparison_summary") or {}
    if isinstance(comparison_summary, dict) and comparison_summary:
        lines.extend(
            [
                "Comparison summary",
                f"Providers compared: {_pdf_value(comparison_summary.get('provider_count'))}",
                f"Cheapest provider: {comparison_summary.get('cheapest_provider') or 'n/a'}",
                f"Cheapest listing: {comparison_summary.get('cheapest_listing_title') or 'n/a'}",
                f"Cheapest median price: {_pdf_value(comparison_summary.get('cheapest_median_price'))}",
                f"Most expensive provider: {comparison_summary.get('most_expensive_provider') or 'n/a'}",
                f"Most expensive median price: {_pdf_value(comparison_summary.get('most_expensive_median_price'))}",
                f"Price gap: {_pdf_value(comparison_summary.get('price_gap'))}",
                f"Price gap pct: {_pdf_value(comparison_summary.get('price_gap_pct'))}",
                f"Best opportunity provider: {comparison_summary.get('best_opportunity_provider') or 'n/a'}",
                f"Highest review provider: {comparison_summary.get('highest_review_provider') or 'n/a'}",
                f"Best place to buy: {comparison_summary.get('best_place_to_buy') or 'n/a'}",
                f"Best place to sell: {comparison_summary.get('best_place_to_sell') or 'n/a'}",
                "",
            ]
        )

    guidance_summary = report.get("guidance_summary") or {}
    if isinstance(guidance_summary, dict) and guidance_summary:
        lines.extend(
            [
                "Guidance summary",
                f"Price anchor: {_pdf_value(guidance_summary.get('price_anchor'))}",
                f"Price low: {_pdf_value(guidance_summary.get('price_low'))}",
                f"Price high: {_pdf_value(guidance_summary.get('price_high'))}",
                f"Price gap: {_pdf_value(guidance_summary.get('price_gap'))}",
                f"Price gap pct: {_pdf_value(guidance_summary.get('price_gap_pct'))}",
                f"Coverage note: {guidance_summary.get('reliability_note') or 'n/a'}",
                f"Specific note: {guidance_summary.get('specific_note') or 'n/a'}",
                "",
            ]
        )

    economics_summary = report.get("economics_summary") or {}
    if isinstance(economics_summary, dict) and economics_summary:
        lines.extend(
            [
                "Economics summary",
                f"Total unit cost: {_pdf_value(economics_summary.get('total_unit_cost'))}",
                f"Selling price: {_pdf_value(economics_summary.get('selling_price'))}",
                f"Recommended price: {_pdf_value(economics_summary.get('recommended_price'))}",
                f"Rounded recommended price: {_pdf_value(economics_summary.get('rounded_recommended_price'))}",
                f"Break-even price: {_pdf_value(economics_summary.get('break_even_price'))}",
                f"Gross profit: {_pdf_value(economics_summary.get('gross_profit'))}",
                f"Gross margin: {_pdf_value(economics_summary.get('gross_margin_pct'))}",
                "",
            ]
        )

    recommendation_summary = report.get("recommendation_summary") or {}
    if isinstance(recommendation_summary, dict) and recommendation_summary:
        lines.extend(
            [
                "Recommendation summary",
                f"Product to launch: {recommendation_summary.get('product_to_launch') or 'n/a'}",
                f"Product score: {_pdf_value(recommendation_summary.get('product_score'))}",
                f"Verdict: {recommendation_summary.get('product_verdict') or 'n/a'}",
                f"Best place to buy: {recommendation_summary.get('best_place_to_buy') or 'n/a'}",
                f"Best place to buy title: {recommendation_summary.get('best_place_to_buy_title') or 'n/a'}",
                f"Best place to buy score: {_pdf_value(recommendation_summary.get('best_place_to_buy_score'))}",
                f"Best place to sell: {recommendation_summary.get('best_place_to_sell') or 'n/a'}",
                f"Best place to sell title: {recommendation_summary.get('best_place_to_sell_listing_title') or 'n/a'}",
                f"Best place to sell score: {_pdf_value(recommendation_summary.get('best_place_to_sell_score'))}",
                f"Confidence score: {_pdf_value(recommendation_summary.get('confidence_score'))}",
                "",
            ]
        )

    decision = report.get("decision") or {}
    if isinstance(decision, dict) and decision:
        reasons = decision.get("reasons") or []
        risks = decision.get("risks") or []
        lines.extend(
            [
                "Launch decision",
                f"Score: {_pdf_value(decision.get('score'))}",
                f"Verdict: {decision.get('verdict') or 'n/a'}",
                f"Summary: {decision.get('summary') or 'n/a'}",
                "Reasons:",
            ]
        )
        for item in reasons:
            lines.append(f"- {item}")
        lines.append("Risks:")
        for item in risks:
            lines.append(f"- {item}")

    return lines


def _pdf_obj(obj_id: int, body: str) -> bytes:
    data = f"{obj_id} 0 obj\n{body}\nendobj\n"
    return data.encode("latin-1")


def _pdf_stream_obj(obj_id: int, stream_bytes: bytes) -> bytes:
    header = f"{obj_id} 0 obj\n<< /Length {len(stream_bytes)} >>\nstream\n".encode("latin-1")
    footer = b"\nendstream\nendobj\n"
    return header + stream_bytes + footer


def _pdf_escape_text(value: str) -> str:
    return value.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def _pdf_value(value: Any) -> str:
    if value is None:
        return "n/a"
    if isinstance(value, float):
        return f"{value:.2f}"
    return str(value)


def serve(host: str = "127.0.0.1", port: int = 8001, open_browser: bool = True) -> None:
    load_env_file()
    server = ThreadingHTTPServer((host, port), AppHandler)
    url = f"http://{host}:{port}"
    print(f"Trendi Product Finder running at {url}")
    if open_browser:
        threading.Timer(0.5, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down.")
    finally:
        server.server_close()


def main() -> int:
    parser = argparse.ArgumentParser(description="Run the Trendi Product Finder browser app")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", default=8001, type=int)
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args()
    serve(host=args.host, port=args.port, open_browser=not args.no_browser)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
