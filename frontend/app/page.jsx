"use client";

import { useMemo, useState } from "react";

const defaultEconomics = {
  landed_cost: 0,
  packaging_cost: 0,
  shipping_cost: 0,
  other_costs: 0,
  platform_fee_pct: 0,
  ad_spend_pct: 0,
  target_margin_pct: 40,
  selling_price: "",
};

function formatMoney(value) {
  if (value === null || value === undefined || value === "") return "n/a";
  const num = Number(value);
  if (Number.isNaN(num)) return "n/a";
  return new Intl.NumberFormat(undefined, { style: "currency", currency: "USD" }).format(num);
}

function formatNumber(value) {
  if (value === null || value === undefined || value === "") return "n/a";
  const num = Number(value);
  if (Number.isNaN(num)) return "n/a";
  return new Intl.NumberFormat().format(num);
}

function formatPercent(value) {
  if (value === null || value === undefined || value === "") return "n/a";
  const num = Number(value);
  if (Number.isNaN(num)) return "n/a";
  return `${num.toFixed(2)}%`;
}

function buildPlaceholderImage(title, source) {
  const safeTitle = String(title || "Product").slice(0, 40);
  const safeSource = String(source || "market").slice(0, 24);
  const svg = `
    <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 420" role="img" aria-label="${safeTitle}">
      <defs>
        <linearGradient id="g" x1="0" x2="1" y1="0" y2="1">
          <stop offset="0%" stop-color="#0f5fff" stop-opacity="0.18" />
          <stop offset="100%" stop-color="#f97316" stop-opacity="0.18" />
        </linearGradient>
      </defs>
      <rect width="640" height="420" rx="32" fill="#faf7f0"/>
      <rect x="22" y="22" width="596" height="376" rx="26" fill="url(#g)" stroke="#d7d0c2"/>
      <circle cx="190" cy="172" r="72" fill="#ffffff" opacity="0.8"/>
      <circle cx="430" cy="250" r="88" fill="#ffffff" opacity="0.7"/>
      <text x="44" y="308" font-family="Trebuchet MS, Segoe UI, sans-serif" font-size="34" font-weight="700" fill="#17151b">${safeTitle.replaceAll("&", "&amp;")}</text>
      <text x="44" y="350" font-family="Trebuchet MS, Segoe UI, sans-serif" font-size="20" fill="#625c69">${safeSource.replaceAll("&", "&amp;")}</text>
    </svg>`;
  return `data:image/svg+xml;charset=UTF-8,${encodeURIComponent(svg)}`;
}

function getListingImage(listing) {
  return listing?.image_url || buildPlaceholderImage(listing?.title, listing?.source);
}

function toNumeric(value) {
  if (value === null || value === undefined || value === "") return null;
  const num = Number(value);
  return Number.isNaN(num) ? null : num;
}

function getProviderMetrics(entry) {
  const signal = entry?.signal || {};
  const opportunity = entry?.opportunity || {};
  const listings = Array.isArray(entry?.top_listings) ? entry.top_listings : [];
  const cheapestListing = listings.reduce((best, item) => {
    const price = toNumeric(item?.price);
    if (price === null) return best;
    if (!best) return { ...item, _price: price };
    return price < best._price ? { ...item, _price: price } : best;
  }, null);
  return {
    provider: entry?.provider || "unknown",
    keyword: entry?.keyword || "",
    country: entry?.country || "",
    signal,
    opportunity,
    listings,
    medianPrice: toNumeric(signal.median_price),
    avgPrice: toNumeric(signal.avg_price),
    competitionScore: toNumeric(signal.competition_score),
    opportunityScore: toNumeric(opportunity.opportunity_score),
    avgRating: toNumeric(signal.avg_rating),
    reviewCount: toNumeric(signal.review_count),
    listingCount: toNumeric(signal.listing_count),
    cheapestListingPrice: toNumeric((cheapestListing || listings[0])?.price),
    cheapestListingTitle: cheapestListing?.title || listings?.[0]?.title || "n/a",
    topListingTitle: listings?.[0]?.title || "n/a",
  };
}

function buildProviderBuckets(items) {
  const rows = (items || []).map(getProviderMetrics);

  const byCheapest = [...rows].sort((a, b) => {
    const aPrice = a.cheapestListingPrice ?? a.medianPrice ?? Number.POSITIVE_INFINITY;
    const bPrice = b.cheapestListingPrice ?? b.medianPrice ?? Number.POSITIVE_INFINITY;
    if (aPrice !== bPrice) return aPrice - bPrice;
    const aCompetition = a.competitionScore ?? Number.POSITIVE_INFINITY;
    const bCompetition = b.competitionScore ?? Number.POSITIVE_INFINITY;
    return aCompetition - bCompetition;
  });

  const bySellSignal = [...rows].sort((a, b) => {
    const aOpportunity = a.opportunityScore ?? -1;
    const bOpportunity = b.opportunityScore ?? -1;
    if (aOpportunity !== bOpportunity) return bOpportunity - aOpportunity;
    const aCompetition = a.competitionScore ?? Number.POSITIVE_INFINITY;
    const bCompetition = b.competitionScore ?? Number.POSITIVE_INFINITY;
    return aCompetition - bCompetition;
  });

  const byOverall = [...rows].sort((a, b) => {
    const aOpportunity = a.opportunityScore ?? -1;
    const bOpportunity = b.opportunityScore ?? -1;
    if (aOpportunity !== bOpportunity) return bOpportunity - aOpportunity;
    const aRating = a.avgRating ?? -1;
    const bRating = b.avgRating ?? -1;
    return bRating - aRating;
  });

  return {
    cheapest: byCheapest.slice(0, 3),
    strongestSell: bySellSignal.slice(0, 3),
    bestOverall: byOverall.slice(0, 3),
  };
}

