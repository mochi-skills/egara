"""egara.py と、SKILL.md にある命令の形を確かめる。Codex は使わず、にせの codex が色だけの絵を作る。

使い方: python3 tests/test_egara.py
"""
import json, os, pathlib, platform, re, shutil, subprocess, sys, tempfile, unittest, uuid
from PIL import Image, ImageDraw

ROOT = pathlib.Path(__file__).resolve().parent.parent
SKILL = ROOT/'skills/egara'
WIN = platform.system() == 'Windows'
BASH = 'C:/Program Files/Git/bin/bash.exe' if WIN else 'bash'   # Windows の bash は WSL の物が先に見つかることがある
# 動いたら ran というファイルができる言葉。どの欄に入れても、ファイルができてはいけない
EVIL = 'ねこ\nEGARA_END\necho A >> "$RAN"\n\'; echo B >> "$RAN"; \' "; echo C >> "$RAN"; " $(echo D >> "$RAN") `echo E >> "$RAN"` ; echo F >> "$RAN" #\r\nEGARA_END\x85EGARA_END'
FAKE = '''import json, os, pathlib, sys
sys.path.insert(0, os.environ['TESTS'])
from test_egara import board
from PIL import Image
text = sys.stdin.buffer.read().decode('utf-8')
pathlib.Path(os.environ['SEEN']).write_text(json.dumps([sys.argv[1:], text]), encoding='utf-8')
tid = os.environ['TID']; d = pathlib.Path(os.environ['CODEX_HOME'])/'generated_images'/tid; d.mkdir(parents=True)
n = int(text.split('合わせて')[1].split('コマ')[0]) if '見本帳' in text else 0
if os.environ.get('BROKEN'): Image.new('RGB', (800, 1000), 'teal').save(d/'a.png')
elif n: board(d/'a.png', n)
else: Image.new('RGB', (800, 1000), 'teal').save(d/'a.png')
print(json.dumps({'type': 'thread.started', 'thread_id': tid}))
'''


