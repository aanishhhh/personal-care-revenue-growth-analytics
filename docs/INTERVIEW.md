# Interview and portfolio guide

## 60-second explanation (adapt after validating your real run)

I built a personal-care revenue growth analytics lab to evaluate the difference between sales growth and profitable incremental demand. I constructed a weekly store–UPC panel in SQL, adjusted prices for multi-unit offers, and estimated own- and cross-price elasticities with store and week fixed effects. To assess promotions I matched comparable stores selling the same product in the same week, estimated a two-week post-promotion effect, and bootstrapped the uncertainty. I compared a regularized log-linear model with gradient boosting on a chronological holdout, using SHAP to explain predictive patterns. The simulator uses a price-response matrix and retailer cost assumptions to compare volume, revenue and gross profit. The method is transferable to FMCG pricing and trade-spend decisions, but the historical US data cannot establish today's Indian consumer elasticities.

## What to demonstrate

- Start with the business question: incremental retailer profit, not simply units sold.
- Reconcile one SQL row: unit price, sales revenue, gross margin and unit cost.
- Open the fixed-effects matrix. Explain own vs cross elasticity, confidence intervals, rank and price endogeneity.
- Pick an isolated promo event, show baseline construction and post-event decline. Explain why matching does not randomize promotions.
- Compare holdout WAPE and MAE; show SHAP chart, explaining that feature attribution is predictive rather than causal.
- Set the simulator to zero change and then a price reduction. Compare gross profit and spillovers; explain the conditional constant-elasticity assumption.
- Show the Power BI report only after Desktop verification. Explain historical scope, limited six-SKU cohort and absent manufacturer trade spend.

## Questions to prepare

1. Why choose store × SKU × week? It captures local price and demand variation and avoids aggregation masking substitution.
2. Why use store and week fixed effects? Control persistent store differences and common temporal shocks, not all confounding.
3. Why exclude zero sales in log demand? Log(0) is undefined; results describe positive-sale observations and may be selected. Predictive log1p handles zeros.
4. Why not random train/test split? Time-dependent data would leak information across periods. A chronological split better represents prospective conditional prediction.
5. Does positive cross-elasticity prove cannibalisation? No. It suggests conditional substitution; common promotions, inventory and price endogeneity may bias it. Manufacturer ownership is not established by vendor/brand IDs.
6. What makes a promotion good? Compare incremental GP including post-promo effects and costs; a volume lift alone is insufficient.
7. Why not call this manufacturer ROI? Retailer gross margin does not reveal trade funding, advertising, distribution or manufacturer cost. The subsidy proxy is not actual spend.
8. How would you improve identification? Randomized pricing/promo pilots, pre-trend checks, longer windows, robust matching, instrument validity and multiple-testing control.
9. When would you choose ML? When nonlinear conditional prediction improves out-of-time error. Econometrics remains more directly interpretable for price-response assumptions.
10. What is SHAP? A decomposition of prediction relative to a reference; correlated features can share attribution and attribution does not show interventions.

## Resume bullets — use only what you personally understand and have verified

- Developed a Python/SQL commercial analytics pipeline to evaluate personal-care pricing and promotional effectiveness using weekly store–SKU scanner data; estimated own/cross-price elasticities and post-promotion incremental retailer gross profit.
- Compared econometric and gradient-boosting demand models using chronological evaluation and SHAP; built an interactive price and promotion scenario simulator and [Power BI report, only after verifying in Desktop].

If only the demo has run, replace “scanner data” with “synthetic scanner-format data” and avoid claiming observed market findings. Add real record counts and performance metrics only after reading the real audit and model metrics. No invented commercial savings or ROI percentages.
