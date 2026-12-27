#!/usr/bin/env python3
"""剪映工程统一入口：新建 → 用户在剪映里手动改 → 看改了什么 → 在用户的版本上接着改。
使用 jianying-editor 的空白模板和配音脚本，剪辑操作由 jianying-draft-kit 执行。

  jy.py list [关键字]                         工程列表（新的在前）
  jy.py new 工程名 [--size 1080x1920] [--fps 30] [--ops 操作.json]
  jy.py diff 工程名 [--base 工程名|备份文件] [--json]   用户在剪映里改了什么
  jy.py edit 工程名 --ops 操作.json [--to 新名] [--dry-run] [--in-place]   默认另存下一版再改
  jy.py tts "文案" 输出目录 [--voice 音色] [--speed 1.0] [--start 秒] [--no-sub]   逐句配音，并写好可直接用的 操作.json
  jy.py view|inspect|preview 工程名 …          看结构 / 查片段 / 后台渲染画面（参数同 jianying.py）
  jy.py api [函数名] | resources 类型 …        查能用的操作 / 本机已缓存的特效资源
  jy.py register 工程名                        登记到剪映首页（剪映开着就等它退出后自动登记）
"""
import sys, os
HERE = os.path.dirname(os.path.realpath(__file__)); TOOLS = os.path.dirname(HERE)
KIT = os.path.join(TOOLS, 'jianying-draft-kit_剪映工程读写'); EDITOR = os.path.join(TOOLS, 'jianying-editor')
PY = os.path.join(KIT, '.venv/bin/python')
if os.path.realpath(sys.prefix) != os.path.realpath(os.path.join(KIT, '.venv')):
    if not os.path.exists(PY): sys.exit('找不到 ' + PY)
    os.execv(PY, [PY, '-B', os.path.realpath(__file__)] + sys.argv[1:])
sys.dont_write_bytecode = True
sys.path.insert(0, KIT)
import argparse, difflib, gzip, json, re, shutil, subprocess, time, uuid
from pathlib import Path
import jyhelp                                             # 顺带把 draft-kit 的 lib 放进导入路径
from jyhelp import P, running
from lib.draft_io import Draft, read_shared, _read_json, _is_encrypted_bytes
from lib.jy_project import clone_project, dump_json, is_open
from lib.batch import execute

if os.environ.get('JY_ROOT'): running = jyhelp.running = lambda: False   # 测试用的假首页列表，跟真剪映开没开无关
SNAP = Path(os.environ.get('JY_SNAP') or os.path.join(HERE, '快照'))
KITCLI = os.path.join(KIT, 'src/jianying-draft-kit/jianying.py')
TIME_KEYS = {'start', 'duration', 'src_start', 'src_dur', 'fade_in', 'fade_out', 'delta', 'trim_in', 'trim_out', 'offset', 'offset_us', 'time_us'}


def die(msg): sys.exit('✗ ' + msg)


def proj(name):
    p = Path(name) if os.path.isabs(name) else P / name
    if (p / 'draft_meta_info.json').is_file(): return p
    near = [x.name for x in P.iterdir() if x.is_dir() and name in x.name] or difflib.get_close_matches(name, [x.name for x in P.iterdir()], 5, 0.4)
    die(f'没有叫「{name}」的工程。' + ('相近的：' + '、'.join(near[:6]) if near else ''))


def meta_of(p): return _read_json(read_shared(p / 'draft_meta_info.json'))


def load_ops(path):
    """操作数组。时间可以写成 "2.5s"，这里统一换成微秒"""
    ops = json.loads(sys.stdin.read() if path == '-' else Path(path).read_text('utf-8'))
    ops = ops.get('ops') if isinstance(ops, dict) else ops
    if not isinstance(ops, list) or not ops: die('操作文件应该是非空数组')
    def conv(o):
        for k, v in list(o.items()):
            if isinstance(v, dict): conv(v)
            elif k in TIME_KEYS and isinstance(v, str) and re.fullmatch(r'-?\d+(\.\d+)?s', v): o[k] = round(float(v[:-1]) * 1e6)
    for o in ops: conv(o)
    return ops


