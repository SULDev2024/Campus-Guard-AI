"""Read-only saved research artifacts. No benchmark execution in request handlers."""
import json,re
from pathlib import Path
from fastapi import APIRouter,HTTPException
from fastapi.responses import FileResponse
RESULTS=Path(__file__).resolve().parents[2]/'evaluation_results'
def load_summary(directory=RESULTS):
    p=Path(directory)/'summary.json'
    if not p.exists():return {'available':False,'message':'No saved evaluation results. Run python -m evaluation.run_all.'}
    try:
      data=json.loads(p.read_text(encoding='utf-8'))
      if data.get('configuration_version')!='8.2.1':raise ValueError('Unsupported result schema')
      return {'available':True,**data}
    except (OSError,ValueError):return {'available':False,'message':'Saved evaluation results are unavailable or invalid.'}
def router():
    r=APIRouter(prefix='/api/evaluation',tags=['read-only synthetic evaluation'])
    @r.get('/results')
    async def results():return load_summary()
    @r.get('/charts/{name}')
    async def chart(name:str):
      if not re.fullmatch(r'[a-z0-9_-]+\.(png|svg)',name):raise HTTPException(404,'Unknown chart')
      p=RESULTS/'charts'/name
      if not p.is_file():raise HTTPException(404,'Chart unavailable')
      return FileResponse(p,media_type='image/svg+xml' if name.endswith('.svg') else 'image/png')
    return r
