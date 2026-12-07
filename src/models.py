"""Fixed-effects elasticity, predictive challenger and matched promotion study."""
import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.metrics import mean_absolute_error,mean_squared_error
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder
from sklearn.pipeline import make_pipeline
from sklearn.linear_model import Ridge

TIERS=['Budget','Core','Premium']

def cohort(panel):
    weeks=sorted(panel.week.unique()); cutoff=weeks[max(1,int(len(weeks)*.65))-1]
    pre=panel[panel.week<=cutoff]
    meta=pre.groupby('upc').agg(price_oz=('price_per_oz','median'),coverage=('week','count'),units=('units','sum'),brand=('brand','first'),description=('description','first')).dropna(subset=['price_oz'])
    meta=meta[meta.price_oz>0]
    # Require enough observations, select six high-coverage comparable SKUs, split by preperiod price/oz.
    if len(meta)<6: raise ValueError('Need at least six products with parseable package size.')
    # Greedy overlap selection on training data only; prevents picking non-coexisting SKUs.
    candidates=meta.sort_values(['coverage','units'],ascending=False).head(30)
    keys={u:set(zip(g.store,g.week)) for u,g in pre[pre.upc.isin(candidates.index)].groupby('upc')}
    selected=[candidates.index[0]]; common=keys[selected[0]].copy()
    while len(selected)<6:
        remaining=[u for u in candidates.index if u not in selected]
        choice=max(remaining,key=lambda u:len(common & keys[u]))
        common &= keys[choice]; selected.append(choice)
    meta=meta.loc[selected].sort_values('price_oz')
    meta['tier']=np.repeat(TIERS,2); meta['key']=[f'p{i}' for i in range(6)]
    sub=panel.merge(meta[['tier','key']],left_on='upc',right_index=True,how='inner')
    wide=sub.pivot(index=['store','week'],columns='key',values='price').dropna().reset_index()
    if len(wide[wide.week<=cutoff])<100 or wide[wide.week<=cutoff].store.nunique()<8 or len(wide[wide.week>cutoff])<10: raise ValueError('Insufficient overlapping observations for fixed-effects cohort.')
    for k in meta.key: wide['ln_'+k]=np.log(wide[k])
    return sub,meta,wide,cutoff

def elasticity(sub,meta,wide,cutoff):
    train=wide[wide.week<=cutoff]; rows=[]
    for upc,r in meta.iterrows():
        z=sub[sub.upc==upc].merge(train[['store','week']+['ln_'+k for k in meta.key]],on=['store','week'])
        z=z[z.units>0].copy(); z['ln_units']=np.log(z.units)
        if len(z)<100 or z.store.nunique()<8: raise ValueError('Insufficient positive-volume training observations.')
        formula='ln_units ~ '+' + '.join('ln_'+k for k in meta.key)+' + promo + C(store) + C(week)'
        fit=smf.ols(formula,z).fit(cov_type='cluster',cov_kwds={'groups':z.store})
        ci=fit.conf_int(); rank=int(fit.model.rank); ncols=fit.model.exog.shape[1]
        for other,o in meta.iterrows():
            k='ln_'+o.key
            rows.append(dict(demand_upc=upc,price_upc=other,demand_tier=r.tier,price_tier=o.tier,elasticity=fit.params[k],low=ci.loc[k,0],high=ci.loc[k,1],p_value=fit.pvalues[k],n=int(fit.nobs),stores=z.store.nunique(),rank_deficient=rank<ncols,kind='own' if upc==other else 'cross'))
    return pd.DataFrame(rows)

def segment_elasticity(sub,meta,wide,cutoff):
    # Equal-weight geometric fixed-basket pack-price indices; volume = packages, not liters.
    z=sub.merge(wide[['store','week']],on=['store','week'])
    z['ln_price']=np.log(z.price)
    grouped=z.groupby(['store','week','tier']).agg(volume=('units','sum'),ln_price=('ln_price','mean'),promo_share=('promo','mean')).reset_index()
    prices=grouped.pivot(index=['store','week'],columns='tier',values='ln_price').rename(columns=lambda x:'ln_'+x).reset_index()
    rows=[]
    for t in TIERS:
        x=grouped[(grouped.tier==t)&(grouped.week<=cutoff)].merge(prices,on=['store','week']); x=x[x.volume>0].copy(); x['ln_units']=np.log(x.volume)
        fit=smf.ols('ln_units ~ ln_Budget + ln_Core + ln_Premium + promo_share + C(store) + C(week)',x).fit(cov_type='cluster',cov_kwds={'groups':x.store})
        ci=fit.conf_int()
        for v in TIERS:
            k='ln_'+v; rows.append(dict(demand_tier=t,price_tier=v,elasticity=fit.params[k],low=ci.loc[k,0],high=ci.loc[k,1],p_value=fit.pvalues[k],n=len(x),stores=x.store.nunique(),rank_deficient=fit.model.rank<fit.model.exog.shape[1]))
    return pd.DataFrame(rows)