def apply(p, ops):
    r = execute(str(p), ops, backup_dir=os.environ.get('JY_BACKUP_DIR'))
    # 剪映给内容文件留了同内容的 template-2.tmp，不一起换，下次打开可能读回旧的
    d = Draft(p); raw = read_shared(d.source)
    for f in {d.root / 'template-2.tmp', d.source.parent / 'template-2.tmp'}:
        if not f.is_file(): continue
        try: same_kind = isinstance(_read_json(read_shared(f)).get('tracks'), list)
        except Exception: same_kind = False
        if same_kind: f.write_bytes(raw)
    return r


# ---------- 快照：记住交给用户时的样子，之后才能说清用户动了哪里 ----------
def snap_dir(p):
    i = meta_of(p)['draft_id']                            # 旧流程建的工程全是模板里这个号，只能再加名字区分
    return SNAP / (i + '_' + p.name if i.startswith('BC69C7CD-7C5E') else i)


def snapshot(p):
    s = snap_dir(p); s.mkdir(parents=True, exist_ok=True)
    f = s / (time.strftime('%Y%m%d-%H%M%S') + f'-{time.time_ns() % 10**6:06d}.json.gz')
    f.write_bytes(gzip.compress(json.dumps({'name': p.name, 'data': Draft(p).data}, ensure_ascii=False).encode(), 6))
    for old in sorted(s.glob('*.gz'))[:-10]: old.unlink()


def base_for(p, arg=None):
    if arg:
        f = Path(arg)
        if f.is_file(): return _read_json(read_shared(f)), f'文件 {f.name}'
        b = proj(arg); return Draft(b).data, f'工程「{b.name}」'
    s = sorted(snap_dir(p).glob('*.gz'))
    if s:
        j = json.loads(gzip.decompress(s[-1].read_bytes())); return j['data'], '我上次交给你的版本（' + s[-1].name[:13] + '）'
    for f in sorted((p / '.backup').glob('*.bak')):       # 不是我经手的工程：退而用剪映自己最早的备份
        try: d = _read_json(read_shared(f))
        except Exception: continue
        if d.get('tracks'): return d, f'剪映最早的自动备份（{f.name[:14]}）'
    return None, None


# ---------- 对比 ----------
KIND = {'video': '画面', 'audio': '声音', 'text': '文字', 'sticker': '贴纸', 'filter': '滤镜', 'effect': '特效', 'adjust': '调节', 'mixed': '混排'}
SKIP = {'speeds', 'placeholder_infos', 'placeholders', 'sound_channel_mappings', 'vocal_separations', 'material_colors', 'loudnesses', 'beats', 'canvases', 'videos', 'audios', 'texts', 'time_marks', 'drafts'}
CAT = {'transitions': '转场', 'material_animations': '动画', 'video_effects': '特效', 'audio_fades': '淡入淡出', 'audio_effects': '音效处理', 'effects': '效果', 'common_mask': '蒙版', 'masks': '蒙版', 'hsl': 'HSL', 'chromas': '抠色'}
sec = lambda us: f'{(us or 0) / 1e6:.2f}s'


