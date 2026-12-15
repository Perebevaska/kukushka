"""Проверка локальных адресов и прежних ссылок на уроки после сборки."""
from html.parser import HTMLParser
from pathlib import Path
import subprocess
from urllib.parse import unquote, urlsplit

root = Path(__file__).resolve().parents[3]
site = root / 'site'
baseline = 'c785fb0c'
old = subprocess.check_output(['git','ls-tree','-r','--name-only',baseline,'--','site'], cwd=root, text=True)
pages = [f for f in old.splitlines() if f.endswith('.html')]
missing = [f for f in pages if not (root/f).is_file()]
print('Прежние HTML-страницы',baseline,len(pages),'недоступны',missing)


class Links(HTMLParser):
    def handle_starttag(self, tag, attrs):
        for k, v in attrs:
            if k not in ('href','src') or not v:
                continue
            url = urlsplit(v)
            if not url.scheme and not url.netloc and url.path:
                refs.add((f.relative_to(site),unquote(url.path)))


refs = set()
current = list(site.rglob('*.html'))
for f in current:
    parser = Links()
    parser.feed(f.read_text())
    parser.close()
bad = []
for source, link in sorted(refs):
    dest = (site/(link.lstrip('/') if link.startswith('/') else source.parent/link)).resolve()
    if dest.is_dir():
        dest /= 'index.html'
    if not dest.is_relative_to(site) or not dest.is_file():
        bad.append((str(source),link))
print('Страницы',len(current),'пары источник и локальный путь',len(refs),'недоступны',len(bad))
for row in bad[:15]:
    print(*row)
assert not bad and not missing
