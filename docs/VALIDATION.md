# Validation — final delivery

Validated in Linux with Python 3.13.5 and pinned primary packages. `python finish.py --mode demo` completed successfully with 5/5 unit tests, 14,976 valid synthetic scanner rows, 36 SKU elasticity coefficients, nine segment coefficients, 361 matched events, two predictive models and 41 SHAP features. The zero-change scenario reconciled. Power BI generator produced four pages and 28 visual definitions; structural validation verified each field reference against the generated model, all page positions and decoded table snapshots against their source CSVs. See `outputs/demo/validation.json`.

Not verified: official dataset access (network DNS unavailable here), real data schema/assumptions in execution, real estimates, native Power BI opening/refresh/rendering or the Windows PowerShell runner itself. A `.pbix` is not bundled. The PBIP is an editable candidate, not a Desktop-validated report. Data provenance is explicit; no synthetic fallback for real mode. The Windows runner must pass on the user's machine before calling the real-data build complete.

Official data documentation: https://kiltsdata.chicagobooth.edu/docs/datasets/dominicks-scanner/data-manual/

Power BI project and report format references:
- https://learn.microsoft.com/en-us/power-bi/developer/projects/projects-overview
- https://learn.microsoft.com/en-us/power-bi/developer/projects/projects-report
- https://learn.microsoft.com/en-us/rest/api/fabric/articles/item-management/definitions/semantic-model-definition