def describe(data):
    """把一条时间线摊平成 {片段id: 好比较的字段}"""
    index = {m['id']: (c, m) for c, l in data['materials'].items() if isinstance(l, list) for m in l if isinstance(m, dict) and m.get('id')}
    out = {}
    for ti, t in enumerate(data.get('tracks') or []):
        for s in t.get('segments') or []:
            cat, m = index.get(s.get('material_id'), ('', {})); tr = s.get('target_timerange') or {}; sr = s.get('source_timerange') or {}
            text = style = None
            if cat == 'texts':
                try:
                    c = json.loads(m.get('content') or '{}'); text = c.get('text')
                    style = [[x.get('size'), (((x.get('fill') or {}).get('content') or {}).get('solid') or {}).get('color'), os.path.basename((x.get('font') or {}).get('path') or '')] for x in c.get('styles') or []]
                except ValueError: text = m.get('content')
            clip = s.get('clip') or {}; sc = clip.get('scale') or {}; tf = clip.get('transform') or {}
            fx = []
            for mid in s.get('extra_material_refs') or []:
                c, x = index.get(mid, ('', {}))
                if not c or c in SKIP: continue
                if c == 'material_animations':
                    if x.get('animations'): fx.append('动画:' + '+'.join(f"{a.get('name')}({sec(a.get('duration'))})" for a in x['animations']))
                elif c == 'audio_fades': fx.append(f"淡入{sec(x.get('fade_in_duration'))}/淡出{sec(x.get('fade_out_duration'))}")
                else: fx.append(CAT.get(c, c) + ':' + str(x.get('name') or x.get('type') or '') + (f"({sec(x['duration'])})" if c == 'transitions' else '') + (f" {x['value']:.2f}" if isinstance(x.get('value'), (int, float)) else ''))
            path = str(m.get('path') or '')
            out[s['id']] = dict(id=s['id'], track=t.get('id'), ti=ti, kind=t.get('type'), start=tr.get('start', 0), dur=tr.get('duration', 0), src=sr.get('start', 0) or 0,
                file=os.path.basename(path), text=text, style=style, name=m.get('name') or m.get('material_name') or '', speed=round(s.get('speed') or 1, 3),
                vol=round(s.get('volume', 1) if s.get('volume') is not None else 1, 3), scale=(round(sc.get('x', 1), 3), round(sc.get('y', 1), 3)), pos=(round(tf.get('x', 0), 4), round(tf.get('y', 0), 4)),
                rot=round(clip.get('rotation') or 0, 2), alpha=round(clip.get('alpha', 1), 3), visible=s.get('visible', True), kf=sum(len(k.get('keyframe_list') or []) for k in s.get('common_keyframes') or []), fx=sorted(fx))
    return out


def looks(x):
    hexc = lambda c: '#' + ''.join(f'{round(v * 255):02X}' for v in c[:3]) if c else '默认色'
    return '、'.join(sorted({f"{(s[0] or 0):g}号 {hexc(s[1])}" + (f' {s[2]}' if s[2] else '') for s in x['style'] or []}))


def label(x):
    what = f'「{x["text"][:24]}」' if x['text'] else (x['file'] or x['name'] or '片段')
    return f"{KIND.get(x['kind'], x['kind'])} {what} @{sec(x['start'])}"


