"""Validate the static reader, media references, and embedded offline resources.

Run before deployment: python scripts/verify_book.py
Optionally check the running site: python scripts/verify_book.py --url http://127.0.0.1:5500/
"""
from argparse import ArgumentParser
from html.parser import HTMLParser
import json
from pathlib import Path
import re
from urllib.parse import unquote, urljoin, urlsplit
from urllib.request import urlopen
import xml.etree.ElementTree as ET


ROOT = Path(__file__).resolve().parents[1]


def read_json(path):
    return json.loads(path.read_text(encoding='utf-8'))


class Page(HTMLParser):
    def __init__(self, source):
        super().__init__()
        self.meta = {}
        self.references = []
        self.sections = []
        self.feed(source)

    def handle_starttag(self, tag, attributes):
        attrs = dict(attributes)
        if tag == 'meta':
            self.meta[attrs.get('name')] = attrs.get('content')
        if tag == 'section':
            self.sections.append(attrs)
        self.references.extend(attrs[key] for key in ('src', 'href') if attrs.get(key))


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('--url', help='Optional local HTTP server to verify')
    args = parser.parse_args()
    reached = set()

    def require(path):
        path = path.resolve()
        assert path.is_relative_to(ROOT), f'Reference escapes the reader: {path}'
        assert path.is_file(), f'Missing file: {path.relative_to(ROOT)}'
        # Deployment hosts are case-sensitive even when the local filesystem is not.
        relative = path.relative_to(ROOT)
        parent = ROOT
        for part in relative.parts:
            assert part in {child.name for child in parent.iterdir()}, f'Incorrect filename case: {relative}'
            parent /= part
        reached.add(path)
        return path

    def require_url(url, directory):
        parts = urlsplit(url)
        if not parts.scheme and not parts.netloc and parts.path:
            require(directory / unquote(parts.path))

    config = read_json(require(ROOT / 'assets/config.json'))
    version = config['bundleVersion']
    pages = read_json(require(ROOT / 'content/pages.json'))
    toc = read_json(require(ROOT / 'content/toc.json'))
    assert len({p['section_id'] for p in pages}) == len(pages), 'Duplicate section IDs'
    assert len({p['href'] for p in pages}) == len(pages), 'Duplicate page URLs'
    by_id = {p['section_id']: p for p in pages}
    for item in toc:
        assert by_id[item['section_id']]['href'] == item['href'], f'Incorrect TOC entry: {item}'

    for position, page in enumerate(pages, start=1):
        path = require(ROOT / page['href'])
        source = path.read_text(encoding='utf-8')
        parsed = Page(source)
        assert parsed.meta['title-id'] == page['section_id'], path.name
        assert parsed.meta['page-section-id'] == str(position), path.name
        assert any(s.get('data-section-id') == page['section_id'] for s in parsed.sections), path.name
        for url in parsed.references:
            require_url(url, path.parent)
        for script in ('base.bundle.local', 'offline-preloader'):
            assert f'{script}.js?v={version}' in source, f'Stale runtime cache key: {path.name}'
        for asset in ('reader-ui.css', 'reader-layout.css', 'mobile-sheet-drag.css', 'mobile-sheet-drag.js'):
            assert source.count(f'assets/{asset}') == 1, f'Responsive asset missing/duplicated: {path.name}'
        assert '<script async src="./assets/offline-preloader.js' not in source
        if args.url:
            with urlopen(urljoin(args.url.rstrip('/') + '/', page['href']), timeout=15) as response:
                served = Page(response.read().decode('utf-8'))
                assert served.meta == parsed.meta, f'Server returned a different page: {path.name}'

    assert Page((ROOT / pages[0]['href']).read_text(encoding='utf-8')).sections[0]['data-section-type'] == 'front_cover'
    assert Page((ROOT / pages[-1]['href']).read_text(encoding='utf-8')).sections[0]['data-section-type'] == 'back_cover'

    media_count = 0
    for language in config['languages']['available']:
        localized = ROOT / 'content/i18n' / language
        require(ROOT / 'assets/interface_translations' / language / 'interface_translations.json')
        for name in ('texts', 'audios', 'videos', 'images', 'glossary', 'timecode/timecode_output'):
            require(localized / f'{name}.json')
        videos = read_json(localized / 'videos.json')
        assert set(videos) == {f'video-{n}' for n in range(1, len(pages) + 1)}, language
        for name, folder in (('audios', 'audio'), ('videos', 'video')):
            for filename in read_json(localized / f'{name}.json').values():
                require(localized / folder / filename)
                media_count += 1

    css_pattern = re.compile(r'url\(\s*[\"\']?([^\)\"\']+)[\"\']?\s*\)')
    for path in list(reached):
        if path.suffix == '.css':
            for url in css_pattern.findall(path.read_text(encoding='utf-8')):
                require_url(url.strip(), path.parent)
    runtime = (ROOT / 'assets/base.bundle.local.js').read_text(encoding='utf-8')
    assert 'sourceMappingURL=data:' not in runtime, 'Debugging source map still embedded'
    for url in re.findall(r'[\"\'](\./assets/[^\"\'\n]+)[\"\']', runtime):
        require_url(url, ROOT)
    for filename in ('drop.mp3', 'error.mp3', 'reset.mp3', 'success.mp3', 'validate_success.mp3'):
        assert filename in runtime
        require(ROOT / 'assets/sounds' / filename)
    webmanifest = ROOT / 'assets/favicon_io/site.webmanifest'
    for icon in read_json(require(webmanifest))['icons']:
        require_url(icon['src'], webmanifest.parent)

    preloader = (ROOT / 'assets/offline-preloader.js').read_text(encoding='utf-8')
    embedded = json.loads(re.search(r'  var INLINE = (.*);\n', preloader)[1])
    for key, payload in embedded.items():
        path = require(ROOT / key.removeprefix('./'))
        actual = read_json(path) if path.suffix == '.json' else path.read_text(encoding='utf-8')
        assert payload == actual, f'Stale offline resource: {key}'
    assert all('./' + page['href'] in embedded for page in pages)

    # Retain repository maintenance files and the existing LMS manifest as source.
    support = {'AGENTS.md', '.gitignore', '.nojekyll', 'imsmanifest.xml', 'content/video-import-metadata.json'}
    orphaned = []
    for path in ROOT.rglob('*'):
        relative = path.relative_to(ROOT)
        if not path.is_file() or relative.parts[0] in ('.git', '.github', 'scripts'):
            continue
        if relative.as_posix() in support:
            continue
        if path.resolve() not in reached:
            orphaned.append(relative.as_posix())
    assert not orphaned, f'Unlinked deployment files: {orphaned}'
    manifest = ET.parse(ROOT / 'imsmanifest.xml')
    for element in manifest.iter():
        if element.tag.endswith('}file'):
            assert (ROOT / element.attrib['href']).is_file(), f'Stale existing LMS file entry: {element.attrib}'

    print(f'PASS: {len(pages)} pages, {media_count} audio/video mappings, and {len(embedded)} offline resources.')
    print(f'PASS: all reader references resolve; no unlinked deployment files. Bundle {version}.')
    if args.url:
        print(f'PASS: every reader page is served correctly by {args.url}')


if __name__ == '__main__':
    main()
