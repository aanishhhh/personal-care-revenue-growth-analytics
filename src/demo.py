"""Generate a deterministic, explicitly synthetic scanner-format fixture."""
import numpy as np
import pandas as pd

def generate(root, seed=42):
    root.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(seed)
    products=[]; rows=[]
    base=np.array([2.8,3.0,4.5,4.8,7.0,7.5]); n=6
    for j in range(n):
        products.append(dict(UPC=str(100000+j),DESCRIP=f'Demo {"ABC"[j%3]} shampoo {j+1}',SIZE='12 OZ',COMMODITY=1,VENDOR=1+j%3,BRAND=j%3+1))
    for s in range(1,25):
        store=rng.normal(0,.22); prev=np.zeros(n)
        for w in range(1,105):
            season=.12*np.sin(2*np.pi*w/52)
            promo=rng.random(n)<.16
            depth=promo*rng.choice([.1,.2,.3],n)
            p=base*(1+0.035*np.sin(w/11)+rng.normal(0,.025,n))*(1-depth)
            ratio=np.log(p/base)
            logq=3.5+store+season-1.65*ratio+.19*(sum(ratio)-ratio)+.10*promo-.23*prev+rng.normal(0,.15,n)
            units=rng.poisson(np.exp(logq)); cost=base*.62
            for j in range(n):
                bundle=2 if rng.random()<.05 else 1
                rows.append(dict(STORE=s,UPC=str(100000+j),WEEK=w,MOVE=units[j],QU=bundle,PRICE=round(p[j]*bundle,4),PROFIT=round(100*(p[j]-cost[j])/p[j],4),SALE='S' if promo[j] else '',OK=1))
            prev=promo.astype(float)
    pd.DataFrame(products).to_csv(root/'upcsha.csv',index=False)
    pd.DataFrame(rows).to_csv(root/'wsha.csv',index=False)
