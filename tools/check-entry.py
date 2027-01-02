"""정적 사이트의 진입 문서와 로컬 스크립트·스타일시트를 네트워크 없이 확인한다."""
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
        self.has_html = False
        self.in_body = False
        self.has_body_content = False
        self.template_depth = 0
        self.raw_tag = None

    def handle_starttag(self, tag, attrs):
        if tag == "html":
            self.has_html = True
        if tag == "body":
            self.in_body = True
        if self.in_body:
            if tag == "template":
                self.template_depth += 1
            elif tag in {"script", "style"}:
                self.raw_tag = tag
            elif not self.template_depth and tag in {"img", "svg", "video", "audio", "iframe", "canvas", "object", "embed", "input"}:
                self.has_body_content = True
        attrs = dict(attrs)
        if tag == "base" and self.base is None and attrs.get("href") is not None:
            self.base = attrs["href"]
        if tag == "script" and "src" in attrs:
            self.assets.append((self.getpos()[0], attrs["src"] or ""))
        if tag == "link" and "stylesheet" in (attrs.get("rel") or "").lower().split():
            self.assets.append((self.getpos()[0], attrs.get("href") or ""))


    def handle_endtag(self, tag):
        if tag == self.raw_tag:
            self.raw_tag = None
        if tag == "template" and self.template_depth:
            self.template_depth -= 1
        if tag == "body":
            self.in_body = False

    def handle_data(self, data):
        if self.in_body and not self.template_depth and self.raw_tag is None and data.strip():
            self.has_body_content = True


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
    if not document.has_html or not document.has_body_content:
        failures.append(f"{entry} HTML 본문에 표시할 내용이 없음")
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
