"""Validate generated tables, scenario reconciliation and PBIP references without Desktop."""
import base64,json,re,zlib,io
from pathlib import Path
import numpy as np
import pandas as pd

def validate_outputs(out):
    out=Path(out); audit=json.loads((out/'audit.json').read_text()); mode=out.name
    assert audit['source']==mode and audit['valid_rows']>0
    s=pd.read_csv(out/'scenario_grid.csv'); zero=s[np.isclose(s.price_change,0)&np.isclose(s.discount,0)]
    assert len(zero)==s.brand.nunique() and np.allclose(zero.delta_gp,0)
    assert np.allclose(zero.base_units,zero.scenario_units) and np.allclose(zero.base_revenue,zero.scenario_revenue)
    e=pd.read_csv(out/'elasticities.csv'); assert len(e)==36 and not e[['demand_upc','price_upc']].duplicated().any(); assert np.isfinite(e.elasticity).all()
    m=pd.read_csv(out/'model_metrics.csv'); assert len(m)==2 and np.isfinite(m[['mae','rmse','wape']]).all().all()
    fi=pd.read_csv(out/'feature_importance.csv'); shap=fi[fi.method.str.startswith('SHAP')]; assert len(shap)>0 and np.isfinite(shap.importance).all()
    root=out/'powerbi'; sem=json.loads((root/'PersonalCare.SemanticModel/model.bim').read_text()); fields={}; row_counts={}
    seen_measures=set()
    for t in sem['model']['tables']:
        for measure in t.get('measures',[]):
            name=measure['name']; key=name.casefold()
            assert key not in seen_measures, f'Duplicate measure: {name}'
            assert not re.match(r'^(VAR|RETURN)\b',name,re.IGNORECASE), f'Invalid measure name: {name}'
            assert measure['expression'].strip(), f'Empty measure: {name}'
            seen_measures.add(key)
        fields[t['name']]={'Column':{c['name'] for c in t['columns']},'Measure':{m['name'] for m in t.get('measures',[])}}
        expr='\n'.join(t['partitions'][0]['source']['expression']); encoded=re.search(r'Binary.FromText\("([A-Za-z0-9+/=]+)"',expr).group(1)
        data=zlib.decompress(base64.b64decode(encoded),wbits=-15); frame=pd.read_csv(io.BytesIO(data),dtype=str,keep_default_na=False)
        assert list(frame.columns)==[c['name'] for c in t['columns']]
        source=out/(t['name']+'.csv')
        if source.exists(): pd.testing.assert_frame_equal(frame,pd.read_csv(source,dtype=str,keep_default_na=False))
        row_counts[t['name']]=len(frame)
    definition=root/'PersonalCare.Report/definition'; pages=json.loads((definition/'pages/pages.json').read_text())['pageOrder']; assert len(pages)==4
    visuals=0
    for page in pages:
        folder=definition/'pages'/page; assert json.loads((folder/'page.json').read_text())['name']==page
        for v in folder.glob('visuals/*/visual.json'):
            body=json.loads(v.read_text()); assert body['name']==v.parent.name; pos=body['position']; assert pos['x']+pos['width']<=1280 and pos['y']+pos['height']<=720
            for role in body['visual']['query']['queryState'].values():
                for proj in role['projections']:
                    kind,ref=next(iter(proj['field'].items())); assert ref['Property'] in fields[ref['Expression']['SourceRef']['Entity']][kind]
            visuals+=1
    assert visuals>=20
    warnings=[]
    if e.rank_deficient.any(): warnings.append('SKU fixed-effects design is rank deficient; scenarios should not be trusted without revising model.')
    if audit['rank_deficient_segment_coefficients']: warnings.append('Segment rank deficiency.')
    if e.loc[e.kind=='own','elasticity'].gt(0).any(): warnings.append('At least one positive own-price coefficient; investigate endogeneity and identification.')
    if mode=='demo': warnings.append('Synthetic data only.')
    warnings.append('Power BI Desktop opening, refresh and rendering not verified by this structural validator.')
    return {'source':mode,'scenario_zero_reconciled':True,'sku_coefficients':len(e),'shap_features':len(shap),'powerbi_pages':len(pages),'powerbi_visuals':visuals,'embedded_tables':row_counts,'warnings':warnings}
