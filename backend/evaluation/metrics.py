import csv, json, hashlib
from datetime import datetime, timezone
from pathlib import Path
import numpy as np

def timestamp(): return datetime.now(timezone.utc).isoformat()
def statistics(values):
    a=np.asarray([v for v in values if v is not None], dtype=float)
    if not len(a): return dict(n=0,mean=None,median=None,std=None,p95=None,min=None,max=None)
    return dict(n=len(a),mean=float(a.mean()),median=float(np.median(a)),std=float(a.std(ddof=1)) if len(a)>1 else None,p95=float(np.percentile(a,95)),min=float(a.min()),max=float(a.max()))
def rate(n,d): return {'numerator':int(n),'denominator':int(d),'rate':n/d if d else None}
def classification(y,p,scores=None):
    from sklearn.metrics import confusion_matrix,roc_auc_score,average_precision_score
    tn,fp,fn,tp=map(int,confusion_matrix(y,p,labels=[0,1]).ravel())
    def div(a,b): return a/b if b else None
    precision=div(tp,tp+fp); recall=div(tp,tp+fn)
    result=dict(n=len(y),tp=tp,tn=tn,fp=fp,fn=fn,precision=precision,recall=recall,f1=div(2*tp,2*tp+fp+fn),accuracy=div(tp+tn,len(y)),specificity=div(tn,tn+fp),false_positive_rate=div(fp,fp+tn),false_negative_rate=div(fn,fn+tp),confusion_matrix=[[tn,fp],[fn,tp]])
    if scores is not None and len(set(y))==2: result.update(roc_auc=float(roc_auc_score(y,scores)),pr_auc_average_precision=float(average_precision_score(y,scores)))
    return result
def save_rows(output,name,rows):
    path=Path(output)/'raw';path.mkdir(parents=True,exist_ok=True)
    recorded=timestamp();rows=[{'recorded_at':recorded,'configuration_version':'8.2.1',**r} for r in rows]
    (path/f'{name}.json').write_text(json.dumps(rows,indent=2,allow_nan=False),encoding='utf-8')
    fields=list(dict.fromkeys(k for row in rows for k in row))
    with (path/f'{name}.csv').open('w',newline='',encoding='utf-8') as f:
        writer=csv.DictWriter(f,fieldnames=fields);writer.writeheader()
        for row in rows: writer.writerow({k:json.dumps(v) if isinstance(v,(list,dict)) else v for k,v in row.items()})
def write_json(path,data): Path(path).write_text(json.dumps(data,indent=2,allow_nan=False),encoding='utf-8')
def source_hashes(root):
    paths=[p for folder in ('backend','frontend/src') for p in (root/folder).rglob('*') if p.suffix in {'.py','.js','.json','.css'} and not any(x in p.parts for x in ('.venv','node_modules','__pycache__'))]
    paths+=list((root/'frontend').glob('*.mjs'))+[root/'requirements.txt',root/'frontend/package.json',root/'frontend/package-lock.json']
    return {str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
