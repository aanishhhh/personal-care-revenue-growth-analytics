# Personal Care Revenue Growth Analytics

**Shampoo price elasticity · Promotion incrementality · Portfolio what-if scenarios**

Independent academic portfolio project for FMCG commercial analytics. Built in Python, SQLite SQL, econometrics, gradient boosting and reporting. Not affiliated with AB InBev or the data provider.

## Quick start

Read [START_HERE.md](START_HERE.md) for the full Windows workflow, source acquisition, Power BI and GitHub setup. Python 3.11–3.13 recommended. From the folder containing `setup.ps1`:

```powershell
powershell -ExecutionPolicy Bypass -File .\setup.ps1 -Mode demo
```

After reviewing the academic-use terms at the official dataset page, if you agree:

```powershell
powershell -ExecutionPolicy Bypass -File .\setup.ps1 -Mode real -AcceptAcademicTerms
```

The runner creates the environment, installs dependencies, obtains and validates official files in real mode, runs tests, executes the full SHAP-enabled pipeline, builds the offline HTML dashboard and editable PBIP candidate, then checks output reconciliation and report bindings. It fails explicitly rather than substituting demo data. If automatic downloads fail, download `upcsha.csv` and `wsha.zip` manually from the official [Dominick's page](https://www.chicagobooth.edu/research/kilts/research-data/dominicks); extract both CSVs to `data/raw/` and rerun. Linux/macOS: create and activate a venv, `pip install -r requirements-shap.txt`, then `python finish.py --mode demo` or `python finish.py --mode real --accept-academic-terms`.

Included demo results are synthetic, and `outputs/demo/dashboard.html` opens directly. Power BI snapshot: `outputs/demo/powerbi/PersonalCare.pbip` (or `outputs/real/` after a real run). Refresh in recent Power BI Desktop and verify rendering. See [START_HERE](START_HERE.md) and [manual report build](dashboard/POWER_BI.md).

**Data acknowledgement:** Dominick's Finer Foods Scanner Dataset, Kilts Center for Marketing at the University of Chicago Booth School of Business. Academic research use only. Historical US data; not contemporary Indian market evidence. Do not redistribute the original data or publish derived outputs without checking the provider's terms. Synthetic demo may be shared as such.

## Architecture

```text
raw scanner files -> validation -> SQL panel -> fixed training cohort
  -> EDA and retailer KPIs
  -> SKU and segment fixed effects + clustered intervals
  -> chronological log-linear vs gradient boosting evaluation
  -> matched isolated promo events + bootstrap intervals
  -> elasticity-based brand scenario grid
  -> HTML dashboard + CSVs for Power BI
```

| Path | Purpose |
|---|---|
| src/demo.py | Deterministic synthetic fixture |
| src/pipeline.py + sql/01_panel.sql | Ingestion, joins, quality checks, financial metrics |
| src/models.py | Cohort, elasticity, holdout prediction, importance |
| src/promotion.py | Matching, post-promo effect, bootstrap |
| src/simulator.py | Cross-price scenario engine |
| run.py | Orchestration, EDA, CSVs, findings |
| setup.ps1 / finish.py | One-command Windows setup and build |
| src/acquire.py / src/powerbi.py / src/qa.py | Official download, portable PBIP snapshots and structural validation |
| dashboard/ | Interactive HTML template, Power BI build guide, theme, DAX |
| outputs/demo/ | Executed example, metrics, graphs, dashboard |
| tests/ | Automated validation |
| docs/ | Methods, limitations and interview guide |

## Portfolio completion status

End-to-end Python/SQL/SHAP pipeline and PBIP structural checks passed with generated synthetic data; real shampoo files are not bundled or executed in the authoring environment. Four-page native PBIP candidate generated; Power BI Desktop is unavailable here, so there is no compiled or tested PBIX file. Open and refresh the PBIP in Desktop; use the supplied import instructions and DAX as fallback. No real-data finding or actual manufacturer trade ROI is claimed. See `docs/METHODOLOGY.md` for limitations. Do not present demo results as observed retail evidence.

## Learning sequence

Read the SQL first, then inspect `audit.json` and `weekly.csv`. Recalculate one bundle example by hand. Read `cohort` and elasticity functions and interpret confidence intervals. Compare model WAPE on holdout. Trace one event through the matching code and compute lift and net GP. Change a simulator slider and reconcile the calculation. Finally build the Power BI pages and write recommendations only from the real run. 
