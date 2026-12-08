# egara

![朝の市場の果物屋を16の絵柄で描いた一覧と、2番の劇場アニメを選んで仕上げた絵](images/example.jpg)

## 絵柄を見て、番号で選ぶ
Claude Code で絵を作るスキルです。
「朝の市場の果物屋の絵がほしい」と頼むと、その題材を16の絵柄（アニメ10種と、水彩や刺しゅうなど6種）で描いた一覧が出ます。
番号を返すと、そのコマをもとに、大きな1枚に仕上げます。

## 要る物
- Claude Code
- Codex CLI と、そのログイン。絵は Codex に入っている画像生成で作るので、Codex の利用枠が減ります。一覧は16種ごとに1枚（17種なら2枚）、仕上げ・変更・追加も1枚ずつ作ります。失敗して作り直すと、その分も減ります
- Python 3.9 以上と Pillow（一覧を切り分けて、番号と名前を入れるため）

## 使う PC ごとの準備
自分の PC の所だけ見てください。`irm … | iex` と `curl … | bash`（`sh`）は、インストーラーをダウンロードして、すぐに動かす命令です。どれも、[Claude Code の公式の説明](https://code.claude.com/docs/en/setup)と [Codex の公式のリポジトリ](https://github.com/openai/codex)に書いてある命令です。先に中身を見たい人は、命令の中の URL をブラウザで開いてください。Claude Code と Codex にログインしたあと、どの PC でも、下の「入れ方」に進みます。

### Mac
1. [Claude Code](https://code.claude.com/docs/en/setup) と [Codex CLI](https://github.com/openai/codex) を入れる
2. ターミナルで次を打つ

```bash
python3 -m pip install pillow
codex login
```

- 絵が開く場所：プレビューなど、いつもの画像ビューア
- うまくいかないとき：`externally-managed-environment` と出たら、Claude Code に「このスキルで使う Pillow を、この Mac に合う方法で入れて」と頼む

### Windows
WSL を使わず、Windows にそのまま入れる形がおすすめです。Claude Code も Codex も、公式にこの形で動かせます。このスキルの命令は Git Bash で動くので、Git for Windows も入れます。

1. PowerShell で、次を1行ずつ打つ

```powershell
winget install --id Git.Git -e --source winget
winget install 9NQ7512CXL7T -e
irm https://claude.ai/install.ps1 | iex
powershell -ExecutionPolicy ByPass -c "irm https://chatgpt.com/codex/install.ps1 | iex"
```

上から、Git for Windows、Python（公式の Python install manager）、Claude Code、Codex CLI です。

2. PowerShell を開き直して、次を打つ

```powershell
python -m pip install pillow
codex login
```

- 絵が開く場所：フォトなど、いつもの画像ビューア
- うまくいかないとき：`python` でストアが開いたら、Windows の設定で「アプリ実行エイリアス」を探し、「Python (default)」をオンにする。Claude Code が Git Bash を見つけられないときは、[公式の説明](https://code.claude.com/docs/en/setup#set-up-on-windows)のとおりに Git Bash の場所を設定する

ふだん WSL2 の中で Claude Code を使っている人は、下の Linux の手順を WSL2 の中で打ちます。

### Linux（Ubuntu・Debian）
```bash
sudo apt install git curl python3-pil fonts-noto-cjk bubblewrap xdg-utils
curl -fsSL https://claude.ai/install.sh | bash
curl -fsSL https://chatgpt.com/codex/install.sh | sh
codex login
```

`fonts-noto-cjk` は一覧に日本語の名前を入れるため、`bubblewrap` は Codex を読み取りだけで動かすために入れます。

- 絵が開く場所：いつもの画像ビューア。画面のないサーバーや WSL2 で開けないときは、Claude が絵の場所を伝えるので、そのファイルを開く
- うまくいかないとき：「日本語の書体が見つかりません」と出たら、`fonts-noto-cjk` が入っているかを見る。ほかの Linux では、日本語の書体のファイルの場所を、環境変数 `EGARA_FONT` に入れる。ブラウザが開かずログインできないときは、`codex login --device-auth` を使う

### 確かめた範囲
- Mac：頼む所から絵の仕上げまで動きました（Claude Code 2.1.339、codex-cli 0.174.0、Python 3.14.7、Pillow 12.3.0）
- Windows と Linux：一覧を切り分けて番号を入れる道具（`egara.py`）と、絵を作る命令の形を、GitHub の[自動テスト](https://github.com/mochi-skills/egara/actions)で動かします。結果はリンク先で見られます。テストでは Codex の代わりに、にせの絵を使います
- Windows と Linux で Codex が絵を作る所は、自分の PC での最初の1回が確かめになります。まず「喫茶店の猫の絵がほしい」と頼んでみてください。止まったら、出た文をそのまま Claude Code に貼って「直し方を教えて」と頼むか、[Issues](https://github.com/mochi-skills/egara/issues) に、PC の種類と出た文を書いてください（名前や鍵が入っていないかを見てから）

## 入れ方
入れるのは、最初の1回だけです。取ってくるのに使ったフォルダ（`egara`）が残ることがありますが、入れたあとは消しても動きます。

### どのフォルダでも使う（おすすめ）
Claude Code を開き、このリポジトリの場所を渡して「このスキルを、どのフォルダでも使えるように入れて」と言います。`~/.claude/skills/egara` に入ります。入れたあと、Claude Code を開き直します。

手で入れるときは、次を打ちます（Windows では Git Bash で打ちます）。

```bash
git clone https://github.com/mochi-skills/egara
mkdir -p ~/.claude/skills
cp -R egara/skills/egara ~/.claude/skills/
```

`~/.claude/skills` に置いたスキルは、その PC のどのフォルダでも使えると、[Claude Code の公式の説明](https://code.claude.com/docs/en/skills)にあります。Windows では `~/.claude` は `%USERPROFILE%\.claude` のことです。Mac では、Claude Code に頼む入れ方で、番号を返して絵が仕上がる所まで確かめました。入れたのに始まらないときは、下の「うまくいかないとき」を見てください。クラウドで動く Claude Code では読みこまれません。

### 1つのフォルダだけで使う
使いたいフォルダで Claude Code を開き、このリポジトリの場所を渡して「このスキルを、このフォルダに入れて」と言います。そのフォルダの `.claude/skills/egara` に入ります。入れたあと、Claude Code を開き直します。この入れ方は、GitHub の URL を渡して入ることも含めて、`claude -p` で確かめました。

手で入れるときは、使いたいフォルダで次を打ちます（Windows では Git Bash で打ちます）。

```bash
git clone https://github.com/mochi-skills/egara
mkdir -p .claude/skills
cp -R egara/skills/egara .claude/skills/
```

## 使い方
いつものように Claude Code を開いて、「〇〇の絵がほしい」と言います。特別な起動の命令は要りません。1つのフォルダだけに入れたときは、そのフォルダで開きます。

| 言うこと | 起きること |
|---|---|
| 「朝の市場の果物屋の絵がほしい」 | その題材で16の絵柄の一覧を作る。番号を返すと、1枚に仕上げる |
| 「10番で、公園を走る犬の絵」 | 一覧を作らず、10番の絵柄で1枚作る |
| 「11番をもっと濃く」 | 11番だけを作り直す。次の題材にも効く |
| 「版画っぽいのを足して」 | 17番として足す。次の題材の一覧にも入る |
| 「戻して」 | 最後の変更か追加を取り消す |

かかった時間は、一覧が141〜193秒、番号を返してから絵ができるまでが58〜84秒でした（どちらも5つの題材）。時間は、使う環境や混みぐあいで変わります。見本の絵を16コマに切り分けられないときは、自動で1回作り直します。作り直しが入ったときは、一覧に290秒かかりました。17種で一覧を作ったときは、2回に分けて作るので207秒でした。

### 絵柄
- アニメ：テレビアニメ、劇場アニメ、昔のセル画、レトロSF、少年バトル、少女まんが風、ちびキャラ、絵本風アニメ、ラフな作画、3Dアニメ
- そのほか：水彩、油絵、ドット絵、白黒漫画、切り紙、刺しゅう

アニメの10種は、選びやすくするための呼び名で、正式な分類ではありません。ほかの絵柄も「鉛筆を足して」「ステンドグラスを足して」のように、言葉で足せます。

### 知っておくこと
- 仕上げで、一覧のコマから色や細部が変わることがあります
- 絵を作るのは、1つの会話ずつにしてください。依頼のファイルと一覧は1つだけなので、2つの会話で同時に頼むと、題材や絵が入れ替わることがあります。絵を作っている間に別の会話が頼んだときは、取り違えないように、先の絵をしまわずに止めます
- 変更したあとに別の題材の一覧を作り、そこで「戻して」と言うと、描き方は戻りますが、今の一覧のその番号の絵は変わりません

## 絵が出る場所
- いつもの画像ビューアに、別のウィンドウで開きます。開けないときは、Claude が絵の場所を伝えます
- Remote Control につないでいるときは、スマホの Claude の会話に一覧が出ました

## 確認の画面について
設定によって、次の確認が出ます。
1. はじめて開くフォルダでは、Claude Code が、そのフォルダを信頼するかを聞きます
2. 普通の言葉で頼むと、スキルを始めてよいかの確認が出ることがあります。許可すると続きます。確認を減らしたいときは、`/egara 喫茶店の猫の絵がほしい` と打って始めてみてください（`claude -p` の default の設定では、この確認が出ませんでした）
3. 一覧・変更・追加のときと、番号を言って直接頼んだとき（「10番で、公園を走る犬の絵」）に、依頼のファイル（`request.json`）を書く確認が出ます。**何を描くかは、この確認の中身で見られます**。ただし、見えるのは Codex に送る文の一部です。送るときに、保存してある描き方の文と、決まった文が足されます
4. 絵を作るたびに、Codex の命令の確認が出ます。この命令は、先に許可していません。命令はいつも同じ文で、何を描くかは入っていません。上の依頼のファイルから作った文を、Codex に渡します
5. スマホやブラウザの会話に絵を送るときに、送ってよいかの確認が出ます（対話の画面の default の設定で、一覧を送るときに出ました）

`egara.py` は、一覧を出す、仕上げの用意をする、戻す、画像ビューアで開く、できた絵をしまう道具です。スキルが始まった番だけ、先に許可してあります。次の返事からは、設定によって確認が出ます。番号を返したあとは、仕上げの用意（`finish 2` など）と、Codex の命令の2つです。仕上げは番号だけで頼むので、依頼のファイルの確認はありません。一覧を作ったときの題材と、保存してある描き方の文から、道具が文を作ります。

Codex に渡した文の全文は、あとからでも、置き場所の `runs/番号/prompt.txt` で見られます。

## うまくいかないとき
- 絵ができない：`codex login status` で、Codex にログインしているかを見る。`--ignore-user-config` か `--ignore-rules` が使えないと出たら、Codex CLI を新しくする。Codex の `config.toml` で、つなぎ先やログインの保存方法を変えている人は、その設定が使われないので、絵ができないことがある
- 一覧が出ない：`python3 -c "import PIL; print(PIL.__version__)"` で、Pillow が入っているかを見る。なければ、「使う PC ごとの準備」のとおりに入れる。Windows では `python3` を `python` に替える
- スキルが始まらない：`~/.claude/skills/egara/SKILL.md` があるかを見る。1つのフォルダだけに入れたときは、そのフォルダの `.claude/skills/egara/SKILL.md` を見て、そのフォルダで Claude Code を開いているかも確かめる。ファイルがあれば、Claude Code を開き直す

## 安全に使うために
- 知らない人が書いた文を、そのまま題材に貼らないでください。文の中に、絵と関係のない指示が混ざっていることがあります。描きたい物を、自分の言葉で頼むのが安全です
- 題材や描き方の文は、シェルの命令の中に書かず、ファイルで渡す作りにしてあります。文に混ざった記号や命令が、パソコンの命令として動かないようにするためです。命令に見える文を全部の欄に入れても動かないことを、自動テストで確かめています。ただ、Claude が手順を守らず、自分で別の命令を書くことまでは防げません
- Claude と Codex には、題材に混ざった指示に従わないように決めてあります。ただ、AI が細工された文にだまされることまでは、必ず防げるわけではありません
- Codex は、ファイルを書きかえない設定（`read-only`）で動かします。PC の中のファイルを読むことまでは止めません。Codex の自分用の設定（`config.toml`。MCP の設定など）は読みこまずに動かします（`--ignore-user-config`）。命令を先に許可しておく規則（`~/.codex/rules` など）も読みこみません（`--ignore-rules`）。規則に合う命令が、`read-only` の外で動くのを防ぐためです
- 確認の画面が出たら、依頼のファイルと命令の中身を見てから許可してください。頼んだ絵と関係のないことが書いてあれば、許可しないでください

## 外に送る物
- 頼んだ言葉と会話は、Claude Code から Anthropic に送られます
- 組み立てた文と、参照に使う一覧のコマの絵は、Codex から OpenAI に送られます
- できた一覧と絵を、スマホやブラウザでも見られるように、Claude の会話に送ることがあります
- `egara.py` は、外と通信しません

## 置き場所
一覧と、できた絵は `~/.local/share/egara16/` に入ります。環境変数 `EGARA_HOME` で変えられます。前の見本と前の一覧は消しません。依頼のファイル、Codex に渡した文、参照の絵、Codex の記録は、その中の `runs/` に残ります。Mac と Linux では、新しく作る置き場所と `runs/` を、自分だけが読める権限にします。もうある置き場所の権限は変えません。Codex が作った元の絵は `~/.codex/generated_images/` に残ります（環境変数 `CODEX_HOME` を決めているときは、そちらの `generated_images/`）。

## 消し方
1. `~/.claude/skills/egara` を消す。1つのフォルダだけに入れたときは、そのフォルダの `.claude/skills/egara` を消す
2. 一覧とできた絵もいらなければ、`~/.local/share/egara16` を消す

## ライセンス
MIT License です（[LICENSE](LICENSE)）。見本の絵は AI で作った物で、コードと同じ条件で使えます。
