import csv,gzip,hashlib,json,pathlib
ROOT=pathlib.Path(__file__).resolve().parents[1]
CONFIG=json.loads((ROOT/'app_config.json').read_text())
REPO=pathlib.Path(CONFIG['repo']);RUNS=pathlib.Path(CONFIG['runs']);REVIEW=pathlib.Path(CONFIG['review'])
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):
    opener=gzip.open if p.suffix=='.gz' else open
    with opener(p,'rt',encoding='utf-8-sig') as f:
        if '.csv' in p.name:return [{k:scalar(v) for k,v in r.items()} for r in csv.DictReader(f)]
        if '.jsonl' in p.name:return [json.loads(x) for x in f if x.strip()]
        return json.load(f)
def scalar(v):
    if v=='':return None
    if v in ('True','False'):return v=='True'
    try:return float(v)
    except (ValueError,TypeError):return v
def write(p,obj):
    p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(obj,separators=(',',':'),allow_nan=False),encoding='utf8')
def source(p):return dict(path=str(p),sha256=sha(p),bytes=p.stat().st_size)
