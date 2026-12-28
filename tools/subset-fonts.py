"""홈페이지 글꼴 줄이기 — 문구를 바꾼 뒤 한 번 돌린다.

본문(프리패스 내용체 400·600·700)과 제목(프리패스 제목체 800)에서 페이지에 쓰인 글자만 남겨
assets/fonts/ 에 woff2 로 둔다. 외부 글꼴 조각을 수십 개 받는 대신 작은 파일 넷으로 첫 화면을 빠르게 하려는 것.
필요: python -m pip install fonttools brotli   /  실행: python tools/subset-fonts.py
점검만: python tools/subset-fonts.py --check  (페이지 글자가 글꼴에 다 있는지, 빠지면 종료 코드 1)
"""
import pathlib, subprocess, sys, tempfile, urllib.request
sys.stdout.reconfigure(encoding="utf-8")

ROOT = pathlib.Path(__file__).resolve().parent.parent
BASE = "https://freepass-ai-studio.vercel.app/assets/"
SRC = {"FreepassText-400": "freepass-text-400.woff2", "FreepassText-600": "freepass-text-600.woff2",
       "FreepassText-700": "freepass-text-700.woff2", "FreepassTitle-800": "freepass-title-800.woff2"}   # AI 스튜디오 글꼴 개발실의 지금 판
PAGES = ["index.html", "privacy.html", "js/main.js"]
EXTRA = "·…—–‘’“”«»→←↗↓✓✕※"

def page_chars(extra=True):
    s = set(chr(c) for c in range(0x20, 0x7F)) | (set(EXTRA) if extra else set())
    for f in PAGES:
        s |= set((ROOT / f).read_text(encoding="utf-8"))
    return {c for c in s if c.isprintable()}


def check():
    from fontTools.ttLib import TTFont
    pc = page_chars(extra=False)
    bad = 0
    for name in SRC:
        cmap = TTFont(ROOT / "assets" / "fonts" / (name + ".woff2")).getBestCmap()
        miss = sorted(c for c in pc if ord(c) not in cmap and not c.isspace())
        print(name, "빠진 글자:", "".join(miss) if miss else "없음")
        bad += any("가" <= c <= "힣" or c.isalnum() for c in miss)   # 원본에 없는 기호는 기기 글꼴로 보인다
    sys.exit(1 if bad else 0)

if "--check" in sys.argv:
    check()

def run(*a):
    subprocess.run([sys.executable, "-m", *a], check=True)

with tempfile.TemporaryDirectory() as t:
    t = pathlib.Path(t)
    pc = page_chars()
    (t / "p.txt").write_text("".join(sorted(pc)), encoding="utf-8")
    for k, u in SRC.items():
        urllib.request.urlretrieve(BASE + u, t / (k + ".src"))
        run("fontTools.subset", str(t / (k + ".src")), f"--text-file={t/'p.txt'}", "--flavor=woff2", "--no-hinting", "--desubroutinize",
            "--layout-features=kern,liga,ccmp,locl,mark,mkmk,rlig,tnum", f"--output-file={ROOT / 'assets' / 'fonts' / (k + '.woff2')}")
    print("완료:", len(pc), "글자")
