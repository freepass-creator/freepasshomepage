"""정적 사이트가 배포할 HTML의 로컬 스크립트·스타일시트를 네트워크 없이 확인한다."""
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urljoin, urlsplit

ORIGIN = "https://static-check.invalid/"


class Entry(HTMLParser):
    def __init__(self):
        super().__init__()
        self.assets = []
        self.base = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "base" and self.base is None and attrs.get("href") is not None:
            self.base = attrs["href"]
        if tag == "script" and "src" in attrs:
            self.assets.append((self.getpos()[0], attrs["src"] or ""))
        if tag == "link" and "stylesheet" in (attrs.get("rel") or "").lower().split():
            self.assets.append((self.getpos()[0], attrs.get("href") or ""))


def verify(root, entry):
    page = (root / entry).resolve()
    page.relative_to(root)
    document = Entry()
    document.feed(page.read_text(encoding="utf-8-sig"))
    document.close()
    url = urljoin(ORIGIN, page.relative_to(root).as_posix())
    base = urljoin(url, document.base or "")
    checked = 0
    failures = []
    for line, reference in document.assets:
        target = urlsplit(urljoin(base, reference.strip()))
        if not reference.strip() or reference.strip().startswith(("#", "?")):
            failures.append(f"{entry}:{line} 파일 경로 없음")
            continue
        if (target.scheme, target.netloc) != ("https", "static-check.invalid"):
            continue
        parts = Path(unquote(target.path).lstrip("/")).parts
        current = root
        for name in parts:
            # 운영 서버와 같은 대소문자를 확인한다.
            if name in (".", "..") or not current.is_dir() or not any(p.name == name for p in current.iterdir()):
                break
            current = (current / name).resolve()
            if not current.is_relative_to(root):
                break
        else:
            if current.is_file() and current.stat().st_size:
                checked += 1
                continue
        failures.append(f"{entry}:{line} 로컬 파일 확인 필요 · {reference}")
    return checked, failures


if __name__ == "__main__":
    root = Path.cwd().resolve()
    total = 0
    issues = []
    for entry in sys.argv[1:] or ["index.html"]:
        count, failures = verify(root, entry)
        total += count
        issues.extend(failures)
    for issue in issues:
        print(issue, file=sys.stderr)
    print(f"로컬 스크립트·스타일시트 참조 {total}건 확인, 실패 {len(issues)}건")
    sys.exit(bool(issues))