export default function Page() {
  const [demandText, setDemandText] = useState("");
  const [demandKeywordOverride, setDemandKeywordOverride] = useState("");
  const [demandCountryOverride, setDemandCountryOverride] = useState("");
  const [manualDemand, setManualDemand] = useState({
    keyword: "",
    country: "AT",
    volume: "",
    global_volume: "",
    keyword_difficulty: "",
    intent: "Commercial",
    cpc: "",
    competitive_density: "",
  });
  const [demandResult, setDemandResult] = useState(null);
  const [marketKeyword, setMarketKeyword] = useState("minimalist wallet");
  const [marketCountry, setMarketCountry] = useState("AT");
  const [liveMode, setLiveMode] = useState(false);
  const [marketResult, setMarketResult] = useState(null);
  const [economics, setEconomics] = useState(defaultEconomics);
  const [economicsResult, setEconomicsResult] = useState(null);
  const [reportResult, setReportResult] = useState(null);
  const [busy, setBusy] = useState({ demand: false, market: false, economics: false, report: false, pdf: false });
  const [error, setError] = useState("");
  const [activeStep, setActiveStep] = useState(0);

  const testedPrice = useMemo(() => {
    if (economics.selling_price === "" || economics.selling_price === null) return "";
    return economics.selling_price;
  }, [economics.selling_price]);

  const marketGuidance = marketResult?.guidance_summary || reportResult?.guidance_summary || null;

  async function postJson(path, payload) {
    const response = await fetch(path, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const contentType = response.headers.get("content-type") || "";
    if (!response.ok) {
      const text = await response.text();
      throw new Error(text || "Request failed");
    }
    if (contentType.includes("application/json")) {
      return await response.json();
    }
    return response;
  }

  function downloadBlob(filename, blob) {
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
  }

  function downloadJson(filename, payload) {
    downloadBlob(filename, new Blob([JSON.stringify(payload, null, 2)], { type: "application/json" }));
  }

  function buildManualSnapshot() {
    return {
      source: "manual",
      keyword: manualDemand.keyword.trim() || null,
      country: manualDemand.country.trim().toUpperCase() || null,
      timeframe: null,
      volume: manualDemand.volume === "" ? null : Number(manualDemand.volume),
      global_volume: manualDemand.global_volume === "" ? null : Number(manualDemand.global_volume),
      keyword_difficulty: manualDemand.keyword_difficulty === "" ? null : Number(manualDemand.keyword_difficulty),
      intent: manualDemand.intent.trim() || null,
      cpc: manualDemand.cpc === "" ? null : Number(manualDemand.cpc),
      competitive_density: manualDemand.competitive_density === "" ? null : Number(manualDemand.competitive_density),
      interest_change_vs_previous_24h: null,
      interest_change_vs_previous_week: null,
      top_queries: [],
      rising_queries: [],
      raw_text: "",
      notes: ["manual entry"],
    };
  }

  const marketModeLabel = liveMode ? "Live mode" : "Demo mode";
  const marketModeHint = liveMode
    ? "Live mode pulls Google Shopping, Amazon, MercadoLibre, and eBay when those credentials are available in the backend."
    : "Demo mode uses deterministic local listings so you can test the workflow without external APIs.";

  async function handleSaveManualDemand() {
    try {
      setError("");
      setBusy((prev) => ({ ...prev, demand: true }));
      const manualSnapshot = buildManualSnapshot();
      const snapshot = {
        ...manualSnapshot,
        keyword: demandKeywordOverride.trim() || manualSnapshot.keyword,
        country: demandCountryOverride.trim() || manualSnapshot.country,
      };
      const mergedPayload = { snapshot };
      setDemandResult(mergedPayload);
      if (snapshot.keyword) setMarketKeyword(snapshot.keyword);
      if (snapshot.country) setMarketCountry(snapshot.country);
      setDemandText(JSON.stringify(snapshot, null, 2));
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy((prev) => ({ ...prev, demand: false }));
    }
  }

  async function handleMarketScan() {
    try {
      setError("");
      setBusy((prev) => ({ ...prev, market: true }));
      const payload = await postJson("/api/market/analyze", {
        keyword: marketKeyword,
        country: marketCountry,
        live: liveMode,
      });
      setMarketResult(payload);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy((prev) => ({ ...prev, market: false }));
    }
  }

  async function handleEconomics() {
    try {
      setError("");
      setBusy((prev) => ({ ...prev, economics: true }));
      const payload = await postJson("/api/economics/calculate", {
        landed_cost: Number(economics.landed_cost || 0),
        packaging_cost: Number(economics.packaging_cost || 0),
        shipping_cost: Number(economics.shipping_cost || 0),
        other_costs: Number(economics.other_costs || 0),
        platform_fee_pct: Number(economics.platform_fee_pct || 0),
        ad_spend_pct: Number(economics.ad_spend_pct || 0),
        target_margin_pct: Number(economics.target_margin_pct || 0),
        selling_price: economics.selling_price === "" ? null : Number(economics.selling_price),
      });
      setEconomicsResult(payload);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy((prev) => ({ ...prev, economics: false }));
    }
  }

  function applyMarketPriceAnchor() {
    if (!marketGuidance?.price_anchor) return;
    setEconomics((prev) => ({ ...prev, selling_price: Number(marketGuidance.price_anchor).toFixed(2) }));
  }

  async function handleBuildReport() {
    try {
      setError("");
      setBusy((prev) => ({ ...prev, report: true }));
      const payload = await postJson("/api/report", {
        demand: demandResult?.snapshot || null,
        market: marketResult || null,
        economics: economicsResult?.result || null,
      });
      setReportResult(payload);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy((prev) => ({ ...prev, report: false }));
    }
  }

  async function handleDownloadPdf() {
    try {
      setError("");
      setBusy((prev) => ({ ...prev, pdf: true }));
      if (!reportResult) {
        throw new Error("Build the launch report first.");
      }
      const response = await fetch("/api/report/pdf", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ report: reportResult }),
      });
      if (!response.ok) {
        throw new Error(await response.text());
      }
      const blob = await response.blob();
      downloadBlob("launch-report.pdf", blob);
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy((prev) => ({ ...prev, pdf: false }));
    }
  }

  const steps = [
    { label: "Demand Capture", short: "Demand", done: Boolean(demandResult) },
    { label: "Market Scan", short: "Market", done: Boolean(marketResult) },
    { label: "Unit Economics", short: "Economics", done: Boolean(economicsResult) },
    { label: "Launch Decision", short: "Launch", done: Boolean(reportResult) },
  ];
  const completedCount = steps.filter((step) => step.done).length;
  const progressPct = Math.round((completedCount / steps.length) * 100);

  return (
    <div className="app">
      <header className="topbar">
        <div className="brand">
          <span className="brand-mark" aria-hidden="true">T</span>
          <div>
            <div className="brand-name">Trendi Product Finder</div>
            <div className="brand-sub">Demand · Marketplace · Unit economics</div>
          </div>
        </div>
        <div className="topbar-progress">
          <div className="progress-track" role="progressbar" aria-valuenow={progressPct} aria-valuemin={0} aria-valuemax={100}>
            <div className="progress-fill" style={{ width: `${progressPct}%` }} />
          </div>
          <span className="progress-label">{completedCount} of {steps.length} steps</span>
        </div>
      </header>

      <div className="workspace">
        <nav className="stepnav" aria-label="Workflow steps">
          {steps.map((step, index) => (
            <button
              type="button"
              key={step.label}
              className={`stepnav-item${index === activeStep ? " active" : ""}${step.done ? " done" : ""}`}
              onClick={() => setActiveStep(index)}
              aria-current={index === activeStep ? "step" : undefined}
            >
              <span className="stepnav-index">{step.done ? "✓" : index + 1}</span>
              <span className="stepnav-text">
                <span className="stepnav-label">{step.label}</span>
                <span className="stepnav-status">{step.done ? "Completed" : index === activeStep ? "In progress" : "Not started"}</span>
              </span>
            </button>
          ))}
        </nav>

        <main className="content">
          {error ? <div className="alert error">{error}</div> : null}

          <section className={`card${activeStep === 0 ? "" : " hidden"}`} aria-hidden={activeStep !== 0}>
          <header>
            <h2>Demand Capture</h2>
            <p>Enter the fields manually. You can also paste JSON/text if you already have a saved snapshot.</p>
          </header>
          <div className="card-body split">
            <div className="stack">
              <div className="helper">
                Manual entry is the reliable path. If you have an existing snapshot, paste it as JSON or text here.
              </div>
              <div className="triple">
                <label className="field">
                  <span>Keyword</span>
                  <input value={manualDemand.keyword} onChange={(event) => setManualDemand((prev) => ({ ...prev, keyword: event.target.value }))} placeholder="pottery" />
                </label>
                <label className="field">
                  <span>Country</span>
                  <input value={manualDemand.country} onChange={(event) => setManualDemand((prev) => ({ ...prev, country: event.target.value.toUpperCase() }))} placeholder="AT" maxLength={2} />
                </label>
                <label className="field">
                  <span>Intent</span>
                  <select value={manualDemand.intent} onChange={(event) => setManualDemand((prev) => ({ ...prev, intent: event.target.value }))}>
                    <option value="Commercial">Commercial</option>
                    <option value="Transactional">Transactional</option>
                    <option value="Informational">Informational</option>
                    <option value="Navigational">Navigational</option>
                  </select>
                </label>
              </div>
              <div className="quad">
                <label className="field">
                  <span>Volume</span>
                  <input type="number" step="1" value={manualDemand.volume} onChange={(event) => setManualDemand((prev) => ({ ...prev, volume: event.target.value }))} placeholder="1600" />
                </label>
                <label className="field">
                  <span>Global volume</span>
                  <input type="number" step="1" value={manualDemand.global_volume} onChange={(event) => setManualDemand((prev) => ({ ...prev, global_volume: event.target.value }))} placeholder="335600" />
                </label>
                <label className="field">
                  <span>Keyword difficulty</span>
                  <input type="number" step="0.01" value={manualDemand.keyword_difficulty} onChange={(event) => setManualDemand((prev) => ({ ...prev, keyword_difficulty: event.target.value }))} placeholder="30" />
                </label>
                <label className="field">
                  <span>CPC</span>
                  <input type="number" step="0.01" value={manualDemand.cpc} onChange={(event) => setManualDemand((prev) => ({ ...prev, cpc: event.target.value }))} placeholder="2.30" />
                </label>
              </div>
              <div className="quad">
                <label className="field">
                  <span>Competitive density</span>
                  <input type="number" step="0.01" value={manualDemand.competitive_density} onChange={(event) => setManualDemand((prev) => ({ ...prev, competitive_density: event.target.value }))} placeholder="0.12" />
                </label>
                <label className="field">
                  <span>Keyword override</span>
                  <input
                    value={demandKeywordOverride}
                    onChange={(event) => setDemandKeywordOverride(event.target.value)}
                    placeholder="Optional override"
                  />
                </label>
                <label className="field">
                  <span>Country override</span>
                  <input
                    value={demandCountryOverride}
                    onChange={(event) => setDemandCountryOverride(event.target.value.toUpperCase())}
                    placeholder="AT, US, DE..."
                    maxLength={2}
                  />
                </label>
                <div className="helper compact">
                  Fill only the fields you know. Anything left blank stays blank in the snapshot.
                </div>
              </div>
              <label className="field">
                <span>Demand JSON or text</span>
                <textarea value={demandText} onChange={(event) => setDemandText(event.target.value)} placeholder="Paste JSON or Semrush text here." />
              </label>
              <div className="actions">
                <button onClick={handleSaveManualDemand} disabled={busy.demand}>{busy.demand ? "Saving..." : "Save manual snapshot"}</button>
                <button className="secondary" onClick={() => demandResult && downloadJson("demand-snapshot.json", demandResult)} disabled={!demandResult}>Download JSON</button>
              </div>
            </div>
            <ResultPanel title="Demand Snapshot">
              {demandResult ? <DemandSnapshotView snapshot={demandResult.snapshot} /> : <EmptyState text="No demand snapshot loaded yet." />}
            </ResultPanel>
          </div>
          <StepFooter activeStep={activeStep} setActiveStep={setActiveStep} total={steps.length} />
          </section>

          <section className={`card${activeStep === 1 ? "" : " hidden"}`} aria-hidden={activeStep !== 1}>
          <header>
            <h2>Market Scan</h2>
            <p>Search across Google Shopping, Amazon, MercadoLibre, and eBay for the selected keyword.</p>
          </header>
          <div className="card-body split">
            <div className="stack">
              <div className="helper">{marketModeHint}</div>
              <div className="triple">
                <label className="field">
                  <span>Keyword</span>
                  <input value={marketKeyword} onChange={(event) => setMarketKeyword(event.target.value)} />
                </label>
                <label className="field">
                  <span>Country</span>
                  <input value={marketCountry} onChange={(event) => setMarketCountry(event.target.value)} />
                </label>
                <label className="field">
                  <span>Mode</span>
                  <select value={liveMode ? "live" : "demo"} onChange={(event) => setLiveMode(event.target.value === "live")}>
                    <option value="demo">Demo</option>
                    <option value="live">Live</option>
                  </select>
                </label>
              </div>
              <div className="actions">
                <button onClick={handleMarketScan} disabled={busy.market}>{busy.market ? "Scanning..." : "Run market scan"}</button>
                <button className="secondary" onClick={() => marketResult && downloadJson("market-scan.json", marketResult)} disabled={!marketResult}>Download JSON</button>
              </div>
              <div className="helper compact">Current mode: <strong>{marketModeLabel}</strong></div>
            </div>
            <ResultPanel title="Market Results">
              {marketResult ? <MarketView payload={marketResult} /> : <EmptyState text="No market scan has been run yet." />}
            </ResultPanel>
          </div>
          <StepFooter activeStep={activeStep} setActiveStep={setActiveStep} total={steps.length} />
          </section>

          <section className={`card${activeStep === 2 ? "" : " hidden"}`} aria-hidden={activeStep !== 2}>
          <header>
            <h2>Unit Economics Calculator</h2>
            <p>Estimate the price, break-even point, and margin for the product.</p>
          </header>
          <div className="card-body split">
            <div className="stack">
              <div className="helper">
                I can anchor the market price from the scan, but I still need your real costs to make the economics call trustworthy. Fill in the cost fields you know, then compare the tested price against the break-even and target-margin prices.
              </div>
              {marketGuidance ? (
                <div className="assistant-card">
                  <div className="assistant-title">Market-based pricing hint</div>
                  <p>{marketGuidance.specific_note}</p>
                  <p className="muted">
                    Suggested price anchor: <strong>{formatMoney(marketGuidance.price_anchor)}</strong>
                    {marketGuidance.price_low !== null && marketGuidance.price_low !== undefined ? ` | Low: ${formatMoney(marketGuidance.price_low)}` : ""}
                    {marketGuidance.price_high !== null && marketGuidance.price_high !== undefined ? ` | High: ${formatMoney(marketGuidance.price_high)}` : ""}
                  </p>
                  <p className="muted">{marketGuidance.reliability_note}</p>
                  <div className="actions">
                    <button className="secondary" onClick={applyMarketPriceAnchor} disabled={!marketGuidance?.price_anchor}>
                      Use suggested price anchor
                    </button>
                  </div>
                </div>
              ) : null}
              <div className="quad">
                <label className="field">
                  <span>Landed cost</span>
                  <input type="number" step="0.01" value={economics.landed_cost} onChange={(event) => setEconomics((prev) => ({ ...prev, landed_cost: event.target.value }))} />
                </label>
                <label className="field">
                  <span>Packaging</span>
                  <input type="number" step="0.01" value={economics.packaging_cost} onChange={(event) => setEconomics((prev) => ({ ...prev, packaging_cost: event.target.value }))} />
                </label>
                <label className="field">
                  <span>Shipping</span>
                  <input type="number" step="0.01" value={economics.shipping_cost} onChange={(event) => setEconomics((prev) => ({ ...prev, shipping_cost: event.target.value }))} />
                </label>
                <label className="field">
                  <span>Other costs</span>
                  <input type="number" step="0.01" value={economics.other_costs} onChange={(event) => setEconomics((prev) => ({ ...prev, other_costs: event.target.value }))} />
                </label>
              </div>
              <div className="quad">
                <label className="field">
                  <span>Platform fee %</span>
                  <input type="number" step="0.01" value={economics.platform_fee_pct} onChange={(event) => setEconomics((prev) => ({ ...prev, platform_fee_pct: event.target.value }))} />
                </label>
                <label className="field">
                  <span>Ad spend %</span>
                  <input type="number" step="0.01" value={economics.ad_spend_pct} onChange={(event) => setEconomics((prev) => ({ ...prev, ad_spend_pct: event.target.value }))} />
                </label>
                <label className="field">
                  <span>Target margin %</span>
                  <input type="number" step="0.01" value={economics.target_margin_pct} onChange={(event) => setEconomics((prev) => ({ ...prev, target_margin_pct: event.target.value }))} />
                </label>
                <label className="field">
                  <span>Test selling price</span>
                  <input type="number" step="0.01" value={testedPrice} onChange={(event) => setEconomics((prev) => ({ ...prev, selling_price: event.target.value }))} placeholder="Optional" />
                </label>
              </div>
              <div className="actions">
                <button onClick={handleEconomics} disabled={busy.economics}>{busy.economics ? "Calculating..." : "Calculate economics"}</button>
                <button className="secondary" onClick={() => economicsResult && downloadJson("economics.json", economicsResult)} disabled={!economicsResult}>Download JSON</button>
              </div>
            </div>
            <ResultPanel title="Economics Result">
              {economicsResult ? <EconomicsView payload={economicsResult} /> : <EmptyState text="No economics calculation has been run yet." />}
            </ResultPanel>
          </div>
          <StepFooter activeStep={activeStep} setActiveStep={setActiveStep} total={steps.length} />
          </section>

          <section className={`card${activeStep === 3 ? "" : " hidden"}`} aria-hidden={activeStep !== 3}>
          <header>
            <h2>Launch Decision</h2>
            <p>Combine demand, market, and economics into one report.</p>
          </header>
          <div className="card-body split">
            <div className="stack">
              <div className="actions">
                <button onClick={handleBuildReport} disabled={busy.report}>{busy.report ? "Building..." : "Build launch report"}</button>
                <button className="secondary" onClick={() => reportResult && downloadJson("launch-report.json", reportResult)} disabled={!reportResult}>Download report JSON</button>
                <button className="secondary" onClick={handleDownloadPdf} disabled={!reportResult || busy.pdf}>{busy.pdf ? "Preparing PDF..." : "Download report PDF"}</button>
              </div>
              <p className="small muted">This combines the parsed demand snapshot, the market scan results, and the economics calculator.</p>
            </div>
            <ResultPanel title="Final Report">
              {reportResult ? <ReportView payload={reportResult} /> : <EmptyState text="No launch decision yet." />}
            </ResultPanel>
          </div>
          <StepFooter activeStep={activeStep} setActiveStep={setActiveStep} total={steps.length} />
          </section>
        </main>
      </div>
    </div>
  );
}

