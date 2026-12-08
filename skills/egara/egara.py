#!/usr/bin/env python3
"""絵柄の一覧（番号・名前・描き方の文・見本の絵）を持つ小さな道具。絵の生成はしない。

使う人の一覧は EGARA_HOME（なければ ~/.local/share/egara16）に置く。初回に starter/ を写し、あとはそこだけを書きかえる。
前の見本と前の一覧は消さない。外のライブラリは Pillow だけ（一覧の絵に番号と名前を焼きこむため）。
"""
import argparse, json, os, pathlib, platform, shutil, subprocess, sys, tempfile, time

SKILL = pathlib.Path(__file__).resolve().parent
HOME = pathlib.Path(os.environ.get('EGARA_HOME') or pathlib.Path.home()/'.local/share/egara16').expanduser()
DB = HOME/'styles.json'
PER = 16   # 1枚の見本帳に並べる数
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
        pil()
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
    """受け取った文を1行にし、' を ’ に替える。この文は、あとで Codex に渡す命令の中にも入るため。"""
    return ' '.join(t.split()).replace("'", '’')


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
    b = board_of(db); out = dict(sheet=(HOME/b['sheet'] if b else starter_sheet(db)).as_posix(), topic=b and {k: b[k] for k in ('title', 'scene', 'read')}, starter_sheet=starter_sheet(db).as_posix())
    out['styles'] = [dict(number=s['number'], name=now(s)['name'], text=now(s)['text'], cell=picture_of(db, s, b).as_posix()) for s in db['styles']]
    print(json.dumps(out, ensure_ascii=False, indent=1))


def ask(db):
    """次に作る見本の文を出す。16種（4列4行）ずつ、番号の順に並べる（切るときも同じ順）。"""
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
    if not first: print('reference', (HOME/t['cells'][str(t['numbers'][0])]).as_posix())
    print('--- 文 ---'); print('\n'.join(L))


