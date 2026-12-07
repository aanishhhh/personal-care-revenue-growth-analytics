"""Generate an editable PBIP snapshot (native Desktop validation still required)."""
import argparse, base64, hashlib, json, re, zlib
from pathlib import Path
import pandas as pd

ROOT=Path(__file__).resolve().parents[1]
BASE='https://developer.microsoft.com/json-schemas/fabric/'
REPORT=BASE+'item/report/'
NAME='PersonalCare'
TABLES=['weekly','tier_weekly','segment_elasticities','elasticities','promotion_events','promotion_summary','model_metrics','scenario_grid','scenario_baseline','depth_response','feature_importance']
TEXT={'source','brand','upc','demand_upc','price_upc','tier','demand_tier','price_tier','description','kind','model','feature','method','rank_deficient','Step'}
INT={'week','store','control_store','n','stores','events','train_rows','test_rows','Order'}
PCT={'price_change','discount','Value','lift','lift_low','lift_high','promo_share','wape','discount_depth','depth'}

def write(p,obj):
    p.parent.mkdir(parents=True,exist_ok=True); p.write_text(json.dumps(obj,indent=2,ensure_ascii=False),encoding='utf8')

def uid(s): return hashlib.sha1(s.encode()).hexdigest()[:20]

def snapshot(name,frame):
    cols=[]; mtypes=[]
    for c in frame.columns:
        kind,mt=('string','type text') if c in TEXT else ('int64','Int64.Type') if c in INT else ('double','type number')
        fmt='0.0%' if c in PCT else '#,##0.00' if kind=='double' else '0' if kind=='int64' else None
        col={'name':c,'dataType':kind,'sourceColumn':c,'summarizeBy':'none'}
        if fmt: col['formatString']=fmt
        cols.append(col); mtypes.append('{'+json.dumps(c)+', '+mt+'}')
    # Embed the compressed snapshot in Power Query so moving the extracted folder cannot break file paths.
    co=zlib.compressobj(level=9,wbits=-15); data=frame.to_csv(index=False).encode('utf8'); encoded=base64.b64encode(co.compress(data)+co.flush()).decode('ascii')
    expr=['let',f'    Source = Csv.Document(Binary.Decompress(Binary.FromText("{encoded}", BinaryEncoding.Base64), Compression.Deflate), [Delimiter=",", Columns={len(cols)}, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),','    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),','    Typed = Table.TransformColumnTypes(Headers, {'+', '.join(mtypes)+'}, "en-US")','in','    Typed']
    return {'name':name,'columns':cols,'partitions':[{'name':name,'mode':'import','source':{'type':'m','expression':expr}}]}

def parse_dax(dax):
    """Read the project's DAX definitions without splitting VAR assignments."""
    blocks=[]
    current=None
    for line in dax.splitlines():
        if not line.strip() or line.lstrip().startswith('//'):
            continue
        match=re.match(r'^([A-Za-z][A-Za-z ]+)\s*=\s*(.*)$',line)
        if match and not re.match(r'^\s*(VAR|RETURN)\b',line,re.IGNORECASE):
            if current is not None:
                blocks.append(current)
            current=[match[1].strip(),match[2]]
        elif current is not None:
            current[1]+='\n'+line
        else:
            raise ValueError(f'DAX content before a definition: {line}')
    if current is not None:
        blocks.append(current)
    seen=set()
    for name,expr in blocks:
        if name.casefold() in seen or not expr.strip():
            raise ValueError(f'Duplicate or empty DAX definition: {name}')
        seen.add(name.casefold())
    return [(name,expr.strip()) for name,expr in blocks]