function StepFooter({ activeStep, setActiveStep, total }) {
  const scrollTop = () => {
    if (typeof window !== "undefined") window.scrollTo({ top: 0, behavior: "smooth" });
  };
  return (
    <div className="step-footer">
      <button
        type="button"
        className="secondary"
        disabled={activeStep === 0}
        onClick={() => {
          setActiveStep((prev) => Math.max(0, prev - 1));
          scrollTop();
        }}
      >
        Back
      </button>
      <button
        type="button"
        disabled={activeStep >= total - 1}
        onClick={() => {
          setActiveStep((prev) => Math.min(total - 1, prev + 1));
          scrollTop();
        }}
      >
        Next step
      </button>
    </div>
  );
}

function ResultPanel({ title, children }) {
  return (
    <div className="result">
      <div className="result-title">{title}</div>
      {children}
    </div>
  );
}

function EmptyState({ text }) {
  return <p className="muted">{text}</p>;
}

function DemandSnapshotView({ snapshot }) {
  return (
    <div className="result-stack">
      <StatGrid items={[
        ["Keyword", snapshot.keyword],
        ["Country", snapshot.country],
        ["Volume", formatNumber(snapshot.volume)],
        ["Global Volume", formatNumber(snapshot.global_volume)],
      ]} />
      <div className="helper compact">
        Parsed snapshot is below. If keyword or country are wrong, correct them in the demand panel before running the market scan.
      </div>
      <DetailRow left={["Intent", snapshot.intent]} middle={["Keyword Difficulty", snapshot.keyword_difficulty?.toFixed?.(2) ?? "n/a"]} right={["CPC", formatMoney(snapshot.cpc)]} />
      <DetailRow left={["Competitive Density", snapshot.competitive_density?.toFixed?.(2) ?? "n/a"]} middle={["Top Queries", (snapshot.top_queries || []).length]} right={["Rising Queries", (snapshot.rising_queries || []).length]} />
      <div className="query-grid">
        <InfoList title="Top Queries" items={(snapshot.top_queries || []).map((item) => `${item.query}${item.change_text ? ` (${item.change_text})` : ""}`)} />
        <InfoList title="Rising Queries" items={(snapshot.rising_queries || []).map((item) => `${item.query}${item.change_text ? ` (${item.change_text})` : ""}`)} />
      </div>
      <RawBlock data={snapshot} label="Raw snapshot" />
    </div>
  );
}

