#!/usr/bin/env python3
"""絵柄の一覧（番号・名前・描き方の文・見本の絵）を持つ小さな道具。絵の生成も、Codex の起動もしない。

使う人の言葉は、引数では受け取らない。request.json に書かれた物を ready が読み、Codex に渡す文を runs/番号/prompt.txt に作る。

使う人の一覧は EGARA_HOME（なければ ~/.local/share/egara16）に置く。初回に starter/ を写し、あとはそこだけを書きかえる。
前の見本と前の一覧は消さない。外のライブラリは Pillow だけ（一覧の絵に番号と名前を焼きこむため）。
"""
import argparse, json, os, pathlib, platform, re, shutil, subprocess, sys, time

SKILL = pathlib.Path(__file__).resolve().parent
HOME = pathlib.Path(os.environ.get('EGARA_HOME') or pathlib.Path.home()/'.local/share/egara16').expanduser()
DB = HOME/'styles.json'
REQ = HOME/'request.json'
PER = 16   # 1枚の見本帳に並べる数
MINE = 0o777 if platform.system() == 'Windows' else 0o700   # 新しく作る置き場所は、自分だけが読める
for s in (sys.stdout, sys.stderr): s.reconfigure(encoding='utf-8')   # Windows では、そのままだと日本語を出せないことがある


def die(msg):
    sys.exit(f'エラー: {msg}')


def pil():
    try:
        from PIL import Image, ImageDraw, ImageFont
        return Image, ImageDraw, ImageFont
    except ImportError:
        how = {'Windows': 'python -m pip install pillow', 'Linux': 'Ubuntu と Debian なら sudo apt install python3-pil'}.get(platform.system(), 'python3 -m pip install pillow')
        die(f'Pillow がありません（{how}）。入れてよいか、使う人に聞いてください')


def load():
    if not DB.exists():
        pil(); HOME.mkdir(mode=MINE, parents=True, exist_ok=True)
        (HOME/'samples').mkdir(parents=True, exist_ok=True)
        for p in (SKILL/'starter/samples').glob('*.jpg'):
            shutil.copy2(p, HOME/'samples'/p.name)
        save_db(json.loads((SKILL/'starter/styles.json').read_text(encoding='utf-8')))
    return json.loads(DB.read_text(encoding='utf-8'))


def save_db(db):
    tmp = DB.with_suffix('.tmp')
    tmp.write_text(json.dumps(db, ensure_ascii=False, indent=1), encoding='utf-8')
    os.replace(tmp, DB)


def now(style):
    return style['versions'][style['current']]


def find(db, n):
    return next((s for s in db['styles'] if s['number'] == n), None) or die(f'{n}番はありません')


def font(size):
    _, _, F = pil()
    own = os.environ.get('EGARA_FONT')   # 自分で書体を選ぶとき
    if own and not os.path.exists(own): die(f'EGARA_FONT の書体がありません: {own}')
    for p in filter(None, (own, '/System/Library/Fonts/ヒラギノ角ゴシック W6.ttc', '/System/Library/Fonts/Hiragino Sans GB.ttc',
              'C:/Windows/Fonts/YuGothB.ttc', 'C:/Windows/Fonts/meiryob.ttc', 'C:/Windows/Fonts/msgothic.ttc',
              '/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc', '/usr/share/fonts/noto-cjk/NotoSansCJK-Bold.ttc',
              '/usr/share/fonts/truetype/fonts-japanese-gothic.ttf')):
        if os.path.exists(p):
            return F.truetype(p, size)
    die('日本語の書体が見つかりません。Ubuntu と Debian なら sudo apt install fonts-noto-cjk で入ります。ほかは、日本語の書体のファイルの場所を、環境変数 EGARA_FONT に入れてください')


def clean(t):
    """受け取った文を1行にする。"""
    return ' '.join(t.split())


def board_of(db):
    """今の題材の見本。なければ None（用意してある見本を使う）。"""
    return next((b for b in db.get('boards', []) if b['id'] == db.get('board')), None)


def picture_of(db, s, b):
    """その番号の見本の絵。今の題材のコマがなければ、用意してある見本。"""
    return HOME/(b['cells'].get(str(s['number'])) if b and str(s['number']) in b['cells'] else 'samples/'+now(s)['image'])


def starter_h(db):
    Image, _, _ = pil(); c = Image.open(HOME/'samples'/db['styles'][0]['versions'][0]['image'])
    return round(300*c.height/c.width)


