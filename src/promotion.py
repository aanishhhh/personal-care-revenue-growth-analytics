"""Matched isolated promotion events with a two-week post-period and cluster bootstrap."""
import numpy as np
import pandas as pd

def study(sub,cutoff,seed=42):
    x=sub.sort_values(['store','upc','week']).copy(); grp=x.groupby(['store','upc'])
    for offset in [-2,-1,1,2]:
        for field in ['week','units','promo','gross_profit']:
            x[f'{field}_{offset}']=grp[field].shift(-offset)
    valid=np.ones(len(x),dtype=bool)
    for off in [-2,-1,1,2]: valid &= (x[f'week_{off}']==x.week+off)&(x[f'promo_{off}']==0)
    x=x[valid & (x.week>cutoff+2)].copy()
    x['pre_units']=(x['units_-1']+x['units_-2'])/2; x['pre_gp']=(x['gross_profit_-1']+x['gross_profit_-2'])/2
    x=x[x.pre_units>0]
    x['post_units']=x['units_1']+x['units_2']; x['post_gp']=x['gross_profit_1']+x['gross_profit_2']
    events=[]
    for (_, _),g in x.groupby(['upc','week']):
        controls=g[g.promo==0]
        if controls.empty: continue
        for r in g[g.promo==1].itertuples():
            # Same UPC/week and similar pre-sales, with a 35% log-distance caliper.
            distance=np.abs(np.log(controls.pre_units/r.pre_units)); idx=distance.idxmin()
            if distance.loc[idx]>.35: continue
            c=controls.loc[idx]; base=r.pre_units+(c.units-c.pre_units); post_base=2*r.pre_units+(c.post_units-2*c.pre_units)
            gp_base=r.pre_gp+(c.gross_profit-c.pre_gp); post_gp_base=2*r.pre_gp+(c.post_gp-2*c.pre_gp)
            if base<=0 or post_base<=0: continue
            events.append(dict(upc=r.upc,tier=r.tier,store=r.store,control_store=int(c.store),week=r.week,depth=r.discount_depth,pre_units=r.pre_units,control_pre_units=c.pre_units,match_distance=distance.loc[idx],actual_units=r.units,baseline_units=base,incremental_units=r.units-base,post_incremental_units=r.post_units-post_base,actual_gp=r.gross_profit,baseline_gp=gp_base,incremental_gp=r.gross_profit-gp_base,post_incremental_gp=r.post_gp-post_gp_base,discount_subsidy=max(0,(r.reference_price-r.price)*base) if np.isfinite(r.reference_price) else np.nan))
    e=pd.DataFrame(events)
    fields=['tier','events','stores','lift','lift_low','lift_high','net_units','net_gp','net_gp_low','net_gp_high','discount_subsidy','profit_per_subsidy']
    if e.empty: return pd.DataFrame(columns=['upc','tier','store','control_store','week','depth','actual_units','baseline_units','incremental_units','post_incremental_units','actual_gp','baseline_gp','incremental_gp','post_incremental_gp','discount_subsidy']),pd.DataFrame(columns=fields)
    e['net_units']=e.incremental_units+e.post_incremental_units; e['net_gp']=e.incremental_gp+e.post_incremental_gp
    rng=np.random.default_rng(seed); summary=[]
    for tier,g in [('All',e),*list(e.groupby('tier'))]:
        # Week blocks preserve shared matched controls within each week; adjacent events can still correlate.
        sums=g.groupby('week')[['incremental_units','baseline_units','net_gp']].sum().to_numpy(); n=len(sums)
        b=sums[rng.integers(0,n,size=(400,n))].sum(axis=1); lift=b[:,0]/b[:,1]; gp=b[:,2]
        subsidy=g.discount_subsidy.sum(min_count=1)
        summary.append(dict(tier=tier,events=len(g),stores=g.store.nunique(),lift=g.incremental_units.sum()/g.baseline_units.sum(),lift_low=np.quantile(lift,.025),lift_high=np.quantile(lift,.975),net_units=g.net_units.sum(),net_gp=g.net_gp.sum(),net_gp_low=np.quantile(gp,.025),net_gp_high=np.quantile(gp,.975),discount_subsidy=subsidy,profit_per_subsidy=g.net_gp.sum()/subsidy if subsidy>0 else np.nan))
    return e,pd.DataFrame(summary,columns=fields)
