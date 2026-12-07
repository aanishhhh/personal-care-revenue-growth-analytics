# Start here — Windows

Use Python 3.11–3.13 and recent Power BI Desktop. Extract this ZIP into a **new** folder, then open that exact folder in VS Code. `dir` must list `setup.ps1`, `finish.py`, `run.py`, and `requirements-shap.txt`. The ZIP is flat to avoid the nested-folder problem.

## Run the whole real-data build

Review the academic-use terms on the [official Chicago Booth page](https://www.chicagobooth.edu/research/kilts/research-data/dominicks). If you agree, run this in the VS Code PowerShell terminal:

```powershell
powershell -ExecutionPolicy Bypass -File .\setup.ps1 -Mode real -AcceptAcademicTerms
```

This creates a virtual environment in the correct folder, installs pinned dependencies including SHAP, attempts to download and validate the two official shampoo CSVs, runs tests, executes Python/SQL/econometrics/promotion matching/ML/SHAP, creates an HTML dashboard, generates an editable Power BI project, and runs structural validation. It does not silently substitute demo data if the official download or real-data model fails.

If the download is blocked, use the official page to download `upcsha.csv` and `wsha.zip`; extract the latter and place `upcsha.csv` and `wsha.csv` directly in `data/raw/`. Run the same command again. Existing files are reused after header validation. Real-data ingestion requires adequate RAM and disk space. If an analytical assumption fails (e.g. missing columns, duplicate keys, insufficient overlapping SKUs), retain the error and investigate rather than forcing a result.

## Demo (no real data or terms acceptance needed)

```powershell
powershell -ExecutionPolicy Bypass -File .\setup.ps1 -Mode demo
```

The demo output already in the archive is synthetic and can be opened without installing Python: double-click `outputs/demo/dashboard.html`.

## Check results

```powershell
Get-Content outputs/real/validation.json
Get-Content outputs/real/findings.md
Start-Process outputs/real/dashboard.html
```

For demo mode replace `real` with `demo`. Read warnings and `audit.json` before interpreting results. `BUILD COMPLETE` means Python execution and structural checks passed; it does not establish causal validity or native Power BI rendering.

## Open the Power BI report

Install the current [Power BI Desktop](https://powerbi.microsoft.com/desktop/). Run:

```powershell
Start-Process outputs/real/powerbi/PersonalCare.pbip
```

The `.pbip` report and sibling `.Report` and `.SemanticModel` folders must stay together. If prompted, enable Power BI project/PBIR support in File > Options and settings > Options > Preview features, restart Desktop, then open again. Refresh (Home > Refresh) to load the embedded snapshot. Select one brand, one price-change value and one discount on the simulator page. Check zero change against the HTML dashboard; set waterfall totals and elasticity-matrix conditional formatting as desired. Save As `.pbix` locally if you need a single native report file. The generated PBIP is an unvalidated Desktop candidate, not a compiled PBIX. If Desktop rejects the project, the full manual build recipe and DAX are in `dashboard/POWER_BI.md` and `dashboard/measures.dax`. Never mix real and demo files.

## Publish your repository safely

Create a new empty repository on GitHub named `personal-care-revenue-growth-analytics` (private initially). Do not create a remote README. In your local project root:

```powershell
git init
git add .
git status --short
git commit -m "Build personal care revenue growth analytics lab"
git branch -M main
git remote add origin https://github.com/YOUR-USERNAME/personal-care-revenue-growth-analytics.git
git push -u origin main
```

Replace `YOUR-USERNAME`; sign in when Git requests it. Before committing, inspect `git status`: raw scanner files, real outputs (including embedded PBIP snapshots), virtual environments, local databases and PBIX/PBIT files must not be staged. Keep the official data and derived reports local unless the provider permits publication. Do not claim an AB InBev affiliation. Use `docs/INTERVIEW.md` and the real validated findings to prepare your explanation.
