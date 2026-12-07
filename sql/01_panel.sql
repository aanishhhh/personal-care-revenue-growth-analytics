-- One row per store, product and week, following the source bundle-price convention.
CREATE TABLE panel AS
SELECT m.store,m.upc,m.week,p.description,p.brand,p.size_oz,
       m.units,m.price/m.qu AS price, m.margin_pct,
       m.sale, CASE WHEN m.sale IN ('B','C','S') THEN 1 ELSE 0 END AS promo,
       m.units*m.price/m.qu AS revenue,
       m.units*m.price/m.qu*m.margin_pct/100.0 AS gross_profit,
       m.price/m.qu*(1-m.margin_pct/100.0) AS unit_cost
FROM movement m JOIN products p ON m.upc=p.upc
WHERE m.ok=1 AND m.units>=0 AND m.price>0 AND m.qu>0
  AND m.margin_pct<=100 AND m.margin_pct IS NOT NULL
  AND m.sale IN ('','B','C','S');
CREATE UNIQUE INDEX panel_key ON panel(store,upc,week);