def challenger(sub,wide,cutoff,do_shap=False):
    z=sub.merge(wide[['store','week']+['ln_p'+str(i) for i in range(6)]],on=['store','week']).copy()
    z['season_sin']=np.sin(2*np.pi*z.week/52); z['season_cos']=np.cos(2*np.pi*z.week/52)
    z=z.dropna(subset=['discount_depth']); z['ln_price']=np.log(z.price)
    cols=['ln_price','promo','discount_depth','season_sin','season_cos']+['ln_p'+str(i) for i in range(6)]
    cats=['upc','store']; train=z[z.week<=cutoff]; test=z[z.week>cutoff]
    if len(test)<30: raise ValueError('Insufficient chronological holdout.')
    def preprocess(): return ColumnTransformer([('numeric','passthrough',cols),('category',OneHotEncoder(handle_unknown='ignore',sparse_output=False),cats)])
    # Compatibility with sklearn >=1.2 (older local versions also supported).
    try: preprocess()
    except TypeError:
        def preprocess(): return ColumnTransformer([('numeric','passthrough',cols),('category',OneHotEncoder(handle_unknown='ignore',sparse=False),cats)])
    models={'log_linear':Ridge(alpha=1),'gradient_boosting':HistGradientBoostingRegressor(max_iter=120,max_leaf_nodes=15,l2_regularization=2,random_state=42)}
    scores=[]; predictions=test[['store','week','upc','units']].copy(); importance=pd.DataFrame(); depth_response=pd.DataFrame()
    for name,est in models.items():
        pipe=make_pipeline(preprocess(),est); pipe.fit(train[cols+cats],np.log1p(train.units))
        # Duan smearing from training residuals; no test targets used for fitting.
        smear=np.mean(np.exp(np.log1p(train.units)-pipe.predict(train[cols+cats])))
        pred=np.maximum(0,np.exp(pipe.predict(test[cols+cats]))*smear-1)
        predictions[name]=pred; scores.append(dict(model=name,mae=mean_absolute_error(test.units,pred),rmse=np.sqrt(mean_squared_error(test.units,pred)),wape=np.abs(test.units-pred).sum()/max(test.units.sum(),1),train_rows=len(train),test_rows=len(test)))
        if name=='gradient_boosting':
            sample_rows=test.sample(min(250,len(test)),random_state=42)
            sample=sample_rows[cols+cats].copy()
            # Descriptive conditional diagnostic; changing depth alone can be inconsistent with price.
            from sklearn.inspection import permutation_importance
            perm=permutation_importance(pipe,sample,np.log1p(test.loc[sample.index,'units']),n_repeats=3,random_state=42,scoring='neg_mean_absolute_error')
            importance=pd.DataFrame({'feature':cols+cats,'importance':perm.importances_mean,'method':'heldout permutation (log MAE)'})
            response=[]
            for d in np.arange(0,.31,.05):
                v=sample.copy(); old=v.discount_depth.clip(0,.95); ratio=(1-d)/(1-old); v['discount_depth']=d; v['promo']=int(d>0); v['ln_price']+=np.log(ratio)
                for i,k in enumerate(['ln_p'+str(i) for i in range(6)]):
                    # Update only the actual focal SKU's price predictor.
                    match=sample_rows.key.eq('p'+str(i)); v.loc[match,k]+=np.log(ratio[match])
                response.append({'discount_depth':d,'predicted_units':np.maximum(0,np.exp(pipe.predict(v))*smear-1).mean()})
            depth_response=pd.DataFrame(response)
            if do_shap:
                import shap
                transformed=pipe[0].transform(sample)
                explainer=shap.TreeExplainer(pipe[1])
                vals=explainer(transformed[:100])
                importance=pd.concat([importance,pd.DataFrame({'feature':pipe[0].get_feature_names_out(),'importance':np.abs(vals.values).mean(axis=0),'method':'SHAP mean absolute log units'})],ignore_index=True)

    return pd.DataFrame(scores),predictions,importance,depth_response