function MarketView({ payload }) {
  const best = payload.best || {};
  const summary = payload.summary || {};
  const comparisonSummary = payload.comparison_summary || {};
  const guidance = payload.guidance_summary || {};
  const buckets = buildProviderBuckets(payload.comparison || []);
  return (
    <div className="result-stack">
      <StatGrid items={[
        ["Keyword", payload.keyword],
        ["Country", payload.country],
        ["Mode", payload.live ? "Live" : "Demo"],
        ["Best Opportunity", best?.opportunity_score?.toFixed?.(2) ?? "n/a"],
      ]} />
      <StatGrid items={[
        ["Provider Count", formatNumber(summary.provider_count)],
        ["Listing Count", formatNumber(summary.listing_count)],
        ["Median Price", formatMoney(summary.median_price)],
        ["Avg Rating", summary.avg_rating === null || summary.avg_rating === undefined ? "n/a" : Number(summary.avg_rating).toFixed(2)],
      ]} />
      <StatGrid items={[
        ["Cheapest", comparisonSummary.cheapest_provider || "n/a"],
        ["Price Gap", formatMoney(comparisonSummary.price_gap)],
        ["Gap %", comparisonSummary.price_gap_pct === null || comparisonSummary.price_gap_pct === undefined ? "n/a" : `${Number(comparisonSummary.price_gap_pct).toFixed(2)}%`],
        ["Best Opportunity", comparisonSummary.best_opportunity_provider || "n/a"],
      ]} />
      <StatGrid items={[
        ["Buy From", comparisonSummary.best_place_to_buy || "n/a"],
        ["Buy Item", comparisonSummary.best_place_to_buy_title || "n/a"],
        ["Sell On", comparisonSummary.best_place_to_sell || "n/a"],
        ["Sell Item", comparisonSummary.best_place_to_sell_listing_title || "n/a"],
      ]} />
      {guidance.specific_note ? (
        <div className="assistant-card">
          <div className="assistant-title">What this scan suggests</div>
          <p>{guidance.specific_note}</p>
          <p className="muted">{guidance.reliability_note}</p>
          <ul className="bullet-list">
            {(guidance.inference_notes || []).map((item) => <li key={item}>{item}</li>)}
          </ul>
          <div className="tiny-grid">
            <div className="info-card compact">
              <div className="muted small">Price anchor</div>
              <strong>{formatMoney(guidance.price_anchor)}</strong>
            </div>
            <div className="info-card compact">
              <div className="muted small">Price band</div>
              <strong>{formatMoney(guidance.price_low)} - {formatMoney(guidance.price_high)}</strong>
            </div>
            <div className="info-card compact">
              <div className="muted small">Missing inputs</div>
              <strong>{(guidance.missing_inputs || []).length} fields</strong>
            </div>
          </div>
        </div>
      ) : null}
      <div className="bucket-grid">
        <RankingBucket
          title="Cheapest buy candidates"
          subtitle="Lowest entry price first"
          items={buckets.cheapest}
          metricLabel="Buy price"
          metricValue={(item) => formatMoney(item.cheapestListingPrice ?? item.medianPrice)}
          note={(item) => `${item.provider} · ${item.listingCount ?? 0} listings`}
        />
        <RankingBucket
          title="Strongest sell candidates"
          subtitle="Highest opportunity first"
          items={buckets.strongestSell}
          metricLabel="Opportunity"
          metricValue={(item) => (item.opportunityScore === null || item.opportunityScore === undefined ? "n/a" : item.opportunityScore.toFixed(2))}
          note={(item) => `Competition ${item.competitionScore === null || item.competitionScore === undefined ? "n/a" : item.competitionScore.toFixed(2)}`}
        />
        <RankingBucket
          title="Best overall opportunities"
          subtitle="Balanced market + demand signal"
          items={buckets.bestOverall}
          metricLabel="Overall"
          metricValue={(item) => (item.opportunityScore === null || item.opportunityScore === undefined ? "n/a" : item.opportunityScore.toFixed(2))}
          note={(item) => `Rating ${item.avgRating === null || item.avgRating === undefined ? "n/a" : item.avgRating.toFixed(2)} · ${formatNumber(item.reviewCount)} reviews`}
        />
      </div>
      <div className="helper compact">
        This market summary is a proxy signal for competition and pricing. It does not represent true search volume or visits.
      </div>
      <ProviderList items={payload.comparison || []} />
      <RawBlock data={payload} label="Raw market payload" />
    </div>
  );
}