def cut(path, n):
    """白い余白を見つけて、コマに切る。数が合わなければ None。"""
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
    size = lambda v: [q-p for p, q in v]
    if len(xs) != cols or len(ys) != rows or max(size(xs)) > min(size(xs))*1.15 or max(size(ys)) > min(size(ys))*1.15: return None

    def trim(x0, y0, x1, y1):   # コマごとの少しの大きさの違いで残った白い帯を、6%まで落とす
        c = m.crop((x0, y0, x1, y1)); w, h = c.size; h_line, v_line = c.resize((w, 1), Image.BOX).tobytes(), c.resize((1, h), Image.BOX).tobytes()
        edge = lambda line: next((i for i, v in enumerate(line[:len(line)*6//100]) if v < 245), len(line)*6//100)
        return im.crop((x0+edge(h_line)+2, y0+edge(v_line)+2, x1-edge(h_line[::-1])-2, y1-edge(v_line[::-1])-2))
    return [trim(xs[k % cols][0], ys[k//cols][0], xs[k % cols][1], ys[k//cols][1]) for k in range(n)]


def made(events):
    """codex exec --json の記録から、できた絵の場所を出す。"""
    ev = pathlib.Path(events); tid = None; said = []
    for line in ev.read_text(encoding='utf-8', errors='ignore').splitlines() if ev.exists() else []:
        try: e = json.loads(line)
        except ValueError: continue
        if not isinstance(e, dict): continue
        if e.get('type') == 'thread.started': tid = pathlib.Path(str(e.get('thread_id'))).name
        if e.get('type') in ('error', 'turn.failed') or (e.get('item') or {}).get('type') in ('agent_message', 'error'): said.append(json.dumps(e, ensure_ascii=False)[:400])
    base = pathlib.Path(os.environ.get('CODEX_HOME') or pathlib.Path.home()/'.codex')/'generated_images'
    pngs = sorted((base/tid).glob('*.png'), key=os.path.getmtime) if tid else []
    if not pngs:
        err = ev.with_suffix('.err').resolve()   # 起動できなかった理由。読むのは一時フォルダにある、組になった記録だけ
        if not said and ev.suffix == '.jsonl' and err.is_file() and err.parent == pathlib.Path(tempfile.gettempdir()).resolve():
            said.append(err.read_text(encoding='utf-8', errors='ignore').strip()[-400:])
        die('絵ができていません。Codex の返事:\n'+('\n'.join(said[-3:]) or 'なし'))
    return pngs[0]


def put_picture(db, b, events, n):
    """作り直した（足した）1コマをしまう。用意してある見本の側と、今の題材の側の両方で使う。"""
    Image, _, _ = pil(); src = Image.open(made(events)).convert('RGB'); v = 1
    while (HOME/'samples'/f'{n:02}_v{v}.jpg').exists(): v += 1
    name = f'{n:02}_v{v}.jpg'; src.resize((864, round(src.height*864/src.width)), Image.LANCZOS).save(HOME/'samples'/name, quality=95)
    if b: b['cells'][str(n)] = 'samples/'+name
    return name


def add_board(db, events):
    """できた見本帳を切ってしまう。全部そろったら一覧にし、まだなら次の文を出す。2回続けて切れなければ、用意してある見本に戻す。"""
    Image, _, _ = pil(); t = db.get('draft') or die('先に grid を動かしてください'); part = t['numbers'][len(t['cells']):][:PER]
    try: cells = cut(made(events), len(part)); why = f'{len(part)}コマに切れません'
    except SystemExit as e: cells, why = None, str(e)
    if not cells:
        t['fails'] += 1
        if t['fails'] >= 2: db['board'] = None; db['draft'] = None
        save_db(db); die(f'{why}\n'+('もう1回だけ、同じ文で作り直してください' if t['fails'] < 2 else f'2回だめでした。作り直さず、使う人に選んでもらってください。用意してある見本: {starter_sheet(db).as_posix()}'))
    d = HOME/'boards'/f"{t['id']:03}"; d.mkdir(parents=True, exist_ok=True)
    for n, c in zip(part, cells):
        c.resize((864, round(c.height*864/c.width)), Image.LANCZOS).save(d/f'{n:02}.jpg', quality=95); t['cells'][str(n)] = f"boards/{t['id']:03}/{n:02}.jpg"
        if not t.get('h'): t['h'] = round(300*c.height/c.width)
    t['fails'] = 0
    if len(t['cells']) < len(t['numbers']):
        save_db(db); print('続きがあります。次の文で、もう1枚作ってください'); return ask(db)
    db.setdefault('boards', []).append({k: t[k] for k in ('id', 'title', 'scene', 'read', 'cells', 'h')}); db['board'] = t['id']; db['draft'] = None
    build_sheet(db, board_of(db)); show(db)


def main():
    a = argparse.ArgumentParser(); sub = a.add_subparsers(dest='cmd', required=True)
    sub.add_parser('list')
    p = sub.add_parser('grid'); p.add_argument('--title', required=True); p.add_argument('--scene', required=True); p.add_argument('--read', required=True)
    p = sub.add_parser('board'); p.add_argument('--events', required=True)
    p = sub.add_parser('save'); p.add_argument('--events', required=True); p.add_argument('--number', type=int, required=True)
    p = sub.add_parser('change'); p.add_argument('number', type=int); p.add_argument('--events', required=True); p.add_argument('--text', required=True); p.add_argument('--name')
    p = sub.add_parser('add'); p.add_argument('--events', required=True); p.add_argument('--text', required=True); p.add_argument('--name', required=True)
    p = sub.add_parser('undo'); p.add_argument('number', type=int, nargs='?')
    p = sub.add_parser('open'); p.add_argument('path')
    o = a.parse_args()
    for k in ('title', 'scene', 'read', 'text', 'name'):
        if getattr(o, k, None): setattr(o, k, clean(getattr(o, k)))
    if o.cmd == 'open':
        p = pathlib.Path(o.path).resolve()   # 開くのは、自分の置き場所にある絵だけ
        if p.suffix not in ('.png', '.jpg') or not p.is_relative_to(HOME.resolve()) or not p.is_file(): die('開ける絵ではありません')
        try:
            if platform.system() == 'Windows': os.startfile(p)
            else: subprocess.run(['open' if platform.system() == 'Darwin' else 'xdg-open', str(p)], check=True)
        except (OSError, subprocess.CalledProcessError): die(f'画像ビューアで開けませんでした。絵の場所: {p.as_posix()}')
        return print('手元の画像ビューアで開きました')
    db = load()
    b = board_of(db)
    if o.cmd == 'list': show(db)
    elif o.cmd == 'grid':
        db['last_id'] = db.get('last_id', 0)+1
        db['draft'] = dict(id=db['last_id'], title=o.title, scene=o.scene, read=o.read, numbers=[s['number'] for s in db['styles']], cells={}, fails=0)
        save_db(db); ask(db)
    elif o.cmd == 'board': add_board(db, o.events)
    elif o.cmd == 'save':
        find(db, o.number); src = made(o.events); (HOME/'works').mkdir(exist_ok=True); stem = time.strftime('%Y%m%d_%H%M%S')+f'_{o.number:02}'
        p = HOME/'works'/f'{stem}.png'; k = 2
        while p.exists(): p = HOME/'works'/f'{stem}_{k}.png'; k += 1
        shutil.copy2(src, p); print('picture', p.as_posix())
    elif o.cmd == 'change':
        s = find(db, o.number); h = dict(op='change', number=o.number, before=s['current'], board=b and b['id'], cell=b and b['cells'].get(str(o.number)))
        img = put_picture(db, b, o.events, o.number); s['versions'].append(dict(name=o.name or now(s)['name'], text=o.text, image=img)); s['current'] = len(s['versions'])-1
        db['history'].append(h); db['starter_sheet'] = None; print('sheet', build_sheet(db, b).as_posix())
    elif o.cmd == 'add':
        n = max((s['number'] for s in db['styles']), default=0)+1; img = put_picture(db, b, o.events, n)
        db['styles'].append(dict(number=n, current=0, versions=[dict(name=o.name, text=o.text, image=img)]))
        db['history'].append(dict(op='add', number=n)); db['starter_sheet'] = None; print('number', n); print('sheet', build_sheet(db, b).as_posix())
    elif o.cmd == 'undo':
        h = next((h for h in reversed(db['history']) if o.number in (None, h['number'])), None) or die('戻せる変更がありません')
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


main()