def build_sheet(db, b):
    """番号と名前を重ねた一覧を、新しい名前で1枚作る（前の一覧は残す）。いつも4列で、足した番号は下に続く。"""
    Image, Draw, _ = pil(); from PIL import ImageOps
    st = db['styles']; rows = -(-len(st)//4); w, h, g, cap = 300, b['h'] if b else starter_h(db), 16, 56
    im = Image.new('RGB', (4*(w+g)+g, rows*(h+cap+g)+g), '#F2F2F0'); d = Draw.Draw(im); fn, fl = font(54), font(31)
    for k, s in enumerate(st):
        x, y = g+k % 4*(w+g), g+k//4*(h+cap+g); n = s['number']; c = Image.open(picture_of(db, s, b)).convert('RGB')
        near = abs(c.width/c.height*h/w-1) < 0.12   # 比が近ければ端を少し切り、離れていれば白を足す
        im.paste(ImageOps.fit(c, (w, h), Image.LANCZOS) if near else ImageOps.pad(c, (w, h), Image.LANCZOS, color='white'), (x, y))
        bw = 90 if n > 9 else 62; d.rectangle((x, y, x+bw, y+68), fill='#111111'); d.text((x+bw//2, y+34), str(n), fill='white', font=fn, anchor='mm')
        f = fl
        while d.textlength(now(s)['name'], f) > w and f.size > 16: f = font(f.size-2)
        d.text((x+w//2, y+h+cap//2), now(s)['name'], fill='#111111', font=f, anchor='mm')
    db['sheet'] = db.get('sheet', 0)+1; name = f"sheet_{db['sheet']:03}.jpg"; im.save(HOME/name, quality=85, optimize=True)
    if b: b['sheet'] = name
    else: db['starter_sheet'] = name
    save_db(db)
    return HOME/name


def starter_sheet(db):
    p = db.get('starter_sheet')
    return HOME/p if p and (HOME/p).exists() else build_sheet(db, None)


def show(db):
    """今の一覧と、仕上げ・変更に要る物を出す。"""
    b = board_of(db); out = dict(request=REQ.as_posix(), sheet=(HOME/b['sheet'] if b else starter_sheet(db)).as_posix(), topic=b and {k: b[k] for k in ('title', 'scene', 'read')}, starter_sheet=starter_sheet(db).as_posix())
    out['styles'] = [dict(number=s['number'], name=now(s)['name'], text=now(s)['text'], cell=picture_of(db, s, b).as_posix()) for s in db['styles']]
    print(json.dumps(out, ensure_ascii=False, indent=1))


def ask(db):
    """次に作る見本の文と、参照の絵。16種（4列4行）ずつ、番号の順に並べる（切るときも同じ順）。"""
    t = db['draft']; part = t['numbers'][len(t['cells']):][:PER]; n = len(part); cols, rows = min(4, n), -(-n//4); first = not t['cells']
    L = []
    if n == 1: L += ['新規生成。縦長4:5の一枚絵。余白と枠は付けない。']
    else:
        L += [f'新規生成。{"正方形" if (cols, rows) == (4, 3) else "縦長4:5" if (cols, rows) == (4, 4) else f"横{cols*4}：縦{rows*5}"}の1枚。白い紙の上に、同じ大きさのコマを横{cols}つ・縦{rows}段に、合わせて{n}コマ並べた見本帳。'
              +(f'最後の段は左から{n-cols*(rows-1)}コマだけで、残りは白いまま。' if n % cols else ''),
              '区切り: コマどうしの間と外側に、まっすぐな白い余白を同じ幅で取る。余白には何も描かない。コマの形は全部同じ長方形で、はみ出さない。']
    L += [f'どのコマも同じ場面: {t["scene"]}' if n > 1 else f'場面: {t["scene"]}']
    if not first: L += ['参照画像は、同じ場面のほかの見本。主役の形と姿勢、物の位置、構図だけを合わせる。画材と色は合わせず、下の描き方に従う。']
    L += [f'各コマは、下の描き方だけで描き分ける。描き方の文の言葉は、次のように読みかえる: {t["read"]}']
    L += ['変えない所: 場面、時間と天気、窓の外の景色、主役の年齢と体つき、服、持ち物、姿勢、物の数。描き方の文に合わせて別の場所や夜に変えない。動物や物に、人の服や顔を足さない。']
    if n > 1: L += ['コマの順: 上の段の左から右、次の段の左から右。']
    for i, k in enumerate(part): L += [(f'コマ{i+1}（{i//cols+1}段目の左から{i % cols+1}つ目） ' if n > 1 else '')+now(find(db, k))['text']]
    L += ['文字、数字、署名、ロゴ、透かしは、どこにも入れない。実在の作品のキャラクターに似せない。']
    return '\n'.join(L), None if first else HOME/t['cells'][str(t['numbers'][0])]


def cut(path, n):
    """白い余白を見つけて、コマに切る。段ごとに横へずれていれば、段ごとに余白を探す。数が合わなければ None。"""
    Image, _, _ = pil(); from PIL import ImageChops
    im = Image.open(path).convert('RGB'); W, H = im.size; cols, rows = min(4, n), -(-n//4)
    if n == 1: return [im]
    r, g, b = im.split(); m = ImageChops.darker(ImageChops.darker(r, g), b).point(lambda v: 255 if v > 235 else 0)

    def runs(line, least):
        out, s = [], None
        for i, v in enumerate(list(line)+[255]):
            if v < 245 and s is None: s = i
            if v >= 245 and s is not None: out.append((s, i)); s = None
        return [x for x in out if x[1]-x[0] > least]
    xs = runs(m.resize((W, 1), Image.BOX).tobytes(), W//(cols*3)); ys = runs(m.resize((1, H), Image.BOX).tobytes(), H//(rows*3))
    even = lambda v, most: max(q-p for p, q in v) <= min(q-p for p, q in v)*most
    if len(ys) != rows or not even(ys, 1.15): return None
    if len(xs) == cols and even(xs, 1.15): xs = [xs]*rows
    else:
        xs = [runs(m.crop((0, y0, W, y1)).resize((W, 1), Image.BOX).tobytes(), W//(cols*3)) for y0, y1 in ys]; all_x = [x for v in xs for x in v]
        if [len(v) for v in xs] != [min(cols, n-cols*k) for k in range(rows)] or not even(all_x, 1.3): return None
        if any(max(c)-min(c) > W//(cols*3) for c in ([v[k][0] for v in xs if k < len(v)] for k in range(cols))): return None   # ずれが大きすぎると、並びの順が怪しい

    def trim(x0, y0, x1, y1):   # コマごとの少しの大きさの違いで残った白い帯を、6%まで落とす
        c = m.crop((x0, y0, x1, y1)); w, h = c.size; h_line, v_line = c.resize((w, 1), Image.BOX).tobytes(), c.resize((1, h), Image.BOX).tobytes()
        edge = lambda line: next((i for i, v in enumerate(line[:len(line)*6//100]) if v < 245), len(line)*6//100)
        return im.crop((x0+edge(h_line)+2, y0+edge(v_line)+2, x1-edge(h_line[::-1])-2, y1-edge(v_line[::-1])-2))
    return [trim(xs[k//cols][k % cols][0], ys[k//cols][0], xs[k//cols][k % cols][1], ys[k//cols][1]) for k in range(n)]


NO_TEXT = '文字、数字、署名、ロゴ、透かしは入れない。'
FIELDS = {   # do ごとの、要る欄と、なくてもよい欄
    'list': (('title', 'scene', 'read'), ()), 'draw': (('number', 'scene', 'frame', 'read'), ('ratio',)),
    'change': (('number', 'fix', 'text'), ('name',)), 'add': (('name', 'text'), ())}


def request():
    """Claude が書いた request.json を確かめて読む。"""
    if REQ.is_symlink() or not REQ.is_file(): die('依頼のファイルが、普通のファイルではありません')
    try: q = json.loads(REQ.read_text(encoding='utf-8-sig')); json.dumps(q, ensure_ascii=False).encode('utf-8')   # 壊れた絵文字も、ここで断る
    except ValueError as e: die(f'依頼が、UTF-8 の JSON として読めません（{e}）。書き直してください')
    if not isinstance(q, dict) or q.get('do') not in FIELDS: die('do は list・draw・change・add のどれかです')
    need, may = FIELDS[q['do']]; bad = [k for k in need if k not in q]+[k for k in q if k not in ('do', *need, *may)]
    if bad: die('足りない欄か、余分な欄があります: '+', '.join(bad))
    for k, v in q.items():
        if k == 'number':
            if type(v) is not int: die('number は数字だけです')
        elif not isinstance(v, str) or not v.strip() or len(v) > 2000: die(f'{k} は、2000字までの文です')
        else: q[k] = clean(v)
    return q


def words(db, q, b):
    """1枚の絵を作る文と、参照の絵。"""
    read = b and f'描き方の文の言葉は、次のように読みかえる: {b["read"]}'; s = find(db, q['number']) if 'number' in q else None
    if q['do'] == 'finish':
        L = ['参照画像は、小さく描いた下絵。同じ絵を、大きな完成版として描き直す。縦長の一枚絵で、縦横の比は参照画像と同じ。',
             '変えない所: 主役の形、柄、顔、目の開き方、姿勢、向き。物の数と位置。構図と、写す範囲。色と、色の数。',
             '描き足す所: 下絵では小さくてつぶれている、画材の質感と、物の細部。新しい物は足さない。', now(s)['text'], read, NO_TEXT]
    elif q['do'] == 'draw':
        L = [f'新規生成。{q.get("ratio", "縦長4:5")}の一枚絵。', f'場面: {q["scene"]}', f'構図: {q["frame"]}', now(s)['text'],
             f'描き方の文の言葉は、次のように読みかえる: {q["read"]}', '描き方で色数を決めた場合は、場面に出てくる物の色もその色に合わせる。',
             '文字、署名、ロゴ、透かしは入れない。実在の作品のキャラクターに似せない。']
    elif q['do'] == 'change':
        L = ['参照画像と同じ場面を、描き方だけ直して描き直す。縦長の一枚絵で、縦横の比は参照画像と同じ。',
             '変えない所: 主役の形、姿勢、向き。物の数と位置。構図と、写す範囲。', f'直す所: {q["fix"]}', q['text'], read, NO_TEXT]
    else:
        s = db['styles'][0]
        L = ['参照画像と同じ場面を、まったく別の画材で描き直す。縦長の一枚絵で、縦横の比は参照画像と同じ。',
             '合わせる所: 主役の形、姿勢、向き。物の数と位置。構図と、写す範囲。', '合わせない所: 参照画像の画材、線、色、塗り方。これは全部、下の描き方に従う。', q['text'], read, NO_TEXT]
    return '\n'.join(filter(None, L)), None if q['do'] == 'draw' else picture_of(db, s, b)


def start(db, q, tries=0):
    """Codex に渡す物を、新しい runs/番号 に置く。"""
    text, ref = ask(db) if q['do'] == 'list' else words(db, q, board_of(db))
    if ref and not ref.is_file(): die(f'見本の絵がありません: {ref.as_posix()}')
    runs = HOME/'runs'; runs.mkdir(mode=MINE, exist_ok=True); k = db.get('last_run', 0)+1
    while (runs/f'{k:04}').exists(): k += 1   # 途中で止まった回のフォルダは、飛ばす
    db['last_run'] = k; d = runs/f'{k:04}'; (d/'work').mkdir(parents=True)
    (d/'prompt.txt').write_text(text+'\n', encoding='utf-8')
    if ref: shutil.copyfile(ref, d/'ref.jpg')
    db['job'] = {**q, 'run': d.name, 'tries': tries, 'board': db.get('board')}; save_db(db)


def prepare(db, q):
    if q['do'] == 'list':
        db['last_id'] = db.get('last_id', 0)+1
        db['draft'] = dict(id=db['last_id'], title=q['title'], scene=q['scene'], read=q['read'], numbers=[s['number'] for s in db['styles']], cells={}, fails=0)
    start(db, q)
    if REQ.exists(): os.replace(REQ, run_dir(db)/('unused.json' if q['do'] == 'finish' else 'request.json'))   # 使い終わった依頼は、記録として残す


def run_dir(db):
    return HOME/'runs'/(db.get('job') or die('用意した依頼がありません。先に依頼のファイルを書くか、finish を動かしてください'))['run']


def made(d):
    """codex exec --json の記録から、できた絵の場所を出す。Codex の絵の置き場所にある、本物の PNG だけを受け取る。"""
    ev = d/'events.jsonl'; tid = None; said = []
    for line in ev.read_text(encoding='utf-8', errors='ignore').splitlines() if ev.is_file() else []:
        try: e = json.loads(line)
        except ValueError: continue
        if not isinstance(e, dict): continue
        if e.get('type') == 'thread.started': tid = str(e.get('thread_id'))
        item = e.get('item')
        if e.get('type') in ('error', 'turn.failed') or (isinstance(item, dict) and item.get('type') in ('agent_message', 'error')): said.append(json.dumps(e, ensure_ascii=False)[:400])
    base = (pathlib.Path(os.environ.get('CODEX_HOME') or pathlib.Path.home()/'.codex')/'generated_images').resolve()
    if tid and re.fullmatch(r'[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}', tid):
        box = base/tid
        pngs = sorted((p for p in box.glob('*.png') if p.resolve() == p and p.is_file()), key=os.path.getmtime)   # リンクは受け取らない
        if pngs and is_png(pngs[0]): return pngs[0]
    err = d/'err.txt'
    if not said and err.is_file(): said.append(err.read_text(encoding='utf-8', errors='ignore').strip()[-400:])
    die('絵ができていません。Codex の返事:\n'+('\n'.join(said[-3:]) or 'なし'))


def is_png(p):
    Image, _, _ = pil()
    try:
        with Image.open(p, formats=['PNG']) as im: im.load()
        return True
    except Exception: return False


def put_picture(db, b, pic, n):
    """作り直した（足した）1コマをしまう。用意してある見本の側と、今の題材の側の両方で使う。"""
    Image, _, _ = pil(); src = Image.open(pic).convert('RGB'); v = 1
    while (HOME/'samples'/f'{n:02}_v{v}.jpg').exists(): v += 1
    name = f'{n:02}_v{v}.jpg'; src.resize((864, round(src.height*864/src.width)), Image.LANCZOS).save(HOME/'samples'/name, quality=95)
    if b: b['cells'][str(n)] = 'samples/'+name
    return name


def add_board(db, d):
    """できた見本帳を切ってしまう。全部そろったら一覧にし、まだなら次の文を用意する。2回続けて切れなければ、用意してある見本に戻す。"""
    Image, _, _ = pil(); t = db['draft']; part = t['numbers'][len(t['cells']):][:PER]
    try: cells = cut(made(d), len(part)); why = f'{len(part)}コマに切れません'
    except SystemExit as e: cells, why = None, str(e)
    if not cells:
        t['fails'] += 1
        if t['fails'] < 2: start(db, db['job']); die(f'{why}\nもう1回だけ、同じ命令を打って作り直してください')
        db['board'] = db['draft'] = db['job'] = None; save_db(db)
        die(f'{why}\n2回だめでした。作り直さず、使う人に選んでもらってください。用意してある見本は、open starter で開けます: {starter_sheet(db).as_posix()}')
    d = HOME/'boards'/f"{t['id']:03}"; d.mkdir(parents=True, exist_ok=True)
    for n, c in zip(part, cells):
        c.resize((864, round(c.height*864/c.width)), Image.LANCZOS).save(d/f'{n:02}.jpg', quality=95); t['cells'][str(n)] = f"boards/{t['id']:03}/{n:02}.jpg"
        if not t.get('h'): t['h'] = round(300*c.height/c.width)
    t['fails'] = 0
    if len(t['cells']) < len(t['numbers']):
        start(db, db['job']); return print('続きがあります。同じ命令を、もう一度打ってください')
    db.setdefault('boards', []).append({k: t[k] for k in ('id', 'title', 'scene', 'read', 'cells', 'h')}); db['board'] = t['id']; db['draft'] = db['job'] = None
    build_sheet(db, board_of(db)); show(db)


def store(db, run):
    """Codex が作った絵をしまう。できていなければ、1回だけ同じ物を用意し直す。run は、絵を作りはじめたときの runs の番号。"""
    d = run_dir(db); q = db['job']; n = q.get('number')
    if int(d.name) != run: die('絵を作っている間に、ほかの会話が別の絵を頼みました。この絵はしまいません。作り直さず、使う人に伝えてください')
    if q['do'] == 'list': return add_board(db, d)
    b = next((x for x in db.get('boards', []) if x['id'] == q['board']), None)
    try: pic = made(d)
    except SystemExit as e:
        if not q['tries']: start(db, {k: v for k, v in q.items() if k not in ('run', 'tries', 'board')}, 1); die(f'{e}\nもう1回だけ、同じ命令を打って作り直してください')
        db['job'] = None; save_db(db); die(f'{e}\n2回だめでした。作り直さず、使う人に伝えてください')
    db['job'] = None
    if q['do'] in ('finish', 'draw'):
        (HOME/'works').mkdir(exist_ok=True); stem = time.strftime('%Y%m%d_%H%M%S')+f'_{n:02}'; p = HOME/'works'/f'{stem}.png'; k = 2
        while p.exists(): p = HOME/'works'/f'{stem}_{k}.png'; k += 1
        shutil.copyfile(pic, p); db['work'] = p.name; save_db(db); return print('picture', p.as_posix())
    if q['do'] == 'change':
        s = find(db, n); h = dict(op='change', number=n, before=s['current'], board=b and b['id'], cell=b and b['cells'].get(str(n)))
        img = put_picture(db, b, pic, n); s['versions'].append(dict(name=q.get('name') or now(s)['name'], text=q['text'], image=img)); s['current'] = len(s['versions'])-1
    else:
        n = max((s['number'] for s in db['styles']), default=0)+1; h = dict(op='add', number=n); img = put_picture(db, b, pic, n)
        db['styles'].append(dict(number=n, current=0, versions=[dict(name=q['name'], text=q['text'], image=img)])); print('number', n)
    db['history'].append(h); db['starter_sheet'] = None; print('sheet', build_sheet(db, b).as_posix())


def undo(db, b, number):
    h = next((h for h in reversed(db['history']) if number in (None, h['number'])), None) or die('戻せる変更がありません')
    s = find(db, h['number']); k = str(h['number'])
    if h['op'] == 'change':
        s['current'] = h['before']; old = next((x for x in db.get('boards', []) if x['id'] == h.get('board')), None)
        if old and h.get('cell'): old['cells'][k] = h['cell']
        if b and b is not old: print('今の題材の見本は、変更したあとに作った物なので、この番号の絵はそのままです。次の題材から、前の描き方に戻ります')
    elif s is db['styles'][-1]:
        db['styles'].remove(s); db.setdefault('put_away', []).append(s)
        for x in db.get('boards', []): x['cells'].pop(k, None)
    else: die('あとから足した番号があるので、この番号だけは外せません')
    db['history'].remove(h); db['starter_sheet'] = None; print('number', h['number'], h['op']); print('sheet', build_sheet(db, b).as_posix())


def show_picture(db, what):
    """自分の置き場所にある絵だけを開く。場所は引数で受け取らない。"""
    b = board_of(db); p = {'sheet': lambda: HOME/b['sheet'] if b else starter_sheet(db), 'starter': lambda: starter_sheet(db), 'work': lambda: HOME/'works'/(db.get('work') or die('できた絵がありません'))}[what]().resolve()
    if p.suffix not in ('.png', '.jpg') or not p.is_relative_to(HOME.resolve()) or not p.is_file(): die('開ける絵ではありません')
    try:
        if platform.system() == 'Windows': os.startfile(p)
        else: subprocess.run(['open' if platform.system() == 'Darwin' else 'xdg-open', str(p)], check=True)
    except (OSError, subprocess.CalledProcessError): die(f'画像ビューアで開けませんでした。絵の場所: {p.as_posix()}')
    print('手元の画像ビューアで開きました')


def main():
    a = argparse.ArgumentParser(); sub = a.add_subparsers(dest='cmd', required=True)
    for c in ('list', 'ready'): sub.add_parser(c)
    p = sub.add_parser('store'); p.add_argument('run', type=int)
    p = sub.add_parser('finish'); p.add_argument('number', type=int)
    p = sub.add_parser('undo'); p.add_argument('number', type=int, nargs='?')
    p = sub.add_parser('open'); p.add_argument('what', choices=('sheet', 'work', 'starter'))
    o = a.parse_args(); db = load()
    if o.cmd == 'list': show(db)
    elif o.cmd == 'ready':   # 新しい依頼があれば用意し、Codex に渡す物の場所を出す
        if REQ.exists() or REQ.is_symlink(): prepare(db, request())
        print(run_dir(db).as_posix())
    elif o.cmd == 'finish': prepare(db, dict(do='finish', number=o.number)); print('用意できました。絵を作る命令を打ってください')
    elif o.cmd == 'store': store(db, o.run)
    elif o.cmd == 'undo': undo(db, board_of(db), o.number)
    else: show_picture(db, o.what)


main()