def compare(old, new):
    a, b = describe(old), describe(new); fps = new.get('fps') or 30; tol = 1e6 / fps * 0.6
    near = lambda x, y: abs((x or 0) - (y or 0)) <= tol
    res = {'整体': [], '删掉': [], '新加': [], '修改': [], '平移': []}
    ca, cb = old.get('canvas_config') or {}, new.get('canvas_config') or {}
    if (ca.get('width'), ca.get('height')) != (cb.get('width'), cb.get('height')): res['整体'].append(f"画布 {ca.get('width')}×{ca.get('height')} → {cb.get('width')}×{cb.get('height')}")
    if (old.get('fps') or 30) != fps: res['整体'].append(f"帧率 {old.get('fps')} → {fps}")
    if not near(old.get('duration'), new.get('duration')): res['整体'].append(f"总长 {sec(old.get('duration'))} → {sec(new.get('duration'))}")
    st = lambda d: {t['id']: t for t in d.get('tracks') or [] if t.get('segments')}
    for i, t in st(new).items():
        o = st(old).get(i)
        if o and (o.get('attribute') or 0) != (t.get('attribute') or 0): res['整体'].append(f"{KIND.get(t['type'], t['type'])}轨的静音/隐藏/锁定状态变了（{o.get('attribute') or 0} → {t.get('attribute') or 0}）")
    for i in a.keys() - b.keys(): res['删掉'].append(dict(id=i, at=a[i]['start'], text=f"{label(a[i])}，长 {sec(a[i]['dur'])}"))
    moved = []
    for i, y in b.items():
        x = a.get(i)
        if not x:
            cut = next((o for o in a.values() if y['file'] and o['file'] == y['file'] and o['src'] < y['src'] < o['src'] + o['dur'] * o['speed'] + tol), None)
            res['新加'].append(dict(id=i, at=y['start'], text=f"{label(y)}，长 {sec(y['dur'])}" + (f"（像是从 {sec(cut['start'])} 那段切出来的）" if cut else ''))); continue
        c = []
        if x['text'] != y['text']: c.append(f"文字「{x['text']}」→「{y['text']}」")
        if looks(x) != looks(y): c.append(f"文字样式 {looks(x)} → {looks(y)}")
        if x['file'] != y['file']: c.append(f"素材 {x['file']} → {y['file']}")
        if not near(x['dur'], y['dur']): c.append(f"时长 {sec(x['dur'])} → {sec(y['dur'])}")
        if y['file'] and not near(x['src'], y['src']): c.append(f"素材入点 {sec(x['src'])} → {sec(y['src'])}")
        if x['speed'] != y['speed']: c.append(f"速度 {x['speed']}× → {y['speed']}×")
        if abs(x['vol'] - y['vol']) > .005: c.append(f"音量 {x['vol']:.0%} → {y['vol']:.0%}")
        if max(abs(p - q) for p, q in zip(x['scale'], y['scale'])) > .002: c.append(f"缩放 {x['scale'][0]:.0%} → {y['scale'][0]:.0%}")
        if max(abs(p - q) for p, q in zip(x['pos'], y['pos'])) > .001: c.append(f"位置 {x['pos']} → {y['pos']}")
        if x['rot'] != y['rot']: c.append(f"旋转 {x['rot']}° → {y['rot']}°")
        if x['alpha'] != y['alpha']: c.append(f"不透明度 {x['alpha']:.0%} → {y['alpha']:.0%}")
        if x['visible'] != y['visible']: c.append('停用了' if not y['visible'] else '重新启用')
        if x['kf'] != y['kf']: c.append(f"关键帧 {x['kf']} 个 → {y['kf']} 个")
        if x['fx'] != y['fx']:
            gone, add = [f for f in x['fx'] if f not in y['fx']], [f for f in y['fx'] if f not in x['fx']]
            c += ['去掉 ' + f for f in gone] + ['加了 ' + f for f in add]
        if x['track'] != y['track']: c.append('换了轨道')
        d = y['start'] - x['start']
        if c: res['修改'].append(dict(id=i, at=y['start'], text=f'{label(y)}：' + '；'.join(c) + ('' if near(d, 0) else f'；起点 {sec(x["start"])} → {sec(y["start"])}')))
        elif not near(d, 0): moved.append((round(d / 1e6 * fps), y, x))
    for k in sorted({m[0] for m in moved}):               # 位移相同的多半是前面剪短后整体跟着走，合成一条
        g = [m for m in moved if m[0] == k]; way = '后移' if k > 0 else '前移'
        if len(g) > 2: res['平移'].append(dict(ids=[m[1]['id'] for m in g], at=min(m[1]['start'] for m in g), text=f"{len(g)} 段整体{way} {abs(k) / fps:.2f}s（现在从 {sec(min(m[1]['start'] for m in g))} 起）"))
        else: res['平移'] += [dict(ids=[y['id']], at=y['start'], text=f"{label(y)}：从 {sec(x['start'])} {way}过来") for _, y, x in g]
    for k in ('删掉', '新加', '修改', '平移'): res[k].sort(key=lambda z: z['at'])
    return res


# ---------- 版本名、登记 ----------
def next_name(name):
    m = re.fullmatch(r'(.*?)(?:_v(\d+))?(_最新)?', name); stem, n, latest = m[1], int(m[2] or 1), m[3] or ''
    while True:
        n += 1
        if not any((P / f'{stem}_v{n}{x}').exists() for x in ('', '_最新')): return f'{stem}_v{n}{latest}'


def finish(names, renames=()):
    """登记首页、改旧版名字，都要剪映退出后才能做，否则它退出时会用自己的列表盖掉"""
    job = json.dumps([list(names), [list(r) for r in renames]], ensure_ascii=False)
    if not running(): settle(job); return
    SNAP.mkdir(parents=True, exist_ok=True); log = open(SNAP / '登记.log', 'a')
    subprocess.Popen([PY, '-B', os.path.realpath(__file__), '_settle', job], stdout=log, stderr=log, stdin=subprocess.DEVNULL, start_new_session=True)
    print('剪映正开着：工程已经写好，等你退出剪映（⌘Q）后会自动出现在首页')


