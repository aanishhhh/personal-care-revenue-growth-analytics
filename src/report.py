"""Self-contained offline browser dashboard, no external JavaScript libraries."""
import json
import pandas as pd

def dashboard(out,mode,frames,audit):
    payload={k:json.loads(v.to_json(orient='records')) for k,v in frames.items() if k in ['weekly','tier_weekly','segment_elasticities','elasticities','model_metrics','promotion_summary','scenario_baseline','scenario_grid','depth_response']}
    payload['audit']=audit; payload['mode']=mode
    template=(__import__('pathlib').Path(__file__).resolve().parents[1]/'dashboard'/'dashboard_template.html').read_text()
    (out/'dashboard.html').write_text(template.replace('__PAYLOAD__',json.dumps(payload).replace('<','\\u003c')),encoding='utf8')
