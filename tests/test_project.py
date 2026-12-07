import numpy as np
import pandas as pd
import pytest
from src.demo import generate
from src.pipeline import build,size_oz
from src.simulator import simulate
from src.models import cohort
from src.promotion import study

@pytest.fixture(scope='module')
def panel(tmp_path_factory):
    root=tmp_path_factory.mktemp('scanner'); generate(root); p,a=build(root,root);return p,a

def test_sizes():
    assert size_oz('12 OZ')==12
    assert size_oz('100 ML')==pytest.approx(3.3814,rel=.001)
    assert np.isnan(size_oz('2 X 12 OZ'))

def test_financial_and_grain(panel):
    p,a=panel;assert a['valid_rows']==14976;assert not p.duplicated(['store','upc','week']).any()
    assert np.allclose(p.revenue,p.units*p.price);assert np.allclose(p.gross_profit,p.revenue*p.margin_pct/100)
    assert (p.groupby(['store','upc']).head(3).reference_price.isna()).all()

def test_cohort(panel):
    p,_=panel;s,m,w,c=cohort(p);assert len(m)==6;assert c<max(w.week);assert len(w)*6==len(s)

def test_simulator():
    b=pd.DataFrame({'upc':['a','b'],'brand':['x','y'],'base_units':[100.,100.],'base_price':[5.,5.],'unit_cost':[3.,3.]})
    m=pd.DataFrame({'demand_upc':['a','a','b','b'],'price_upc':['a','b','a','b'],'elasticity':[-2,.5,.5,-2]})
    zero=simulate(b,m,['a'],0,0); assert np.allclose(zero.delta_gp,0);assert np.allclose(zero.scenario_units,b.base_units)
    a=simulate(b,m,['a'],0,.1);assert a.scenario_units.iloc[0]>100;assert a.scenario_units.iloc[1]<100
    with pytest.raises(ValueError):simulate(b,m,['missing'],0,.1)

def test_matches(panel):
    p,_=panel;s,m,w,c=cohort(p);e,summary=study(s,c);assert len(e)>0;assert (e.store!=e.control_store).all();assert (e.week>c+2).all();assert np.allclose(e.net_gp,e.incremental_gp+e.post_incremental_gp)


def test_legacy_upc_schema(tmp_path):
    from src.acquire import validate
    generate(tmp_path)
    products=pd.read_csv(tmp_path/'upcsha.csv',dtype=str)
    movement=pd.read_csv(tmp_path/'wsha.csv',dtype=str)
    mapping={u: str(12345+i%3)+str(i).zfill(5) for i,u in enumerate(products.UPC)}
    products['UPC']=products.UPC.map(mapping)
    movement['UPC']=movement.UPC.map(mapping)
    products=products.drop(columns=['VENDOR','BRAND']).rename(columns={'COMMODITY':'COM_CODE'})
    products['NITEM']=range(len(products)); products['CASE']=12
    products.to_csv(tmp_path/'upcsha.csv',index=False)
    movement.to_csv(tmp_path/'wsha.csv',index=False)
    validate(tmp_path/'upcsha.csv','upcsha.csv')
    validate(tmp_path/'wsha.csv','wsha.csv')
    p,a=build(tmp_path,tmp_path)
    assert a['valid_rows']==14976
    assert p.brand.nunique()==3
    assert p.brand.str.startswith('Manufacturer proxy: ').all()
    assert a['product_grouping']=='upc_manufacturer_prefix_proxy_not_verified_brand'
