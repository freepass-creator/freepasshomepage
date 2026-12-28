"""freepasserp.com CI 를 AI 스튜디오에서 받아 홈페이지 자리에 맞춘다. 실행: python -X utf8 tools/freepass-ci.py
스튜디오 원본은 둘레 여백이 없다. 지난 로고(v15)와 같은 크기의 바탕(높이 358, 글자 밑선 254)에 앉혀 화면 배치를 그대로 쓴다."""
import json, pathlib, re, urllib.request
OUT = pathlib.Path(__file__).resolve().parent.parent / "assets" / "brand"
get = lambda u: urllib.request.urlopen(u).read().decode("utf-8")
cur = json.loads(get("https://freepass-ai-studio.vercel.app/api/current?id=freepasserp"))
ver = cur["version"].replace(".", "")
def fit(kind, width, top, title, name, recolor=None):
    s = get(cur["files"][kind + ".svg"]["url"])
    w = float(re.search(r'viewBox="0 0 ([\d.]+)', s)[1])
    body = re.search(r"</title>(.*)</svg>", s, re.S)[1]
    if recolor: body = re.sub(r'fill="#[0-9A-F]{6}"', f'fill="{recolor}"', body)
    (OUT / f"freepasserp-{ver}-{name}.svg").write_text(
        f'<svg xmlns="http://www.w3.org/2000/svg" role="img" viewBox="0 0 {width} 358" width="{width}" height="358"><title>{title}</title>'
        f'<g transform="translate(0 {top}) scale({width / w:.6f})">{body}</g></svg>\n', encoding="utf-8", newline="\n")
fit("en", 1990, 59, "freepasserp.com", "en")
fit("en", 1990, 59, "freepasserp.com", "en-white", "#FFFFFF")
fit("ko", 1943, 63, "프리패스이알피닷컴", "ko")
print(ver, "완료")