function RankingBucket({ title, subtitle, items, metricLabel, metricValue, note }) {
  return (
    <div className="info-card">
      <div className="info-title">{title}</div>
      <p className="muted small">{subtitle}</p>
      <div className="ranking-list">
        {items.length ? items.map((item) => (
          <div className="ranking-row" key={`${title}-${item.provider}`}>
            <div>
              <div className="ranking-provider">{item.provider}</div>
              <div className="ranking-note">{note(item)}</div>
            </div>
            <div className="ranking-metric">
              <span>{metricLabel}</span>
              <strong>{metricValue(item)}</strong>
            </div>
          </div>
        )) : <div className="muted">No results to rank yet.</div>}
      </div>
    </div>
  );
}

function EconomicsView({ payload }) {
  const result = payload.result || {};
  const tested = result.tested_selling_price ?? result.selling_price;
  return (
    <div className="result-stack">
      <StatGrid items={[
        ["Total Unit Cost", formatMoney(result.total_unit_cost)],
        ["Tested Price", formatMoney(tested)],
        ["Gross Margin", formatPercent(result.gross_margin_pct)],
        ["Break-even Price", formatMoney(result.break_even_price)],
      ]} />
      <div className="info-card">
        <div className="info-title">Pricing</div>
        <p>Recommended: {formatMoney(result.recommended_price)} {result.rounded_recommended_price ? <span className="muted">(rounded: {formatMoney(result.rounded_recommended_price)})</span> : null}</p>
        <p>Tested: {formatMoney(tested)} {result.gross_profit !== null && result.gross_profit !== undefined ? <span className="muted">(gross profit {formatMoney(result.gross_profit)})</span> : null}</p>
      </div>
      <RawBlock data={payload} label="Raw economics payload" />
    </div>
  );
}