def settle(job):
    names, renames = json.loads(job); end = time.time() + 86400
    while True:
        while running():
            if time.time() > end: die('等了一天剪映都没退出，放弃登记：' + '、'.join(names))
            time.sleep(1)
        if not renames and not names: return
        time.sleep(1.5)
        if not running(): break
    import fcntl; SNAP.mkdir(parents=True, exist_ok=True); lock = open(SNAP / '登记.lock', 'w'); fcntl.flock(lock, fcntl.LOCK_EX)   # 几个任务同时等剪映退出时排队写首页
    for n in names: jyhelp.register(n)
    for a, b in renames:
        try: jyhelp.rename(a, b)
        except BaseException as e: print('旧版没改成名：', a, repr(e), flush=True)


# ---------- 命令 ----------
def cmd_list(a):
    if not P.is_dir(): die(f'未找到草稿目录 {P}。请先在剪映里建一个草稿，或用 JY_DRAFTS 指定实际目录。')
    rows = sorted((x for x in P.iterdir() if (x / 'draft_meta_info.json').is_file() and a.key in x.name), key=lambda x: -max(f.stat().st_mtime for f in (x, x / 'draft_meta_info.json')))
    for x in rows[:a.n]: print(time.strftime('%m-%d %H:%M', time.localtime((x / 'draft_meta_info.json').stat().st_mtime)), x.name, '（剪映里开着）' if is_open(x) else '')


def cmd_new(a):
    p = P / a.name
    if '/' in a.name or p.exists(): die(f'「{a.name}」已存在或名字不合法，换个名字')
    if not jyhelp.ROOT.is_file() or not json.loads(jyhelp.ROOT.read_text('utf-8')).get('all_draft_store'):
        die('剪映首页还没有可参考的草稿。请先在剪映里建一个草稿并返回首页。')
    w, h = map(int, re.split('[x×*]', a.size)); ops = load_ops(a.ops) if a.ops else None
    templates = Path(EDITOR) / 'scripts/vendor/pyJianYingDraft/assets'
    p.mkdir()
    try:
        now = int(time.time() * 1e6); f = p / 'draft_meta_info.json'
        m = json.loads((templates / f.name).read_text('utf-8'))
        # 模板里的 draft_id 是写死的，不换的话所有新建工程同号，首页和快照都会认混
        m.update(draft_id=str(uuid.uuid4()).upper(), draft_name=a.name, draft_fold_path=str(p), draft_root_path=str(P), tm_draft_create=now, tm_draft_modified=now)
        f.write_text(json.dumps(m, ensure_ascii=False), 'utf-8')
        d = json.loads((templates / 'draft_content_template.json').read_text('utf-8'))
        d.update(id=str(uuid.uuid4()).upper(), fps=a.fps, canvas_config=dict(width=w, height=h, ratio='original'))
        (p / 'draft_content.json').write_text(json.dumps(d, ensure_ascii=False), 'utf-8')
        if ops: apply(p, ops)
    except BaseException as e:
        shutil.rmtree(p, ignore_errors=True); die(f'没建成，已清掉半成品：{e}')
    snapshot(p); print(f'✓ 新建「{a.name}」 {w}×{h} {a.fps}fps，长 {sec(Draft(p).duration)}'); finish([a.name])


def cmd_diff(a):
    p = proj(a.name); base, src = base_for(p, a.base)
    if base is None: die('没有可以对比的旧版本。用 --base 指定另一个工程')
    r = compare(base, Draft(p).data)
    if a.json: print(json.dumps(r, ensure_ascii=False, indent=1)); return
    if is_open(p): print('⚠️ 剪映里还开着它，没存盘的改动看不到')
    print(f'「{p.name}」对比{src}：')
    if not any(r.values()): print('  没有改动')
    for k, l in r.items():
        if l: print(f'【{k}】{len(l)}')
        for x in l: print('  ·', x if isinstance(x, str) else x['text'] + ('  #' + x['id'] if 'id' in x else ''))


