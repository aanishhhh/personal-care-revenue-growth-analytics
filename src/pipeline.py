"""Load scanner CSVs and construct a validated SQLite analytical panel."""
import re
import sqlite3
from pathlib import Path
import numpy as np
import pandas as pd

ROOT=Path(__file__).resolve().parents[1]

def read(path):
    frame=pd.read_csv(path,dtype=str,encoding='latin1',keep_default_na=False)
    frame.columns=frame.columns.str.strip().str.upper()
    return frame

def num(x):
    return pd.to_numeric(x,errors='coerce')

def size_oz(s):
    # Conservative: simple ounce or milliliter sizes only; no ambiguous multipacks.
    m=re.fullmatch(r'\s*(\d+(?:\.\d+)?)\s*(FL\s*OZ|OZ|O|ML)\.?\s*',str(s).upper())
    if not m: return np.nan
    return float(m[1])/(29.5735 if m[2]=='ML' else 1)

def build(raw, out):
    p=read(raw/'upcsha.csv'); m=read(raw/'wsha.csv')
    if 'QU' not in m and 'QTY' in m: m=m.rename(columns={'QTY':'QU'})
    for frame, fields in [(p,['UPC','DESCRIP','SIZE']), (m,['UPC','STORE','WEEK','MOVE','QU','PRICE','PROFIT','SALE','OK'])]:
        missing=set(fields)-set(frame.columns)
        if missing: raise ValueError(f'Missing source fields: {missing}')
    p=p.assign(UPC=p.UPC.str.strip()); m=m.assign(UPC=m.UPC.str.strip())
    # Legacy Dominick's UPC files have no explicit brand or vendor columns.
    # The codebook describes the leading digits (before the final five)
    # as a manufacturer identifier. This is a proxy, not verified ownership.
    prefix=p.UPC.str.extract(r'^(\d+)\d{5}$',expand=False)
    proxy=('Manufacturer proxy: '+prefix.str.lstrip('0').replace('', '0')).fillna('SKU: '+p.UPC)
    group=proxy.copy()
    if {'VENDOR','BRAND'}.issubset(p.columns):
        vendor=p.VENDOR.str.strip(); brand=p.BRAND.str.strip()
        known=vendor.ne('') & brand.ne('')
        group.loc[known]=vendor.loc[known]+':'+brand.loc[known]
        grouping='vendor_brand_codes_with_manufacturer_proxy_fallback'
    else:
        grouping='upc_manufacturer_prefix_proxy_not_verified_brand'
    products=pd.DataFrame(dict(upc=p.UPC,description=p.DESCRIP.str.strip(),brand=group,size_oz=p.SIZE.map(size_oz)))
    movement=pd.DataFrame(dict(upc=m.UPC,store=num(m.STORE),week=num(m.WEEK),units=num(m.MOVE),qu=num(m.QU),price=num(m.PRICE),margin_pct=num(m.PROFIT),sale=m.SALE.str.strip().str.upper().replace({'NAN':'','.':''}),ok=num(m.OK)))
    audit={'product_grouping':grouping,'raw_movement':len(movement),'raw_products':len(products),'unmatched_upc':int((~movement.upc.isin(products.upc)).sum()),'flagged_or_missing_ok':int((movement.ok!=1).sum()),'unparsed_sizes':int(products.size_oz.isna().sum())}
    products=products.drop_duplicates(); movement=movement.drop_duplicates()
    audit['exact_duplicates_removed']=len(m)-len(movement)
    if products.upc.duplicated().any() or movement.duplicated(['store','upc','week']).any(): raise ValueError('Conflicting duplicate keys; resolve before modelling.')
    movement=movement.dropna(subset=['store','week','units','qu','price','margin_pct','ok'])
    movement=movement[(movement.store%1==0)&(movement.week%1==0)&(movement.week>0)]
    db=out/'analytics.sqlite'
    if db.exists(): db.unlink()
    with sqlite3.connect(db) as con:
        products.to_sql('products',con,index=False); movement.to_sql('movement',con,index=False)
        con.executescript((ROOT/'sql/01_panel.sql').read_text())
        panel=pd.read_sql_query('SELECT * FROM panel ORDER BY store,upc,week',con)
    if panel.empty: raise ValueError('No valid rows: inspect source format and flags.')
    audit['valid_rows']=len(panel); audit['raw_minus_valid']=len(m)-len(panel)
    panel['price_per_oz']=panel.price/panel.size_oz.where(panel.size_oz>0)
    # Reference price: median over last eight observed rows of carried-forward nonpromo prices, excluding current row.
    panel['reference_price']=panel.groupby(['store','upc'],sort=False)['price'].transform(lambda x: x.where(panel.loc[x.index,'promo'].eq(0)).ffill().shift().rolling(8,min_periods=3).median())
    panel['discount_depth']=(1-panel.price/panel.reference_price).clip(0,1)
    panel['source']=out.name
    return panel,audit
