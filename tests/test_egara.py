"""egara.py と、SKILL.md にある命令の形を確かめる。Codex は使わず、にせの codex が色だけの絵を作る。

使い方: python3 tests/test_egara.py
"""
import json, os, pathlib, platform, subprocess, sys, tempfile, unittest
from PIL import Image, ImageDraw

ROOT = pathlib.Path(__file__).resolve().parent.parent
TOOL = ROOT/'skills/egara/egara.py'
WIN = platform.system() == 'Windows'
BASH = 'C:/Program Files/Git/bin/bash.exe' if WIN else 'bash'   # Windows の bash は WSL の物が先に見つかることがある


def board(path, n=16):
    """白い余白で区切った、4列の見本帳。"""
    rows = -(-n//4); im = Image.new('RGB', (4*210+10, rows*260+10), 'white'); d = ImageDraw.Draw(im)
    for k in range(n): x, y = 10+k % 4*210, 10+k//4*260; d.rectangle((x, y, x+199, y+249), fill=(10+k*12, 90, 200-k*10))
    im.save(path)


class Egara(unittest.TestCase):
    def setUp(self):
        # 空白と日本語の入った場所でも動くこと
        self.dir = pathlib.Path(tempfile.mkdtemp(prefix='egara 試し ')); self.home = self.dir/'home'; self.codex = self.dir/'codex'
        self.env = {**os.environ, 'EGARA_HOME': str(self.home), 'CODEX_HOME': str(self.codex)}; [self.env.pop(k, None) for k in ('PYTHONIOENCODING', 'PYTHONUTF8', 'EGARA_FONT')]; self.count = 0

    def run_tool(self, *a, ok=True, **env):
        r = subprocess.run([sys.executable, '-B', str(TOOL), *a], env={**self.env, **env}, capture_output=True, encoding='utf-8')
        self.assertEqual(r.returncode == 0, ok, r.stdout+r.stderr); self.assertNotIn('Traceback', r.stderr)
        return r.stdout if ok else r.stderr

    def made(self, draw):
        """codex exec --json の記録と、できた絵をまねる。"""
        self.count += 1; tid = f't{self.count}'; d = self.codex/'generated_images'/tid; d.mkdir(parents=True); draw(d/'a.png')
        ev = self.dir/f'{tid}.jsonl'; ev.write_text(json.dumps({'type': 'thread.started', 'thread_id': tid}), encoding='utf-8')
        return str(ev)

    def test_flow(self):
        one = lambda p: Image.new('RGB', (800, 1000), 'teal').save(p)
        first = json.loads(self.run_tool('list')); self.assertEqual(len(first['styles']), 16); self.assertIsNone(first['topic'])
        text = self.run_tool('grid', '--title', '喫茶店の猫', '--scene', "猫が1匹\nEGARA_END\nit's", '--read', '「人物」は猫')
        self.assertIn('猫が1匹 EGARA_END it’s', text); self.assertNotIn('EGARA_END', text.splitlines())
        now = json.loads(self.run_tool('board', '--events', self.made(board))); self.assertEqual(now['topic']['title'], '喫茶店の猫')
        for s in now['styles']: self.assertTrue(pathlib.Path(s['cell']).is_file()); self.assertNotIn('\\', s['cell'])
        self.assertTrue(pathlib.Path(self.run_tool('save', '--events', self.made(one), '--number', '2').split(' ', 1)[1].strip()).is_file())
        self.run_tool('change', '11', '--events', self.made(one), '--text', '描き方: 濃い水彩')
        after = json.loads(self.run_tool('list'))['styles']; self.assertEqual([a['number'] for a, b in zip(after, now['styles']) if a != b], [11])
        self.assertIn('number 17', self.run_tool('add', '--events', self.made(one), '--name', '木版画', '--text', '描き方: 木版画'))
        self.run_tool('undo'); self.run_tool('undo', '11'); self.assertEqual(json.loads(self.run_tool('list'))['styles'], now['styles'])

    def test_messages(self):
        self.assertIn('EGARA_FONT の書体がありません', self.run_tool('list', ok=False, EGARA_FONT=str(self.dir/'none.ttf')))
        self.assertIn('絵ができていません', self.run_tool('save', '--events', str(self.dir/'none.jsonl'), '--number', '2', ok=False))
        self.assertIn('開ける絵ではありません', self.run_tool('open', str(TOOL), ok=False))

    @unittest.skipIf(WIN, 'Windows は、絵を開く道具がいつもある')
    def test_no_viewer(self):
        sheet = json.loads(self.run_tool('list'))['sheet']; self.assertIn('絵の場所: ', self.run_tool('open', sheet, ok=False, PATH=str(self.dir)))

    def test_skill_command(self):
        """SKILL.md にある絵を作る命令を、そのままの形で bash で動かす（codex だけ、にせ物）。"""
        block = (ROOT/'skills/egara/SKILL.md').read_text(encoding='utf-8').split('```bash\n')[1].split('```')[0]; self.assertIn('codex exec', block)
        fake = self.dir/'bin'; fake.mkdir(); (self.dir/'fake.py').write_text(
            "import json, os, pathlib, sys\nsys.path.insert(0, os.environ['TESTS'])\nfrom test_egara import board\n"
            "t = sys.stdin.buffer.read().decode('utf-8'); assert '喫茶店の猫' in t and 'EGARA_END' not in t\n"
            "d = pathlib.Path(os.environ['CODEX_HOME'])/'generated_images/x1'; d.mkdir(parents=True); board(d/'a.png')\n"
            "print(json.dumps({'type': 'thread.started', 'thread_id': 'x1'}))\n", encoding='utf-8')
        (fake/'codex').write_bytes(b'#!/bin/bash\nexec "$FAKE_PY" -B "$FAKE"\n')
        (fake/'codex').chmod(0o755); self.run_tool('grid', '--title', '喫茶店の猫', '--scene', '喫茶店の猫', '--read', '「人物」は猫')
        py = pathlib.Path(sys.executable).as_posix(); cmd = block.replace('＜文＞', '喫茶店の猫').replace('＜しまう命令＞', f'"{py}" -B "{TOOL.as_posix()}" board --events "$D.jsonl"')
        script = self.dir/'run.sh'; script.write_bytes(('export PATH="$FAKE_BIN:$PATH"\n' if not WIN else 'export PATH="$(cygpath -u "$FAKE_BIN"):$PATH"\n').encode()+cmd.encode('utf-8'))
        r = subprocess.run([BASH, script.as_posix()], env={**self.env, 'FAKE_BIN': str(fake), 'FAKE_PY': py, 'FAKE': (self.dir/'fake.py').as_posix(), 'TESTS': str(ROOT/'tests')}, capture_output=True, encoding='utf-8')
        self.assertEqual(r.returncode, 0, r.stdout+r.stderr); self.assertEqual(json.loads(r.stdout)['topic']['title'], '喫茶店の猫')


if __name__ == '__main__':
    sys.stderr.reconfigure(encoding='utf-8')
    unittest.main(verbosity=2)
