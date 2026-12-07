"""One command from raw input to commercial outputs and dashboard."""
import argparse,json,hashlib,os
from pathlib import Path
os.environ.setdefault('OMP_NUM_THREADS','2'); os.environ.setdefault('OPENBLAS_NUM_THREADS','2')
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from src.demo import generate
from src.pipeline import build
from src.models import cohort,elasticity,segment_elasticity,challenger
from src.promotion import study
from src.simulator import scenarios
from src.report import dashboard
ROOT=Path(__file__).resolve().parent

def digest(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda:f.read(1024*1024),b''): h.update(chunk)
    return h.hexdigest()

def run(mode,shap=False):
    out=ROOT/'outputs'/mode; out.mkdir(parents=True,exist_ok=True)
    raw=ROOT/'data'/'raw' if mode=='real' else out/'fixture'
    if mode=='demo': generate(raw)
    print('Loading',mode,flush=True); panel,audit=build(raw,out)
    audit['source']=mode; audit['shap_requested']=bool(shap); audit['sha256']={f.name:digest(f) for f in raw.glob('*.csv') if f.name in ['upcsha.csv','wsha.csv']}
    sub,meta,wide,cutoff=cohort(panel); audit.update(train_end_week=int(cutoff),cohort_rows=len(sub),overlap_store_weeks=len(wide),coverage_fraction=len(wide)*6/len(sub),cohort_products=len(meta))
    print('Elasticities',flush=True); e=elasticity(sub,meta,wide,cutoff); seg=segment_elasticity(sub,meta,wide,cutoff)
    print('Holdout models',flush=True); metrics,pred,importance,depth=challenger(sub,wide,cutoff,shap)
    audit['shap_features']=int(importance.method.str.startswith('SHAP').sum()); audit['rank_deficient_sku_coefficients']=int(e.rank_deficient.sum()); audit['rank_deficient_segment_coefficients']=int(seg.rank_deficient.sum());
    print('Promotion matching',flush=True); events,promos=study(sub,cutoff)
    clean=sub[(sub.week<=cutoff)&(sub.promo==0)].merge(wide[['store','week']],on=['store','week'])
    base=clean.groupby('upc').agg(base_units=('units','mean'),base_price=('price','median'),unit_cost=('unit_cost','median')).join(meta[['brand','tier','description']]).reset_index()
    if len(base)!=len(meta): raise ValueError('Missing nonpromo baseline for a cohort SKU')
    scenario=scenarios(base,e)
    weekly=panel.groupby('week').agg(units=('units','sum'),revenue=('revenue','sum'),gross_profit=('gross_profit','sum'),promo_share=('promo','mean')).reset_index()
    tier=sub.groupby(['tier','week']).agg(units=('units','sum'),revenue=('revenue','sum'),gross_profit=('gross_profit','sum'),promo_share=('promo','mean')).reset_index()
    eda=sub.assign(depth_band=pd.cut(sub.discount_depth,[-.001,.05,.15,.25,1],labels=['0-5%','5-15%','15-25%','25%+'])).groupby(['tier','depth_band'],observed=True).agg(rows=('units','size'),mean_units=('units','mean'),mean_gp=('gross_profit','mean')).reset_index()
    exports={'weekly':weekly,'tier_weekly':tier,'products':meta.reset_index(),'elasticities':e,'segment_elasticities':seg,'model_metrics':metrics,'holdout_predictions':pred,'feature_importance':importance,'depth_response':depth,'promotion_events':events,'promotion_summary':promos,'scenario_baseline':base,'scenario_grid':scenario,'eda_discount':eda}
    for name,frame in exports.items(): frame.assign(source=mode).to_csv(out/f'{name}.csv',index=False)
    (out/'audit.json').write_text(json.dumps(audit,indent=2))
    fig,ax=plt.subplots(figsize=(10,4)); ax.plot(weekly.week,weekly.revenue,label='Revenue'); ax.plot(weekly.week,weekly.gross_profit,label='Gross profit'); ax.axvline(cutoff,ls='--',c='gray'); ax.legend(); ax.set(xlabel='Scanner week',ylabel='USD',title=f'{mode.upper()} | Category trends'); fig.tight_layout();fig.savefig(out/'weekly.png',dpi=130);plt.close(fig)
    if shap:
        top=importance[importance.method.str.startswith('SHAP')].nlargest(12,'importance').sort_values('importance')
        fig,ax=plt.subplots(figsize=(9,5)); ax.barh(top.feature,top.importance); ax.set(xlabel='Mean absolute SHAP (log1p units)',title=f'{mode.upper()} | Gradient boosting feature attribution'); fig.tight_layout(); fig.savefig(out/'shap_importance.png',dpi=150); plt.close(fig)
    dashboard(out,mode,exports,audit)
    best=metrics.sort_values('wape').iloc[0]; allpromo=promos[promos.tier=='All']; promo_text='No eligible matched events.' if allpromo.empty else f"{int(allpromo.iloc[0].events)} matched events; immediate lift {allpromo.iloc[0].lift:.1%}; total net incremental retailer GP ${allpromo.iloc[0].net_gp:,.2f}."
    (out/'findings.md').write_text(f'# {mode.upper()} run — findings\n\nSource: {mode}. Synthetic results are not market evidence.\n\n- Valid scanner rows: {len(panel):,}; model cohort: {len(meta)} SKUs; overlap fraction {audit["coverage_fraction"]:.1%}.\n- Chronological holdout winner by WAPE: {best.model} ({best.wape:.1%}).\n- {promo_text}\n- Scenario grid is a conditional price-only sensitivity, not a measured causal effect. Review confidence intervals, rank flags and support before using any estimates.\n- Retailer gross profit excludes manufacturer trade spend and fixed costs. No manufacturer ROI can be identified.\n',encoding='utf8')
    print('Done:',out,flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--mode',choices=['demo','real'],default='demo');p.add_argument('--shap',action='store_true');a=p.parse_args();run(a.mode,a.shap)