def generate(mode):
    out=ROOT/'outputs'/mode; dest=out/'powerbi'; sem=dest/(NAME+'.SemanticModel'); rep=dest/(NAME+'.Report'); definition=rep/'definition'
    tables={}
    for name in TABLES:
        df=pd.read_csv(out/(name+'.csv'),dtype=str,keep_default_na=False)
        tables[name]=snapshot(name,df)
    tables['Price Change']=snapshot('Price Change',pd.DataFrame({'Value':[-.1,-.05,0,.05,.1]}))
    tables['Discount']=snapshot('Discount',pd.DataFrame({'Value':[0,.05,.1,.15,.2,.25,.3]}))
    tables['Waterfall Steps']=snapshot('Waterfall Steps',pd.DataFrame({'Step':['Zero increment','Promo GP change','Post GP change','Net versus baseline'],'Order':[1,2,3,4]}))
    tables['Waterfall Steps']['columns'][0]['sortByColumn']='Order'
    # Reuse reviewed DAX; actual parameter tables are imported snapshots, not duplicated DAX tables.
    blocks=parse_dax((ROOT/'dashboard/measures.dax').read_text(encoding='utf-8'))
    measures={}
    for name,expr in blocks:
        if name in ['Price Change','Discount','Waterfall Steps']: continue
        table='weekly' if name.startswith('Total') or name=='Gross Margin' else 'tier_weekly' if name.startswith('Tier ') else 'segment_elasticities' if name in ['Segment Elasticity','CI Low','CI High'] else 'scenario_grid' if name.startswith('Scenario') or 'Delta Units' in name else 'Waterfall Steps' if name=='Waterfall Value' else 'promotion_events'
        fmt='0.0%' if name in ['Gross Margin','Immediate Lift'] else '$#,##0.00;($#,##0.00)' if any(k in name for k in ['GP','Revenue','Waterfall']) else '#,##0.00'
        tables[table].setdefault('measures',[]).append({'name':name,'expression':expr.strip(),'formatString':fmt}); measures[name]=table
    for name,table,expr,fmt in [('Promo Share','weekly','AVERAGE(weekly[promo_share])','0.0%'),('Model WAPE','model_metrics','SELECTEDVALUE(model_metrics[wape])','0.0%'),('Predicted Units','depth_response','SELECTEDVALUE(depth_response[predicted_units])','#,##0.0'),('Feature Importance','feature_importance','SELECTEDVALUE(feature_importance[importance])','0.0000')]:
        tables[table].setdefault('measures',[]).append({'name':name,'expression':expr,'formatString':fmt}); measures[name]=table
    write(sem/'definition.pbism',{'$schema':BASE+'item/semanticModel/definitionProperties/1.0.0/schema.json','version':'1.0','settings':{}})
    write(sem/'model.bim',{'compatibilityLevel':1600,'model':{'culture':'en-US','sourceQueryCulture':'en-US','defaultPowerBIDataSourceVersion':'powerBI_V3','tables':list(tables.values()),'relationships':[]}})
    write(dest/(NAME+'.pbip'),{'$schema':BASE+'pbip/pbipProperties/1.0.0/schema.json','version':'1.0','artifacts':[{'report':{'path':NAME+'.Report'}}],'settings':{'enableAutoRecovery':True}})
    write(rep/'definition.pbir',{'$schema':REPORT+'definitionProperties/2.0.0/schema.json','version':'4.0','datasetReference':{'byPath':{'path':'../'+NAME+'.SemanticModel'}}})
    write(definition/'version.json',{'$schema':REPORT+'definition/versionMetadata/1.0.0/schema.json','version':'2.0.0'})
    theme=json.loads((ROOT/'dashboard/theme.json').read_text()); theme['name']='PersonalCareTheme'
    write(rep/'StaticResources/SharedResources/BaseThemes/PersonalCareTheme.json',theme)
    write(definition/'report.json',{'$schema':REPORT+'definition/report/3.2.0/schema.json','themeCollection':{'baseTheme':{'name':'PersonalCareTheme','reportVersionAtImport':{'visual':'2.6.0','report':'3.1.0','page':'2.3.0'},'type':'SharedResources'}},'resourcePackages':[{'name':'SharedResources','type':'SharedResources','items':[{'name':'PersonalCareTheme','path':'BaseThemes/PersonalCareTheme.json','type':'BaseTheme'}]}]})
    pages=[]
    def field(t,c,kind='Column'):
        if kind=='Measure': assert c in measures and measures[c]==t,(t,c)
        else: assert c in [x['name'] for x in tables[t]['columns']],(t,c)
        return {'field':{kind:{'Expression':{'SourceRef':{'Entity':t}},'Property':c}},'queryRef':t+'.'+c,'nativeQueryRef':c}
    def M(n):return field(measures[n],n,'Measure')
    def C(t,c):return field(t,c)
    def page(title):
        id=uid(title); pages.append(id); root=definition/'pages'/id
        write(root/'page.json',{'$schema':REPORT+'definition/page/2.1.0/schema.json','name':id,'displayName':f'{mode.upper()} | {title}','displayOption':'FitToPage','height':720,'width':1280});return root
    def visual(root,title,typ,x,y,w,h,roles):
        id=uid(root.name+title); state={role:{'projections':fields} for role,fields in roles.items()}; z=len(list((root/'visuals').glob('*')))
        v={'$schema':REPORT+'definition/visualContainer/2.7.0/schema.json','name':id,'position':{'x':x,'y':y,'z':z,'height':h,'width':w,'tabOrder':z},'visual':{'visualType':typ,'query':{'queryState':state},'drillFilterOtherVisuals':True,'visualContainerObjects':{'title':[{'properties':{'show':{'expr':{'Literal':{'Value':'true'}}},'text':{'expr':{'Literal':{'Value':"'"+title.replace("'","''")+"'"}}}}}]}}}
        write(root/'visuals'/id/'visual.json',v)
    def cards(root,names,y=16):
        for i,n in enumerate(names): visual(root,n,'cardVisual',16+i*312,y,296,112,{'Data':[M(n)]})
    p=page('Executive overview'); cards(p,['Total Revenue','Total GP','Gross Margin','Total Units'])
    visual(p,'Category revenue and profit (USD)','lineChart',16,144,820,350,{'Category':[C('weekly','week')],'Y':[M('Total Revenue'),M('Total GP')]})
    visual(p,'Promoted row share','lineChart',852,144,412,350,{'Category':[C('weekly','week')],'Y':[M('Promo Share')]})
    visual(p,'Selected six-SKU cohort revenue','clusteredColumnChart',16,510,1248,194,{'Category':[C('tier_weekly','tier')],'Y':[M('Tier Revenue'),M('Tier GP')]})
    p=page('Elasticity and model evaluation')
    visual(p,'Segment elasticity matrix','pivotTable',16,16,600,320,{'Rows':[C('segment_elasticities','demand_tier')],'Columns':[C('segment_elasticities','price_tier')],'Values':[M('Segment Elasticity')]})
    visual(p,'Chronological holdout WAPE','clusteredColumnChart',632,16,632,320,{'Category':[C('model_metrics','model')],'Y':[M('Model WAPE')]})
    visual(p,'Clustered intervals and identification diagnostics','tableEx',16,352,1248,352,{'Values':[C('segment_elasticities',c) for c in ['demand_tier','price_tier','elasticity','low','high','p_value','rank_deficient']]})
    p=page('Promotion effectiveness'); cards(p,['Immediate Lift','Post Units','Net Incremental GP','Matched Events'])
    visual(p,'Retailer gross profit increment (USD)','waterfallChart',16,144,620,330,{'Category':[C('Waterfall Steps','Step')],'Y':[M('Waterfall Value')]})
    visual(p,'Choose segment','slicer',652,144,220,330,{'Values':[C('promotion_events','tier')]})
    visual(p,'Profit per discount subsidy (retailer proxy)','cardVisual',888,144,376,330,{'Data':[M('Retailer Profit per Subsidy')]})
    visual(p,'Matched events and bootstrap intervals','tableEx',16,490,1248,214,{'Values':[C('promotion_summary',c) for c in ['tier','events','lift','lift_low','lift_high','net_units','net_gp','net_gp_low','net_gp_high']]})
    p=page('Scenario simulator')
    for i,(title,t,c) in enumerate([('Select ONE product group','scenario_grid','brand'),('Select ONE price change','Price Change','Value'),('Select ONE discount','Discount','Value')]): visual(p,title,'slicer',16+i*420,16,404,160,{'Values':[C(t,c)]})
    cards(p,['Scenario Revenue','Scenario GP','Scenario Delta GP','Scenario Units'],192)
    visual(p,'Selected group volume change','cardVisual',16,320,610,164,{'Data':[M('Selected Delta Units')]})
    visual(p,'Other group volume change','cardVisual',642,320,622,164,{'Data':[M('Other Brand Delta Units')]})
    visual(p,'Conditional demand response (not causal)','lineChart',16,500,1248,204,{'Category':[C('depth_response','discount_depth')],'Y':[M('Predicted Units')]})
    write(definition/'pages/pages.json',{'$schema':REPORT+'definition/pagesMetadata/1.0.0/schema.json','pageOrder':pages,'activePageName':pages[0]})
    return dest/(NAME+'.pbip')

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--mode',choices=['demo','real'],required=True);a=p.parse_args();print(generate(a.mode))
