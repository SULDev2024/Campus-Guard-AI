import argparse,asyncio,json,subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter
from .config import EvaluationConfig,ROOT
from .metrics import write_json,timestamp,source_hashes
async def execute(args):
 config=EvaluationConfig(mode=args.mode,seeds=tuple(args.seeds or ([701] if args.mode=='quick' else [701,1701,2701])),repetitions=args.repetitions or (1 if args.mode=='quick' else 5),api_repetitions=5 if args.mode=='quick' else 20,normal_seconds=60 if args.mode=='quick' else 180)
 out=Path(config.output)
 for name in ('raw','tables','charts'):(out/name).mkdir(parents=True,exist_ok=True)
 previous=out/'summary.json';summary=json.loads(previous.read_text()) if args.category!='all' and previous.exists() else {}
 summary.update(configuration_version=config.version,evaluated_at=timestamp(),config=config.to_dict(),limitations=['Synthetic fictional building; modeled compliance does not establish real-world safety.','Single-machine loopback and headless software-rendered browser; no scalability claim.','Assistant held-out requests manually specified by implementer, not independent external annotators.'])
 write_json(out/'config.json',config.to_dict());write_json(out/'source_hashes.json',source_hashes(ROOT))
 for category in ('routing','detection','assistant','performance'):
  if args.category not in ('all',category):continue
  print('Running',category,flush=True);start=perf_counter()
  if category=='routing':
   from .routing_benchmark import run,dynamic_run
   summary['routing']=run(config);summary['dynamic']=await dynamic_run(config)
  elif category=='detection':
   from .detection_benchmark import run
   summary['detection']=await run(config)
  elif category=='assistant':
   from .assistant_benchmark import run
   summary['assistant']=await run(config)
  else:
   from .performance_benchmark import application,run
   with TemporaryDirectory(dir=out/'raw') as directory:
    with application(config,directory) as (base,web):
     summary['performance']=await run(config,base)
     from .visualization import generate
     summary['charts']=generate(out);write_json(previous,summary)
     print('Running actual browser measurement/dashboard checks',flush=True)
     result=await asyncio.to_thread(subprocess.run,['node','verify-stage8-2.mjs',web,base],cwd=ROOT/'frontend',capture_output=True,text=True)
     (out/'raw/browser.log').write_text(result.stdout+'\n'+result.stderr,encoding='utf-8')
     if result.returncode:raise RuntimeError('Browser verification failed: '+result.stdout+result.stderr)
     summary['frontend']=json.loads((out/'raw/browser_results.json').read_text())
  summary.setdefault('benchmark_wall_seconds',{})[category]=perf_counter()-start
  summary.setdefault('category_configs',{})[category]=config.to_dict()
  write_json(previous,summary)
  print('Completed',category,round(perf_counter()-start,2),'s',flush=True)
 from .visualization import generate
 summary['charts']=generate(out);summary['completed_at']=timestamp();write_json(previous,summary)
 write_json(out/'tables/comparative_tables.json',{k:v for k,v in summary.items() if k in ('routing','dynamic','detection','assistant','performance','frontend')})
 write_json(out/'source_hashes.json',source_hashes(ROOT))
 from .reporting import generate as generate_reports
 generate_reports(out)
 print('Saved',previous,flush=True)
def main():
 p=argparse.ArgumentParser();p.add_argument('--mode',choices=['quick','full'],default='full');p.add_argument('--category',choices=['all','routing','detection','assistant','performance'],default='all');p.add_argument('--seeds',type=int,nargs='+');p.add_argument('--repetitions',type=int);args=p.parse_args()
 if args.repetitions is not None and not 1<=args.repetitions<=50:p.error('repetitions must be 1..50')
 if args.seeds and (len(args.seeds)>10 or len(args.seeds)!=len(set(args.seeds)) or any(x<0 or x>10000000 or x in {41,42,43} for x in args.seeds)):p.error('Use at most ten distinct nonnegative seeds <=10000000, excluding training-overlap seeds 41/42/43')
 asyncio.run(execute(args))
if __name__=='__main__':main()