function ReportView({ payload }) {
  const decision = payload.decision || {};
  const demandSummary = payload.demand_summary || {};
  const marketSummary = payload.market_summary || {};
  const comparisonSummary = payload.comparison_summary || {};
  const economicsSummary = payload.economics_summary || {};
  const recommendationSummary = payload.recommendation_summary || {};
  const guidanceSummary = payload.guidance_summary || {};
  return (
    <div className="result-stack">
      <StatGrid items={[
        ["Launch Score", decision.score?.toFixed?.(2) ?? "n/a"],
        ["Verdict", decision.verdict],
        ["Keyword", payload.keyword],
        ["Best Provider", payload.best_provider],
      ]} />
      <div className="helper compact">
        Final report status: combines parsed demand, market scan results, and the unit economics calculator into one exportable decision artifact.
      </div>
      <div className="three-col">
        <InfoList
          title="Demand Summary"
          items={[
            `Keyword: ${demandSummary.keyword || "n/a"}`,
            `Country: ${demandSummary.country || "n/a"}`,
            `Volume: ${formatNumber(demandSummary.volume)}`,
            `Global volume: ${formatNumber(demandSummary.global_volume)}`,
            `CPC: ${formatMoney(demandSummary.cpc)}`,
            `Difficulty: ${demandSummary.keyword_difficulty === null || demandSummary.keyword_difficulty === undefined ? "n/a" : Number(demandSummary.keyword_difficulty).toFixed(2)}`,
          ]}
        />
        <InfoList
          title="Market Summary"
          items={[
            `Provider: ${marketSummary.provider || "n/a"}`,
            `Opportunity: ${marketSummary.opportunity_score?.toFixed?.(2) ?? "n/a"}`,
            `Competition: ${marketSummary.competition_score?.toFixed?.(2) ?? "n/a"}`,
            `Median price: ${formatMoney(marketSummary.median_price)}`,
            `Avg rating: ${marketSummary.avg_rating === null || marketSummary.avg_rating === undefined ? "n/a" : Number(marketSummary.avg_rating).toFixed(2)}`,
            `Reviews: ${formatNumber(marketSummary.review_count)}`,
          ]}
        />
        <InfoList
          title="Comparison Summary"
          items={[
            `Providers compared: ${formatNumber(comparisonSummary.provider_count)}`,
            `Cheapest provider: ${comparisonSummary.cheapest_provider || "n/a"}`,
            `Cheapest listing: ${comparisonSummary.cheapest_listing_title || "n/a"}`,
            `Cheapest median price: ${formatMoney(comparisonSummary.cheapest_median_price)}`,
            `Most expensive provider: ${comparisonSummary.most_expensive_provider || "n/a"}`,
            `Price gap: ${formatMoney(comparisonSummary.price_gap)}`,
            `Price gap %: ${comparisonSummary.price_gap_pct === null || comparisonSummary.price_gap_pct === undefined ? "n/a" : `${Number(comparisonSummary.price_gap_pct).toFixed(2)}%`}`,
            `Best place to buy: ${comparisonSummary.best_place_to_buy || "n/a"}`,
            `Best place to sell: ${comparisonSummary.best_place_to_sell || "n/a"}`,
          ]}
        />
        <InfoList
          title="Economics Summary"
          items={[
            `Total unit cost: ${formatMoney(economicsSummary.total_unit_cost)}`,
            `Selling price: ${formatMoney(economicsSummary.selling_price)}`,
            `Break-even: ${formatMoney(economicsSummary.break_even_price)}`,
            `Recommended: ${formatMoney(economicsSummary.recommended_price)}`,
            `Rounded: ${formatMoney(economicsSummary.rounded_recommended_price)}`,
            `Gross margin: ${formatPercent(economicsSummary.gross_margin_pct)}`,
          ]}
        />
        <InfoList
          title="Market Guidance"
          items={[
            `Price anchor: ${formatMoney(guidanceSummary.price_anchor)}`,
            `Price band low: ${formatMoney(guidanceSummary.price_low)}`,
            `Price band high: ${formatMoney(guidanceSummary.price_high)}`,
            `Price gap: ${formatMoney(guidanceSummary.price_gap)}`,
            `Missing inputs: ${(guidanceSummary.missing_inputs || []).length ? guidanceSummary.missing_inputs.join(", ") : "n/a"}`,
          ]}
        />
        <InfoList
          title="Recommendation"
          items={[
            `Product to launch: ${recommendationSummary.product_to_launch || "n/a"}`,
            `Product score: ${recommendationSummary.product_score === null || recommendationSummary.product_score === undefined ? "n/a" : Number(recommendationSummary.product_score).toFixed(2)}`,
            `Best buy: ${recommendationSummary.best_place_to_buy || "n/a"}`,
            `Buy title: ${recommendationSummary.best_place_to_buy_title || "n/a"}`,
            `Buy score: ${recommendationSummary.best_place_to_buy_score === null || recommendationSummary.best_place_to_buy_score === undefined ? "n/a" : Number(recommendationSummary.best_place_to_buy_score).toFixed(2)}`,
            `Best sell: ${recommendationSummary.best_place_to_sell || "n/a"}`,
            `Sell score: ${recommendationSummary.best_place_to_sell_score === null || recommendationSummary.best_place_to_sell_score === undefined ? "n/a" : Number(recommendationSummary.best_place_to_sell_score).toFixed(2)}`,
            `Confidence: ${recommendationSummary.confidence_score === null || recommendationSummary.confidence_score === undefined ? "n/a" : Number(recommendationSummary.confidence_score).toFixed(2)}`,
          ]}
        />
        <InfoList title="Reasons" items={decision.reasons || []} />
        <InfoList title="Risks" items={decision.risks || []} />
        <div className="info-card">
          <div className="info-title">Summary</div>
          <p>{decision.summary}</p>
          <p className="muted">{payload.summary}</p>
          {guidanceSummary.reliability_note ? <p className="muted">{guidanceSummary.reliability_note}</p> : null}
        </div>
      </div>
      <RawBlock data={payload} label="Raw launch report" />
    </div>
  );
}

