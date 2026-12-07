"""Download official shampoo scanner files after explicit terms acknowledgement."""
import argparse
import csv
import shutil
import tempfile
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PAGE = 'https://www.chicagobooth.edu/research/kilts/research-data/dominicks'
BASE = 'https://www.chicagobooth.edu/research/kilts/research-data/-/media/enterprise/centers/kilts/datasets/dominicks-dataset/'
SOURCES = {'upcsha.csv': BASE+'upc_csv-files/upcsha.csv', 'wsha.csv': BASE+'movement_csv-files/wsha.zip'}
REQUIRED = {'upcsha.csv': {'UPC','DESCRIP','SIZE'}, 'wsha.csv': {'UPC','STORE','WEEK','MOVE','PRICE','PROFIT','SALE','OK'}}

def validate(path, name):
    with path.open(encoding='utf-8-sig', errors='replace', newline='') as f:
        columns = {x.strip().upper() for x in next(csv.reader(f), [])}
    missing = REQUIRED[name] - columns
    if missing or (name == 'wsha.csv' and not {'QU','QTY'} & columns):
        raise ValueError(f'{path.name}: unexpected CSV header; missing {missing}; observed {sorted(columns)}. Download from {PAGE}')

def acquire(raw=ROOT/'data/raw'):
    raw.mkdir(parents=True, exist_ok=True)
    for name,url in SOURCES.items():
        dest=raw/name
        if dest.exists():
            validate(dest,name); print(f'Using existing {dest}'); continue
        with tempfile.TemporaryDirectory(dir=raw) as td:
            tmp=Path(td); download=tmp/'download'; extracted=tmp/name
            req=urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0 (academic scanner data project)'})
            print(f'Downloading {name} from Chicago Booth',flush=True)
            try:
                with urllib.request.urlopen(req, timeout=90) as response, download.open('wb') as f:
                    shutil.copyfileobj(response,f)
                if zipfile.is_zipfile(download):
                    with zipfile.ZipFile(download) as z:
                        matches=[n for n in z.namelist() if Path(n).name.lower()==name]
                        if len(matches)!=1: raise ValueError(f'Expected one {name} in archive')
                        with z.open(matches[0]) as f, extracted.open('wb') as out: shutil.copyfileobj(f,out)
                else: download.replace(extracted)
                validate(extracted,name); extracted.replace(dest)
            except Exception as exc:
                raise RuntimeError(f'Cannot acquire {name}: {exc}\nManually download from {PAGE}, extract and place both CSV files in {raw}; rerun.') from exc
    print('Official files present and headers validated.')

if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--accept-academic-terms', action='store_true'); a=p.parse_args()
    if not a.accept_academic_terms: p.error(f'Review provider terms at {PAGE} then use --accept-academic-terms if you agree.')
    acquire()