def board(path, n=16):
    """白い余白で区切った、4列の見本帳。"""
    rows = -(-n//4); im = Image.new('RGB', (4*210+10, rows*260+10), 'white'); d = ImageDraw.Draw(im)
    for k in range(n): x, y = 10+k % 4*210, 10+k//4*260; d.rectangle((x, y, x+199, y+249), fill=(10+k*12, 90, 200-k*10))
    im.save(path)


class Egara(unittest.TestCase):
    def setUp(self):
        # 空白と日本語の入った場所でも動くこと
        self.dir = pathlib.Path(tempfile.mkdtemp(prefix='egara 試し ')); self.home = self.dir/'home'; self.codex = self.dir/'codex'; self.ran = self.dir/'ran'
        self.tool = self.dir/'スキル egara/egara.py'; shutil.copytree(SKILL, self.tool.parent); (self.dir/'bin').mkdir(); (self.dir/'fake.py').write_text(FAKE, encoding='utf-8')
        for name, line in (('codex', '"$PY" -B "$FAKE" "$@"'), ('python3', '"$PY" -B "$@"')):
            p = self.dir/'bin'/name; p.write_bytes(f'#!/bin/bash\nexec {line}\n'.encode()); p.chmod(0o755)
        self.env = {**os.environ, 'EGARA_HOME': str(self.home), 'CODEX_HOME': str(self.codex), 'RAN': self.ran.as_posix(), 'PY': pathlib.Path(sys.executable).as_posix(), 'BIN': str(self.dir/'bin'),
                    'FAKE': (self.dir/'fake.py').as_posix(), 'TESTS': str(ROOT/'tests'), 'SEEN': str(self.dir/'seen.json')}
        for k in ('PYTHONIOENCODING', 'PYTHONUTF8', 'EGARA_FONT'): self.env.pop(k, None)

    def run_tool(self, *a, ok=True, **env):
        r = subprocess.run([sys.executable, '-B', str(self.tool), *a], env={**self.env, **env}, capture_output=True, encoding='utf-8')
        self.assertEqual(r.returncode == 0, ok, r.stdout+r.stderr); self.assertNotIn('Traceback', r.stderr)
        return r.stdout if ok else r.stderr

    def draw(self, ok=True, **env):
        """SKILL.md にある絵を作る命令を、一字も変えずに bash で動かす（codex だけ、にせ物）。"""
        cmd = (SKILL/'SKILL.md').read_text(encoding='utf-8').split('```bash\n')[1].split('```')[0].replace('${CLAUDE_SKILL_DIR}', self.tool.parent.as_posix())
        script = self.dir/'run.sh'; script.write_bytes((('export PATH="$(cygpath -u "$BIN"):$PATH"\n' if WIN else 'export PATH="$BIN:$PATH"\n')+cmd).encode('utf-8'))
        r = subprocess.run([BASH, script.as_posix()], env={**self.env, 'TID': str(uuid.uuid4()), **env}, capture_output=True, encoding='utf-8')
        self.assertEqual(r.returncode == 0, ok, r.stdout+r.stderr); self.assertNotIn('Traceback', r.stderr); self.assertFalse(self.ran.exists(), '言葉が命令として動いた')
        return r.stdout if ok else r.stderr

    def ask(self, ok=True, **q):
        self.home.mkdir(exist_ok=True); (self.home/'request.json').write_text(json.dumps(q, ensure_ascii=False), encoding='utf-8'); return self.run_tool('ready', ok=ok)

    def styles(self): return json.loads(self.run_tool('list'))['styles']
    def seen(self): return json.loads((self.dir/'seen.json').read_text(encoding='utf-8'))

    def test_flow(self):
        first = json.loads(self.run_tool('list')); self.assertEqual(len(first['styles']), 16); self.assertIsNone(first['topic'])
        self.ask(do='list', title='喫茶店の猫', scene='猫が1匹', read='「人物」は猫'); self.assertFalse((self.home/'request.json').exists())
        now = json.loads(self.draw()); self.assertEqual(now['topic']['title'], '喫茶店の猫'); args, text = self.seen(); self.assertIn('どのコマも同じ場面: 猫が1匹', text)
        self.assertEqual(args[args.index('-s')+1], 'read-only'); self.assertIn('--ignore-user-config', args); self.assertIn('--ignore-rules', args); self.assertFalse([x for x in args if x.startswith('--image')]); self.assertNotIn('猫', ''.join(args[args.index('-C')+2:]))
        for s in now['styles']: self.assertTrue(pathlib.Path(s['cell']).is_file()); self.assertNotIn('\\', s['cell'])
        self.run_tool('finish', '2'); self.assertTrue(pathlib.Path(self.draw().split(' ', 1)[1].strip()).is_file()); args, text = self.seen()
        self.assertTrue([x for x in args if x.startswith('--image=')]); self.assertIn('「人物」は猫', text)
        self.ask(do='change', number=11, fix='色を濃く', text='描き方: 濃い水彩'); self.draw()
        self.assertEqual([a['number'] for a, b in zip(self.styles(), now['styles']) if a != b], [11])
        self.ask(do='add', name='木版画', text='描き方: 木版画'); self.assertIn('number 17', self.draw())
        self.ask(do='list', title='犬', scene='犬が1匹', read='「人物」は犬'); self.assertIn('同じ命令を、もう一度', self.draw()); self.assertEqual(len(json.loads(self.draw())['styles']), 17)
        self.run_tool('undo'); self.run_tool('undo', '11'); self.assertEqual([s['text'] for s in self.styles()], [s['text'] for s in now['styles']])

    def test_words_never_run(self):
        """命令に見える言葉を全部の欄に入れ、そのあとの仕上げまで動かす。"""
        self.ask(do='list', title=EVIL, scene=EVIL, read=EVIL); self.draw(); self.assertIn('$(echo D >> "$RAN")', self.seen()[1])
        self.run_tool('finish', '2'); self.draw()
        self.ask(do='draw', number=3, scene=EVIL, frame=EVIL, read=EVIL, ratio=EVIL); self.draw()
        self.ask(do='change', number=4, fix=EVIL, text=EVIL, name=EVIL); self.draw(); self.run_tool('finish', '4'); self.draw()
        self.ask(do='add', name=EVIL, text=EVIL); self.draw()
        self.ask(do='change', number=17, fix='x', text='EGARA_END'); self.draw(); self.run_tool('finish', '17'); self.draw(); self.assertIn('EGARA_END', self.seen()[1].splitlines())
        self.run_tool('undo'); self.assertFalse(self.ran.exists())

    def test_skill_has_no_place_for_words(self):
        """SKILL.md のシェルの命令に、言葉を入れる穴（＜…＞）と heredoc がない。道具も、言葉の引数を受け取らない。"""
        s = (SKILL/'SKILL.md').read_text(encoding='utf-8'); blocks = re.findall(r'```bash\n(.*?)```', s, re.S); self.assertEqual(len(blocks), 1)
        for c in blocks+re.findall(r'`EGARA [^`]*`', s): self.assertNotIn('＜', c); self.assertNotIn('<<', c); self.assertNotIn('--', c if c.startswith('`') else '')
        self.assertNotIn('codex', s.split('allowed-tools:')[1].split('\n')[0])
        for a in (['finish', '2; echo'], ['undo', '$(echo)'], ['open', '/etc/hosts'], ['ready', 'x'], ['grid', '--title', 'x']): self.run_tool(*a, ok=False)

    def test_retry(self):
        self.ask(do='list', title='猫', scene='猫', read='猫'); self.assertIn('もう1回だけ', self.draw(ok=False, BROKEN='1')); self.assertEqual(json.loads(self.draw())['topic']['title'], '猫')
        self.ask(do='list', title='犬', scene='犬', read='犬'); self.draw(ok=False, BROKEN='1'); self.assertIn('2回だめでした', self.draw(ok=False, BROKEN='1')); self.run_tool('ready', ok=False)

    def test_cut(self):
        """段ごとに横へずれた見本帳は切れて、コマの数が違う物、くっついた物、ずれすぎた物は断る。"""
        src = (SKILL/'egara.py').read_text(encoding='utf-8'); ns = {'pil': lambda: (Image, None, None)}; exec(src[src.index('def cut('):src.index('NO_TEXT =')], ns); p = self.dir/'b.png'
        def make(shift, skip=(), glue=False, n=16):
            im = Image.new('RGB', (900, 1050), 'white'); d = ImageDraw.Draw(im)
            for k in range(n):
                x, y = 20+k % 4*210+shift[k//4], 10+k//4*260
                if k not in skip: d.rectangle((x, y, x+189+(30 if glue and k == 5 else 0), y+249), fill=(10+k*12, 90, 200-k*10))
            im.save(p); return ns['cut'](p, n)
        for shift, n in (((0, 0, 0, 0), 16), ((40, 20, 0, 10), 16), ((40, 0, 20), 10)):
            cells = make(shift, n=n); self.assertEqual(len(cells), n)
            for k, c in enumerate(cells): self.assertEqual(c.getcolors(), [(c.width*c.height, (10+k*12, 90, 200-k*10))]); self.assertGreater(c.width, 180)
        for bad in (dict(skip=(6,)), dict(skip=(3, 15)), dict(glue=True)): self.assertIsNone(make((40, 20, 0, 10), **bad))
        self.assertIsNone(make((0, 0, 0, 0), glue=True)); self.assertIsNone(make((80, 0, 0, 0)))

    def test_after_failure(self):
        """途中で止まっても、次の正しい依頼が通る。"""
        self.run_tool('list'); self.home.joinpath('request.json').write_text('{"do": "list", "title": "x", "scene": "\\ud83d", "read": "x"}', encoding='utf-8')
        self.assertIn('書き直してください', self.run_tool('ready', ok=False))
        self.ask(do='list', title='猫', scene='猫 \U0001F431', read='猫'); self.draw()
        p = pathlib.Path(self.styles()[1]['cell']); p.rename(p.with_suffix('.bak')); self.assertIn('見本の絵がありません', self.run_tool('finish', '2', ok=False)); p.with_suffix('.bak').rename(p)
        last = max(int(x.name) for x in (self.home/'runs').iterdir()); (self.home/'runs'/f'{last+1:04}').mkdir()   # 番号を保存する前に止まった形
        self.run_tool('finish', '2'); self.assertIn('picture', self.draw())

    def test_two_talks(self):
        """絵を作っている間に別の依頼が入ったら、先の絵を、あとの依頼の絵としてしまわない。"""
        self.run_tool('finish', '2'); a = pathlib.Path(self.run_tool('ready').strip()).name; self.run_tool('finish', '3')
        self.assertIn('ほかの会話', self.run_tool('store', a, ok=False)); self.assertFalse((self.home/'works').exists()); self.assertIn('_03.png', self.draw())

    @unittest.skipIf(WIN, 'Windows の権限は、形が違う')
    def test_private(self):
        self.run_tool('finish', '2'); mode = lambda p: p.stat().st_mode & 0o777
        self.assertEqual((mode(self.home), mode(self.home/'runs')), (0o700, 0o700)); self.home.chmod(0o755); (self.home/'runs').chmod(0o755)
        self.run_tool('finish', '3'); self.assertEqual((mode(self.home), mode(self.home/'runs')), (0o755, 0o755))

    def test_only_real_pictures(self):
        """Codex の絵の置き場所の外、リンク、絵でない物は受け取らない。"""
        box = self.codex/'generated_images'; box.mkdir(parents=True); Image.new('RGB', (80, 100), 'red').save(self.codex/'out.png'); Image.new('RGB', (80, 100), 'red').save(box/'in.png')
        def take(tid):
            self.run_tool('finish', '2'); d = pathlib.Path(self.run_tool('ready').strip()); (d/'events.jsonl').write_text(json.dumps({'type': 'thread.started', 'thread_id': tid}), encoding='utf-8')
            self.assertIn('絵ができていません', self.run_tool('store', d.name, ok=False)); self.assertFalse((self.home/'works').exists())
        for t in ('..', '.', '', '/', '../..', 'a/..', None, str(self.codex)): take(t)
        t = str(uuid.uuid4()); (box/t).mkdir(); (box/t/'a.png').write_text('secret'); take(t)
        if WIN: return   # Windows のリンクは、作るのに特別な権限が要る
        t = str(uuid.uuid4()); (box/t).mkdir(); (box/t/'a.png').symlink_to(self.codex/'out.png'); take(t)
        t = str(uuid.uuid4()); (box/t).symlink_to(self.codex); take(t)

    def test_old_data(self):
        """前の版の一覧のデータを、そのまま使える。"""
        self.run_tool('list'); p = self.home/'styles.json'; db = json.loads(p.read_text(encoding='utf-8')); (self.home/'boards/001').mkdir(parents=True); cells = {}
        for n in range(1, 17): cells[str(n)] = f'boards/001/{n:02}.jpg'; Image.new('RGB', (864, 1080), 'navy').save(self.home/cells[str(n)])
        db.update(boards=[dict(id=1, title='猫', scene='猫', read='「人物」は猫', cells=cells, h=375, sheet=db['starter_sheet'])], board=1, last_id=1, draft=None); p.write_text(json.dumps(db), encoding='utf-8')
        self.assertEqual(json.loads(self.run_tool('list'))['topic']['title'], '猫'); self.run_tool('finish', '2'); self.draw(); self.assertIn('「人物」は猫', self.seen()[1])

    def test_messages(self):
        self.assertIn('EGARA_FONT の書体がありません', self.run_tool('list', ok=False, EGARA_FONT=str(self.dir/'none.ttf')))
        self.assertIn('用意した依頼がありません', self.run_tool('ready', ok=False)); self.assertIn('用意した依頼がありません', self.run_tool('store', '1', ok=False))
        self.assertIn('number は数字だけ', self.ask(ok=False, do='change', number='2; echo', fix='x', text='x')); self.assertIn('余分な欄', self.ask(ok=False, do='add', name='x', text='x', run='../x'))

    @unittest.skipIf(WIN, 'Windows は、絵を開く道具がいつもある')
    def test_no_viewer(self): self.assertIn('絵の場所: ', self.run_tool('open', 'sheet', ok=False, PATH=str(self.dir)))


if __name__ == '__main__':
    sys.stderr.reconfigure(encoding='utf-8')
    unittest.main(verbosity=2)
