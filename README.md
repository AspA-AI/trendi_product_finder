# Trendi Product Finder

Feature-one MVP for product discovery.

## What it does

- Pulls marketplace listings for a keyword.
- Pulls a demand signal for the same keyword.
- Ranks the keyword as a product opportunity.

## Modes

- `demo`: deterministic local data for tests and offline development.
- `live`: Mercado Libre + SerpApi Google Shopping + SerpApi Amazon + optional eBay, with a static demand score for now.

## Run

```bash
python3 -m trendi_product_finder.cli "minimalist wallet"
python3 -m trendi_product_finder.cli "minimalist wallet" --json
python3 -m trendi_product_finder.cli "minimalist wallet" --output /private/tmp/report.json
python3 -m trendi_product_finder.cli "minimalist wallet" --output-dir /private/tmp/reports
python3 -m trendi_product_finder.cli "minimalist wallet" --live --output-dir /private/tmp/reports-at
python3 -m trendi_product_finder.cli "minimalist wallet" --live --country US --output-dir /private/tmp/reports-us
python3 -m trendi_product_finder.webapp
```

Live mode requires:

- `EBAY_OAUTH_TOKEN`, or `EBAY_APP_ID` + `EBAY_CERT_ID`
- `SERP_API_KEY` for SerpApi
- `MARKET_COUNTRY` to set the default country, e.g. `AT`
- `tesseract` for screenshot OCR in the browser app

```bash
python3 -m trendi_product_finder.cli "minimalist wallet" --live
```

## Browser App

The browser app lets you:

- upload a Semrush or Google Trends screenshot
- paste the parsed JSON or raw OCR text
- run the Google Shopping and Amazon market scan
- calculate landed cost, fees, margin, and a break-even price
- build a combined launch decision report

Open it with:

```bash
python3 -m trendi_product_finder.webapp
```

It starts on `http://127.0.0.1:8001` by default.

## Next.js Frontend

The new browser UI lives in `frontend/` and talks to the Python backend.

Start the backend in one terminal:

```bash
python3 -m trendi_product_finder.webapp
```

Start the frontend in another terminal:

```bash
cd frontend
npm install
BACKEND_URL=http://127.0.0.1:8001 npm run dev
```

Then open `http://127.0.0.1:3000`.

The frontend can:

- parse a Semrush screenshot, OCR text, or JSON snapshot
- run market scans against Google Shopping, Amazon, and eBay
- calculate product economics
- download the final report as JSON or PDF
