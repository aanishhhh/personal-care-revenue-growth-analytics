# Power BI Desktop build guide

The automated runner generates an editable four-page PBIP candidate at `outputs/<mode>/powerbi/PersonalCare.pbip`. Open it in recent Desktop and refresh the embedded data snapshot. This has passed Python structural checks, not native Power BI validation. This folder also contains the manual fallback recipe, DAX and theme, not a compiled PBIX. Power BI Desktop must be used on Windows to create and validate the report. The offline HTML dashboard is already generated and interactive. No paid service or account is needed to run the Python pipeline.

## 1. Import and type tables

Run `python run.py --mode demo` or `--mode real`. In Desktop, Home > Get data > Text/CSV, import these files from the **same** output folder (do not mix sources). In Power Query set types explicitly, rename queries exactly as shown, then Close & Apply.

| File/query name | Grain | Types |
|---|---|---|
| weekly | week, full category | week whole number; units, revenue, gross_profit, promo_share decimal |
| tier_weekly | tier/week, selected six SKUs | tier text; week whole; other numerics decimal |
| segment_elasticities | demand_tier/price_tier | tier labels text; elasticity, low, high, p_value decimal |
| elasticities | demand_upc/price_upc | UPCs text; elasticity, low, high decimal |
| promotion_events | matched store/UPC/week | UPC text, store/week whole, tier text, all measures decimal |
| promotion_summary | tier (includes All) | tier text, lift, interval and net metrics decimal |
| model_metrics | model | model text, metrics decimal |
| scenario_grid | brand/price_change/discount | brand text, numeric columns decimal |
| scenario_baseline | UPC | UPC and brand text, quantities and price decimal |
| depth_response | discount_depth | decimals |

In Model view delete automatically inferred relationships. These are purpose-built aggregate facts at different grains, not rows to join together. Slicers for scenario controls are disconnected by design. Optional tier dimension with one-to-many single-direction links to tier_weekly and promotion_events; do not connect promotion_summary (contains All), or elasticity matrix (two role-playing tiers). This avoids double counting. Use separate report pages and page-local filters. Add a source label on every page (DEMO synthetic or REAL historical US).

## 2. Measures and parameters

Create each measure from `measures.dax` separately (New measure). Create calculated table `Price Change` and `Discount` using New table with the definitions in that file. Set both values as percentages, single-select slicers. Add a single-select slicer for scenario_grid[brand]. The scenario grid is precomputed using the fitted SKU elasticity matrix; no Python plugin in Power BI is required. The controls select an exact grid row, with `ROUND` guarding CSV float representations. Set default scenario to one brand, 0% change, 0% discount. Add `Waterfall Steps` table and measure as supplied.

## 3. Pages and visuals

**Page 1 — Executive overview**: four cards (Total Revenue, Total GP, Gross Margin, Total Units); line chart axis weekly[week], values revenue and GP; line for promo share (separate chart); tier chart using tier_weekly with separate measures. The full category cards do not respond to the cohort tier slicer; label scope. 

**Page 2 — Elasticity lab**: matrix rows demand_tier, columns price_tier, value Segment Elasticity. Apply diverging conditional background colors centered at zero, blue for positive/red for negative; tooltips CI Low and CI High; SKU table with rank flags. Cluster confidence intervals do not solve price endogeneity. Add model comparison table with MAE, RMSE, WAPE and chronological split note.

**Page 3 — Promo effectiveness**: matched event cards for Immediate Lift, Post Units, Net Incremental GP and Retailer Profit per Subsidy; bar chart of incremental_units and post_incremental_units by tier; waterfall using Waterfall Steps[Step] sorted by [Order] and Waterfall Value (mark baseline/actual endpoints as totals where appropriate). Table promotion_summary filtered to exclude All shows bootstrap intervals by tier. Add event count and match distance. No manufacturer trade spend exists. Do not label retailer proxy as manufacturer ROI.

**Page 4 — What-if simulator**: brand and two parameters as above; cards Scenario Revenue, Scenario GP, Scenario Delta GP and Scenario Units; bar comparing Selected Delta Units vs Other Brand Delta Units. Line of scenario_grid[discount] vs scenario_grid[delta_gp], visual filtered to chosen brand and price change (use separate slicer on grid price_change or filter pane). Add explicit note that conditional scenarios use historical estimates, hold cost fixed, do not add a causal promotion effect and can extrapolate.

Apply theme via View > Themes > Browse for themes > `theme.json`. Save as `.pbix` locally or `.pbip` for version control. Do not publish real-data files or reports unless provider terms permit. Validate zero-change scenario equals baseline, slicer changes single grid row, totals agree with CSV, and source labels are visible.

Microsoft references:
- https://learn.microsoft.com/en-us/power-bi/transform-model/desktop-what-if
- https://learn.microsoft.com/en-us/power-bi/developer/projects/projects-overview

**Legacy data note:** The `brand` field is a product-group key. Values labeled Manufacturer proxy are inferred UPC prefixes, not confirmed brand names or corporate ownership. Interpret the scenario and Other Brand Delta Units measure as group-level spillovers in this case.
