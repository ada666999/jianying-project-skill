"""读写用户在剪映里存过的加密工程（包一层 jianying-draft-kit）。用本目录 .venv/bin/python 跑。
  jyhelp.py dump 工程名 输出.json      解开成明文（只读）
  jyhelp.py register 工程名            登记进剪映首页（剪映必须先退出）
  jyhelp.py wait-register 工程名       后台等剪映退出后自动登记
  jyhelp.py wait-rename 旧名 新名 …    后台等剪映退出后改名（文件夹、首页、里面的素材路径一起换），可给多对
  jyhelp.py wait-unlist 工程名 …       后台等剪映退出后，把文件夹已经不在的工程从首页清掉（按路径认，不按 id）
代码里用：from jyhelp import open_draft, save"""
import sys,os,json,time,copy,shutil,subprocess; sys.dont_write_bytecode=True
H=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,H+'/src/jianying-draft-kit'); os.environ.setdefault('JY_BACKUP_DIR',H+'/备份')
from pathlib import Path; from lib.draft_io import Draft,read_shared,_read_json
P=Path(os.environ.get('JY_DRAFTS') or Path.home()/'Movies/JianyingPro Drafts'); ROOT=Path(os.environ.get('JY_ROOT') or Path.home()/'Movies/JianyingPro/User Data/Projects/com.lveditor.draft/root_meta_info.json')
def running(): return subprocess.run(['pgrep','-f','^/Applications/VideoFusion-macOS.app/Contents/MacOS/VideoFusion-macOS'],capture_output=True).returncode==0
def open_draft(name): return Draft(P/name)
def save(d):
    """写回。剪映存盘时 draft_content.json 和 template-2.tmp 各两份内容一致，工具只更新前者，这里补齐"""
    bak=d.save(); b=read_shared(d.source)
    for f in (d.root/'template-2.tmp',d.source.parent/'template-2.tmp'):
        if f.is_file(): shutil.copy2(f,Path(bak)/(f.parent.name+'_'+f.name)); f.write_bytes(b)
    return bak
def register(name):
    if running(): raise SystemExit('剪映开着，先退出')
    f=P/name; m=_read_json(read_shared(f/'draft_meta_info.json')); d=open_draft(name); shutil.copy(ROOT,str(ROOT)+'.bak'); j=json.load(open(ROOT)); a=j['all_draft_store']; now=int(time.time()*1e6)
    e=copy.deepcopy(a[0]); e.update(draft_cover=str(f/'draft_cover.jpg') if (f/'draft_cover.jpg').is_file() else '',draft_fold_path=str(f),draft_id=m['draft_id'],draft_json_file=str(f/'draft_content.json'),draft_name=name,draft_timeline_materials_size=0,tm_draft_create=now,tm_draft_modified=now,tm_duration=d.duration)
    a[:]=[x for x in a if x.get('draft_name')!=name]; a.insert(0,e); t=str(ROOT)+'.tmp'; json.dump(j,open(t,'w'),ensure_ascii=False); os.replace(t,ROOT); print('已登记',name,flush=True)
def rename(old,new):
    """旧名 → 新名。先全部算好再动手；中途出错就退回"""
    from lib.jy_project import dump_json; from lib.draft_io import _is_encrypted_bytes,backup_folder
    a,b=P/old,P/new; assert a.is_dir() and not b.exists(),(old,new); locks=[x for x in (a,*(a/'Timelines').glob('*')) if (x/'.locked').exists()]
    if running() or locks: raise SystemExit(f'剪映开着或工程有锁，没改：{old}')
    out={}
    for f in [*a.glob('*'),*(a/'Timelines').rglob('*')]:
        if not f.is_file() or not (f.name.startswith(('draft_content.json','template','draft_meta_info.json','draft_info.json','attachment')) or f.suffix=='.json'): continue
        raw=read_shared(f)
        try: o=_read_json(raw)
        except Exception: continue
        t=json.dumps(o,ensure_ascii=False); u=t.replace(str(a)+'/',str(b)+'/').replace(json.dumps(str(a),ensure_ascii=False),json.dumps(str(b),ensure_ascii=False)); u=json.loads(u)
        if f.name=='draft_meta_info.json' and isinstance(u,dict): u.update(draft_name=new,draft_fold_path=str(b))
        if u!=o: out[f]=(raw,dump_json(u,_is_encrypted_bytes(raw)))
    bak=backup_folder(a,os.environ['JY_BACKUP_DIR']); shutil.copy(ROOT,bak/'root_meta_info.json')
    for f,(raw,_) in out.items(): t=bak/f.relative_to(a); t.parent.mkdir(parents=True,exist_ok=True); t.write_bytes(raw)
    try:
        for f,(_,new_raw) in out.items(): f.write_bytes(new_raw)
        os.rename(a,b)
    except BaseException:
        r=b if b.exists() else a
        for f,(raw,_) in out.items(): (r/f.relative_to(a)).write_bytes(raw)
        if r==b: os.rename(b,a)
        raise
    j=json.load(open(ROOT)); n=0
    for x in j['all_draft_store']:
        if x.get('draft_fold_path')==str(a):
            n+=1; x['draft_name']=new
            for k,v in x.items():
                if isinstance(v,str) and v.startswith(str(a)): x[k]=str(b)+v[len(str(a)):]
    t=str(ROOT)+'.tmp'; json.dump(j,open(t,'w'),ensure_ascii=False); os.replace(t,ROOT); print('已改名',old,'→',new,'首页',n,'条，改写文件',len(out),flush=True)
if __name__=='__main__':
    c,n=sys.argv[1:3]
    if c=='dump': json.dump(open_draft(n).data,open(sys.argv[3],'w'),ensure_ascii=False,indent=1)
    elif c=='register': register(n)
    elif c=='wait-register':
        while running(): time.sleep(1)
        time.sleep(1.5); register(n)
    elif c=='wait-rename':
        L=sys.argv[2:]; assert len(L)%2==0
        while True:
            while running(): time.sleep(1)
            time.sleep(1.5)
            if not running(): break
        for o,w in zip(L[::2],L[1::2]):
            try: rename(o,w)
            except BaseException as e: print('没改成',o,repr(e),flush=True)
    elif c=='wait-unlist':
        while True:
            while running(): time.sleep(1)
            time.sleep(1.5)
            if not running(): break
        gone={str(P/x) for x in sys.argv[2:] if not (P/x).exists()}; shutil.copy(ROOT,str(ROOT)+'.bak'); j=json.load(open(ROOT)); a=j['all_draft_store']; k=len(a)
        a[:]=[x for x in a if x.get('draft_fold_path') not in gone]; t=str(ROOT)+'.tmp'; json.dump(j,open(t,'w'),ensure_ascii=False); os.replace(t,ROOT); print('首页清掉',k-len(a),'条，还剩',len(a),flush=True)
