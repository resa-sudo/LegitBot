"""Check local Markdown/HTML references and own-repository document links, offline."""
import re
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
REPO = 'https://github.com/resa-sudo/LegitBot/'


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []
        self.ids = set()

    def handle_starttag(self, tag, attrs):
        for key, value in attrs:
            if key in {'href', 'src'} and value:
                self.links.append(value)
            if key == 'id':
                self.ids.add(value)


def main():
    errors = []
    checked = 0
    files = [*ROOT.glob('*.md'), *ROOT.glob('docs/**/*.md'), *ROOT.glob('site/*.html')]
    for source in files:
        content = source.read_text(encoding='utf-8')
        if source.suffix == '.html':
            parser = Links()
            parser.feed(content)
            links = parser.links
        else:
            # Ignore code fences so illustrative paths do not become false links.
            content = re.sub(r'```.*?```', '', content, flags=re.S)
            links = re.findall(r'!?\[[^\]]*\]\(([^\s)]+)(?:\s+"[^"]*")?\)', content)
        for link in links:
            if link.startswith(REPO + 'blob/'):
                # This repository deliberately uses one slash-containing feature ref.
                match = re.match(re.escape(REPO) + r'blob/(?:feat/portfolio-ready-mvp|main)/(.+)', link)
                if not match:
                    continue
                target = ROOT / unquote(urlsplit(match.group(1)).path)
            elif urlsplit(link).scheme or link.startswith('//'):
                continue
            else:
                parsed = urlsplit(link)
                target = source.parent / unquote(parsed.path) if parsed.path else source
                if source.suffix == '.html' and not parsed.path and parsed.fragment and parsed.fragment not in parser.ids:
                    errors.append(f'{source.relative_to(ROOT)}: missing anchor {link}')
            checked += 1
            if not target.exists():
                errors.append(f'{source.relative_to(ROOT)}: missing target {link}')
    for error in errors:
        print(error)
    print(f'{checked} local/repository references checked; {len(errors)} errors. External sites are not requested.')
    return bool(errors)


if __name__ == '__main__':
    raise SystemExit(main())
