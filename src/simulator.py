"""Constant-elasticity scenario engine; all scenarios are conditional, not causal forecasts."""
import numpy as np
import pandas as pd

def simulate(base, matrix, selected, change, discount):
    if not (-.2<=change<=.2 and 0<=discount<=.3): raise ValueError('Scenario outside allowed controls')
    x=base.copy().set_index('upc'); selected=set(selected)
    if not selected or not selected.issubset(x.index): raise ValueError('Unknown product selection')
    ratios=pd.Series(1.,index=x.index); ratios.loc[list(selected)]=(1+change)*(1-discount)
    b=matrix.pivot(index='demand_upc',columns='price_upc',values='elasticity').reindex(index=x.index,columns=x.index)
    if b.isna().any().any(): raise ValueError('Incomplete elasticity matrix')
    x['scenario_units']=x.base_units*np.exp(b.to_numpy()@np.log(ratios.to_numpy())); x['scenario_price']=x.base_price*ratios
    x['base_revenue']=x.base_price*x.base_units; x['scenario_revenue']=x.scenario_price*x.scenario_units
    x['base_gp']=(x.base_price-x.unit_cost)*x.base_units; x['scenario_gp']=(x.scenario_price-x.unit_cost)*x.scenario_units
    x['delta_gp']=x.scenario_gp-x.base_gp; x['delta_units']=x.scenario_units-x.base_units
    x['selected']=x.index.isin(selected); return x.reset_index()

def scenarios(base,matrix):
    rows=[]
    for brand,g in base.groupby('brand'):
        for change in [-.10,-.05,0,.05,.10]:
            for d in [0,.05,.10,.15,.20,.25,.30]:
                a=simulate(base,matrix,g.upc,change,d)
                row=dict(brand=brand,price_change=change,discount=d)
                for c in ['base_units','scenario_units','base_revenue','scenario_revenue','base_gp','scenario_gp','delta_gp']: row[c]=a[c].sum()
                row['selected_delta_units']=a.loc[a.selected,'delta_units'].sum(); row['other_brand_delta_units']=a.loc[~a.selected,'delta_units'].sum()
                rows.append(row)
    return pd.DataFrame(rows)
