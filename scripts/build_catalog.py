#!/usr/bin/env python3
"""Generate a plugin catalog using literal AST metadata; plugin source is never executed."""
import ast, datetime as dt, json, re, subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]; PLUGINS=ROOT/'plugin'; OUT=ROOT/'data/catalog.json'

def git(*args): return subprocess.check_output(['git',*args],cwd=ROOT,text=True,stderr=subprocess.DEVNULL).strip()
COMMIT_INFO={}
def commit_info(sha):
 if sha not in COMMIT_INFO:
  try: date,message=git('show','-s','--format=%cI%n%s',sha).split('\n',1)
  except subprocess.CalledProcessError: date,message='',''
  COMMIT_INFO[sha]=(date,message)
 return COMMIT_INFO[sha]
def parse(src):
 try: tree=ast.parse(src)
 except (SyntaxError,ValueError): return {}
 out={}
 for node in tree.body:
  targets=node.targets if isinstance(node,ast.Assign) else [node.target] if isinstance(node,ast.AnnAssign) else []
  if not targets or node.value is None: continue
  for t in targets:
   if isinstance(t,ast.Name) and t.id.startswith('__') and t.id.endswith('__'):
    try: v=ast.literal_eval(node.value)
    except (ValueError,TypeError,SyntaxError,MemoryError,RecursionError): continue
    if isinstance(v,(str,int,float,bool,list,tuple,dict,type(None))): out[t.id]=v
 return out
def txt(v): return '' if v is None else json.dumps(v,ensure_ascii=False) if isinstance(v,(list,tuple,dict)) else str(v).strip()
def truthy(v): return v is True or (isinstance(v,(int,float)) and v==1) or (isinstance(v,str) and v.strip().lower() in {'true','1','yes','deprecated','outdated','obsolete','устаревший','устарел'})
def sem(v):
 m=re.match(r'^(\d+(?:\.\d+)*)(?:[-+.]?(alpha|beta|rc|pre|dev)[-. ]?(\d*)?)?',str(v).lstrip('vV'),re.I)
 if not m:return ((),0,0,str(v).lower())
 return (tuple(map(int,m.group(1).split('.'))),{'dev':0,'alpha':1,'beta':2,'pre':3,'rc':4,'':5}.get((m.group(2) or '').lower(),0),int(m.group(3) or 0),str(v).lower())
def snap(path,sha,current=False):
 try: src=(ROOT/path).read_text(encoding='utf-8') if current else git('show',f'{sha}:{path}')
 except (OSError,subprocess.CalledProcessError,UnicodeDecodeError):return None
 m=parse(src); pid=txt(m.get('__id__')); ver=txt(m.get('__version__'))
 if not pid or not ver:return None
 date,message=commit_info(sha)
 cats=m.get('__category__'); cats=cats if isinstance(cats,(list,tuple)) else [cats]
 notes=next((txt(m[k]) for k in ('__changelog__','__changes__','__change_log__','__release_notes__','__notes__') if txt(m.get(k))), '')
 minimum=txt(m.get('__min_version__'))
 if not minimum:
  requirement=txt(m.get('__app_version__'))
  match=re.match(r'^>=\s*(\d+(?:\.\d+)*)',requirement)
  minimum=match.group(1) if match else ''
 return {'id':pid,'name':txt(m.get('__name__')) or pid,'description':txt(m.get('__description__')),'version':ver,'author':txt(m.get('__author__')),'min_version':minimum,'max_version':txt(m.get('__max_version__')),'deprecated':truthy(m.get('__deprecated__')) or truthy(m.get('__status__')),'experimental':truthy(m.get('__experimental__')),'categories':list(dict.fromkeys(txt(c) for c in cats if txt(c))) or ['Other'],'icon':txt(m.get('__icon__')),'metadata':{k:v for k,v in m.items() if k not in {'__id__','__name__','__description__','__version__','__author__','__min_version__','__category__','__icon__'}},'path':path,'filename':Path(path).name,'date':date,'message':notes or message,'size':len(src.encode()),'current':current,'_sha':sha}
def main():
 PLUGINS.mkdir(exist_ok=True); OUT.parent.mkdir(exist_ok=True); head=git('rev-parse','HEAD'); paths=sorted(p.relative_to(ROOT).as_posix() for p in PLUGINS.rglob('*.plugin') if p.is_file()); commits={}; invalid=[]; groups={}; valid_paths=set()
 for path in paths:
  try: commits[path]=git('log','--follow','--format=%H','--',path).splitlines()
  except subprocess.CalledProcessError:commits[path]=[]
  try: file_commit=git('log','-1','--format=%H','--',path)
  except subprocess.CalledProcessError: file_commit=head
  item=snap(path,file_commit or head,True)
  if item:groups.setdefault(item['id'],[]).append(item);valid_paths.add(path)
  else:invalid.append({'path':path,'reason':'Missing/non-literal __id__ or __version__, or invalid Python syntax.'})
 for path,shas in commits.items():
  if path not in valid_paths: continue
  for sha in shas:
   item=snap(path,sha)
   if item:groups.setdefault(item['id'],[]).append(item)
 result=[]
 for pid,items in groups.items():
  uniq={}
  for x in items:
   old=uniq.get(x['version'])
   if old is None or x['current'] or (not old['current'] and x['date']>old['date']):uniq[x['version']]=x
  versions=sorted(uniq.values(),key=lambda x:sem(x['version']),reverse=True); current=next((x for x in versions if x['current']),None)
  if current:
   history=[]
   for old in versions:
    if old is current or sem(old['version']) >= sem(current['version']): continue
    safe_id=re.sub(r'[^A-Za-z0-9._-]+','_',pid).strip('._') or 'plugin'
    safe_ver=re.sub(r'[^A-Za-z0-9._-]+','_',old['version']).strip('._') or 'version'
    archive=f'history/{safe_id}/{safe_ver}.plugin'
    try: source=git('show',f"{old['_sha']}:{old['path']}")
    except subprocess.CalledProcessError: continue
    target=ROOT/archive; target.parent.mkdir(parents=True,exist_ok=True); target.write_text(source,encoding='utf-8')
    history.append({**{k:v for k,v in old.items() if k!='_sha'},'path':archive,'filename':f'{safe_id}-{safe_ver}.plugin'})
   result.append({**{k:v for k,v in current.items() if k!='_sha'},'added_date':min((x['date'] for x in items if x['date']),default=current['date']),'history':history,'version_count':1+len(history)})
 result.sort(key=lambda x:x['name'].casefold())
 data={'schema':1,'generated_at':dt.datetime.now(dt.timezone.utc).isoformat(),'plugins':result,'invalid':invalid}
 OUT.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8'); print(f'Generated {len(result)} plugins, {sum(x["version_count"] for x in result)} versions, {len(invalid)} invalid files')
if __name__=='__main__':main()