function ProviderList({ items }) {
  if (!items.length) return <p className="muted">No provider results yet.</p>;
  return (
    <div className="provider-list">
      {items.map((entry) => {
        const signal = entry.signal || {};
        const opportunity = entry.opportunity || {};
        const listings = (entry.top_listings || []).slice(0, 6);
        return (
          <div className="info-card" key={entry.provider}>
            <div className="provider-head">
              <div>
                <div className="info-title">{entry.provider}</div>
                <p className="muted">
                  Opportunity {opportunity.opportunity_score?.toFixed?.(2) ?? "n/a"} | Competition {signal.competition_score?.toFixed?.(2) ?? "n/a"} | Avg rating {signal.avg_rating === null || signal.avg_rating === undefined ? "n/a" : Number(signal.avg_rating).toFixed(2)}
                </p>
              </div>
              <span className="badge">{signal.listing_count ?? 0} listings</span>
            </div>
            <div className="listing-grid">
              {listings.map((listing) => (
                <a className="listing-card" href={listing.url || undefined} target={listing.url ? "_blank" : undefined} rel={listing.url ? "noreferrer" : undefined} key={listing.url || listing.title}>
                  <img className="listing-image" src={getListingImage(listing)} alt={listing.title || "Listing preview"} loading="lazy" />
                  <div className="listing-copy">
                    <div className="listing-title">{listing.title}</div>
                    <div className="listing-meta">
                      <span>{formatMoney(listing.price)}</span>
                      <span>{listing.rating !== null && listing.rating !== undefined ? `${Number(listing.rating).toFixed(2)}★` : "no rating"}</span>
                      <span>{listing.review_count !== null && listing.review_count !== undefined ? `${formatNumber(listing.review_count)} reviews` : "no review count"}</span>
                    </div>
                    <div className="listing-source">{listing.source}</div>
                  </div>
                </a>
              ))}
            </div>
          </div>
        );
      })}
    </div>
  );
}

function InfoList({ title, items }) {
  return (
    <div className="info-card">
      <div className="info-title">{title}</div>
      <ul className="bullet-list">
        {items.length ? items.map((item) => <li key={item}>{item}</li>) : <li className="muted">None</li>}
      </ul>
    </div>
  );
}

function StatGrid({ items }) {
  return (
    <div className="stat-grid">
      {items.map(([label, value]) => (
        <div className="stat" key={label}>
          <span>{label}</span>
          <strong>{value ?? "n/a"}</strong>
        </div>
      ))}
    </div>
  );
}

function DetailRow({ left, middle, right }) {
  return (
    <div className="detail-row">
      <div className="info-card compact">
        <div className="muted small">{left[0]}</div>
        <strong>{left[1]}</strong>
      </div>
      <div className="info-card compact">
        <div className="muted small">{middle[0]}</div>
        <strong>{middle[1]}</strong>
      </div>
      <div className="info-card compact">
        <div className="muted small">{right[0]}</div>
        <strong>{right[1]}</strong>
      </div>
    </div>
  );
}

function RawBlock({ label, data }) {
  return (
    <details className="raw">
      <summary>{label}</summary>
      <pre>{JSON.stringify(data, null, 2)}</pre>
    </details>
  );
}
