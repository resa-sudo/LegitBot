"""Build a self-contained HTML demo that opens directly without Python or a server."""
import base64
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]


def build():
    site = ROOT / 'site'
    html = (site / 'index.html').read_text(encoding='utf-8')
    css = (site / 'styles.css').read_text(encoding='utf-8')
    font = base64.b64encode((site / 'assets/manrope.ttf').read_bytes()).decode('ascii')
    css = css.replace('assets/manrope.ttf', 'data:font/ttf;base64,' + font)
    zones = (site / 'zones.mjs').read_text(encoding='utf-8').replace('export const zones', 'const zones')
    reducer = (site / 'demo.mjs').read_text(encoding='utf-8')
    reducer = reducer.replace("import { zones } from './zones.mjs';", '').replace('export { zones };', '').replace('export function ', 'function ')
    app = (site / 'app.js').read_text(encoding='utf-8')
    app = app.replace("import {zones,initialState,transition,counts} from './demo.mjs';", '')
    html = html.replace('<link rel="stylesheet" href="styles.css">', '<style>' + css + '</style>')
    html = html.replace('<script type="module" src="app.js"></script>', '')
    # SVG is text: normalize checkout line endings before embedding its bytes.
    favicon = base64.b64encode((site / 'favicon.svg').read_text(encoding='utf-8').encode('utf-8')).decode('ascii')
    html = html.replace('href="favicon.svg"', 'href="data:image/svg+xml;base64,' + favicon + '"')
    html = html.replace('</body>', '<script>\n' + zones + '\n' + reducer + '\n' + app + '\n</script>\n</body>')
    return html


if __name__ == '__main__':
    if '--check' in sys.argv:
        target = ROOT / 'site/standalone.html'
        if not target.exists() or target.read_text(encoding='utf-8') != build():
            raise SystemExit('Standalone drifted: run python scripts/bundle_demo.py')
        print('Standalone demo matches source.')
        raise SystemExit(0)
    target = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / 'site/standalone.html'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(build(), encoding='utf-8')
    print(f'Built standalone demo: {target.name}')
