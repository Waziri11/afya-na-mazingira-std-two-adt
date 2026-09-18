"""Refresh the reader's embedded resources from the current files on disk."""
import json
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def main():
    preloader = ROOT / 'assets/offline-preloader.js'
    source = preloader.read_text(encoding='utf-8')
    match = re.search(r'  var INLINE = (.*);\n', source)
    if not match:
        raise RuntimeError('Cannot find the offline resource table')
    previous_resources = json.loads(match[1])
    pages = json.loads((ROOT / 'content/pages.json').read_text(encoding='utf-8'))
    page_keys = ['./' + page['href'] for page in pages]
    # Retire removed resources and legacy navigation fragments from the cache.
    retained_keys = [
        key for key in previous_resources
        if (ROOT / key.removeprefix('./')).is_file()
        and (not key.endswith('.html') or key in page_keys)
    ]
    keys = list(dict.fromkeys([*retained_keys, *page_keys]))
    resources = {}
    for key in keys:
        path = ROOT / key.removeprefix('./')
        text = path.read_text(encoding='utf-8')
        resources[key] = json.loads(text) if path.suffix == '.json' else text
    payload = json.dumps(resources, ensure_ascii=False, separators=(',', ':'))
    preloader.write_text(source[:match.start(1)] + payload + source[match.end(1):], encoding='utf-8')
    print(f'Rebuilt {len(resources)} offline resources for {len(pages)} reader pages.')


if __name__ == '__main__':
    main()
