"""One-command analytics build: source acquisition, tests, analysis, PBIP and QA."""
import argparse, json, subprocess, sys
from pathlib import Path
from src.acquire import acquire, PAGE
from src.powerbi import generate
from src.qa import validate_outputs
ROOT=Path(__file__).resolve().parent

def main():
    parser=argparse.ArgumentParser(); parser.add_argument('--mode',choices=['real','demo'],required=True); parser.add_argument('--accept-academic-terms',action='store_true'); args=parser.parse_args()
    if args.mode=='real':
        if not args.accept_academic_terms: parser.error(f'Review the academic-use terms at {PAGE}; rerun with --accept-academic-terms if you agree.')
        acquire()
    subprocess.run([sys.executable,'-m','pytest','-q'],cwd=ROOT,check=True)
    subprocess.run([sys.executable,'run.py','--mode',args.mode,'--shap'],cwd=ROOT,check=True)
    project=generate(args.mode)
    out=ROOT/'outputs'/args.mode
    qa=validate_outputs(out)
    (out/'validation.json').write_text(json.dumps(qa,indent=2),encoding='utf8')
    print('\nBUILD COMPLETE — Python and structural validation passed')
    print('HTML dashboard:',out/'dashboard.html');print('Power BI project (open and verify in Desktop):',project)
    print('Review:',out/'findings.md',out/'audit.json',out/'validation.json',sep='\n')
    if args.mode=='demo':print('DEMO is synthetic, not market evidence.')

if __name__=='__main__': main()