def relink(old, new):
    """克隆出来的工程，素材路径若指着旧工程文件夹里的文件，改指自己这份；大文件换成 APFS 克隆，不多占硬盘"""
    a, b = str(old) + '/', str(new) + '/'
    for f in new.rglob('*'):
        if not f.is_file(): continue
        if f.name.startswith(('draft_content.json', 'draft_info.json', 'draft_meta_info.json', 'template', 'attachment')):
            raw = read_shared(f)
            try: o = _read_json(raw)
            except Exception: continue
            t = json.dumps(o, ensure_ascii=False)
            if a in t: f.write_bytes(dump_json(json.loads(t.replace(a, b)), _is_encrypted_bytes(raw)))
        elif f.stat().st_size > 1 << 20:
            s = old / f.relative_to(new); tmp = f.with_name(f.name + '.jyclone')
            if s.is_file() and s.stat().st_size == f.stat().st_size and subprocess.run(['cp', '-c', str(s), str(tmp)], capture_output=True).returncode == 0: os.replace(tmp, f)
            else: tmp.unlink(missing_ok=True)


def cmd_edit(a):
    p = proj(a.name); ops = load_ops(a.ops)
    if is_open(p): die('剪映里还开着这个工程。先存盘并返回首页（或退出剪映），不然会读到旧内容')
    if a.dry_run:
        r = execute(str(p), ops, dry_run=True); print(f"✓ 试算通过，没写入。总长 {sec(r['previous_duration'])} → {sec(r['duration'])}"); return
    if a.in_place:
        base = sorted(snap_dir(p).glob('*.gz'))
        if not base or any(compare(base_for(p)[0], Draft(p).data).values()): die('这个工程用户动过（或不是我建的），不能原地改。去掉 --in-place，会自动另存下一版')
        apply(p, ops); snapshot(p); print(f'✓ 已改「{p.name}」，长 {sec(Draft(p).duration)}'); finish([p.name]); return
    execute(str(p), ops, dry_run=True)                    # 先在内存里试一遍，别留半成品副本
    name = a.to or next_name(p.name); q = P / name
    if q.exists(): die(f'「{name}」已存在')
    try: clone_project(p, q); relink(p, q); apply(q, ops)
    except BaseException as e: shutil.rmtree(q, ignore_errors=True); die(f'没改成，原工程没动：{e}')
    snapshot(q); print(f'✓ 在「{p.name}」上改好，另存为「{name}」，长 {sec(Draft(q).duration)}；原工程没动')
    old = re.sub('_最新$', '', p.name)                     # 「_最新」只挂在最新那版上
    finish([name], [(p.name, old)] if name.endswith('_最新') and old != p.name and p.parent == P and not (P / old).exists() else [])


def cmd_tts(a):
    from lib.jy_ops import media_tool
    probe = media_tool('ffprobe')
    ffmpeg = media_tool('ffmpeg')
    if not shutil.which(probe): die('未找到 ffprobe，请检查剪映官网版的 Resources 或 PATH。')
    if a.speed != 1 and not shutil.which(ffmpeg): die('变速需要 ffmpeg，请检查剪映官网版的 Resources 或 PATH。')
    out = Path(a.out).expanduser().resolve(); out.mkdir(parents=True, exist_ok=True)
    text = Path(a.text).read_text('utf-8') if len(a.text) < 200 and os.path.isfile(a.text) else a.text
    code = r"""
import sys,json,asyncio,os,subprocess
E,out,text,voice,speed,ffmpeg=sys.argv[1:7];sys.path.insert(0,E+'/scripts');so=sys.stdout;sys.stdout=sys.stderr
from universal_tts import generate_voice_with_meta as g,split_voiceover_sentences as sp,speed_up_audio as su,build_atempo_filter
R=[]
for i,s in enumerate(sp(text),1):
    f=os.path.join(out,f'配音_{i:02d}.ogg'); p,b=asyncio.run(g(s,f,voice))
    if not p: sys.exit(f'第 {i} 句配音失败')
    if float(speed)!=1:
        if ffmpeg == 'ffmpeg':
            q=os.path.join(out,f'配音_{i:02d}_x{speed}.ogg'); su(p,q,float(speed))
        else:  # 剪映内置版没有 libopus 编码器
            q=os.path.join(out,f'配音_{i:02d}_x{speed}.wav')
            subprocess.run([ffmpeg,'-y','-v','error','-i',p,'-af',build_atempo_filter(float(speed)),q],check=True,timeout=120)
        os.remove(p); p=q
    R.append([s,p,b])
print(json.dumps(R),file=so)"""
    editor_py = EDITOR + '/.venv/bin/python'
    r = subprocess.run([editor_py if os.path.exists(editor_py) else PY, '-B', '-c', code, EDITOR, str(out), text, a.voice, str(a.speed), ffmpeg], capture_output=True, text=True)
    if r.returncode: die('配音失败：' + r.stderr[-600:])
    ops = [{'fn': 'add_track', 'kind': 'audio', 'name': '配音', 'as': 'vo'}] + ([] if a.no_sub else [{'fn': 'add_track', 'kind': 'text', 'name': '字幕', 'as': 'sub'}]); t = round(a.start * 1e6)
    for s, f, b in json.loads(r.stdout):
        d = round(float(subprocess.run([probe, '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', f], capture_output=True, text=True).stdout) * 1e6)
        ops.append({'fn': 'add_audio_clip', 'track': '$vo', 'path': f, 'start': t, 'duration': d})
        if not a.no_sub: ops.append({'fn': 'add_text', 'track': '$sub', 'text': s.rstrip('，。,.；;'), 'start': t, 'duration': d, 'size': a.sub_size, 'y': a.sub_y})
        print(f'  {sec(t)} {s}  [{"剪映音色" if b == "sami" else "⚠️ 剪映音色没连上，用了微软备用音色"}]'); t += d + 100000
    f = out / '操作.json'; f.write_text(json.dumps(ops, ensure_ascii=False, indent=1), 'utf-8'); print(f'✓ 到 {sec(t)} 结束。操作文件：{f}')


def main():
    if len(sys.argv) < 2 or sys.argv[1] in ('-h', '--help', 'help'): print(__doc__); return
    c = sys.argv[1]; rest = sys.argv[2:]
    if c in ('view', 'inspect', 'preview', 'frame', 'find', 'info'):
        if not rest: die('要给工程名')
        sys.exit(subprocess.run([PY, '-B', KITCLI, c, str(proj(rest[0]))] + rest[1:]).returncode)
    if c in ('api', 'resources'): sys.exit(subprocess.run([PY, '-B', KITCLI, c] + rest).returncode)
    if c == '_settle': settle(rest[0]); return
    ap = argparse.ArgumentParser(prog='jy.py ' + c); add = ap.add_argument
    if c == 'list': add('key', nargs='?', default=''); add('-n', type=int, default=15); f = cmd_list
    elif c == 'new': add('name'); add('--size', default='1080x1920'); add('--fps', type=int, default=30); add('--ops'); f = cmd_new
    elif c == 'diff': add('name'); add('--base'); add('--json', action='store_true'); f = cmd_diff
    elif c == 'edit': add('name'); add('--ops', required=True); add('--to'); add('--dry-run', action='store_true'); add('--in-place', action='store_true'); f = cmd_edit
    elif c == 'tts': add('text'); add('out'); add('--voice', default='zh_male_huoli'); add('--speed', type=float, default=1); add('--start', type=float, default=0); add('--no-sub', action='store_true'); add('--sub-size', type=float, default=8); add('--sub-y', type=float, default=-600); f = cmd_tts
    elif c == 'register': add('name'); f = lambda a: finish([proj(a.name).name])
    else: die(f'没有「{c}」这个命令\n{__doc__}')
    try: f(ap.parse_args(rest))
    except (RuntimeError, ValueError, OSError) as e: die(f'没改任何东西：{e}' if c == 'edit' else str(e))


if __name__ == '__main__': main()
