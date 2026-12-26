# Students redesign final-state validation.
# Final clean homepage generated-state validation.
# Clean homepage final-state validation.
# Strategy-human-capital-research final validation trigger.
# Post-generation hero thesis validation trigger.
# Final UX state validation trigger.
"""Check public HTML targets and assets before publishing this static portfolio."""
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit
import json
import re

ROOT = Path(__file__).resolve().parents[1]


class Page(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.path, self.ids, self.targets, self.duplicates = path, set(), [], []
        self.feed(path.read_text(encoding='utf-8'))

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if attrs.get('id'):
            if attrs['id'] in self.ids:
                self.duplicates.append(attrs['id'])
            self.ids.add(attrs['id'])
        for key in ('href', 'src', 'poster'):
            if attrs.get(key):
                self.targets.append((tag, attrs[key]))


pages = {p.resolve(): Page(p) for p in ROOT.rglob('*.html') if not any(x in p.parts for x in ('.git','node_modules','audit-artifacts'))}
errors = []
checked = 0
for path, page in pages.items():
    errors.extend(f'{path.relative_to(ROOT)}: duplicate id {id_}' for id_ in page.duplicates)
    for tag, href in page.targets:
        u = urlsplit(href)
        if u.scheme or u.netloc:
            continue
        target = (ROOT / u.path.lstrip('/') if u.path.startswith('/') else path.parent / unquote(u.path)) if u.path else path
        if target.is_dir() or u.path.endswith('/'):
            target /= 'index.html'
        target = target.resolve()
        checked += 1
        if not target.is_file():
            errors.append(f'{path.relative_to(ROOT)}: missing target {href}')
        elif tag == 'a' and u.fragment and target in pages and unquote(u.fragment) not in pages[target].ids:
            errors.append(f'{path.relative_to(ROOT)}: missing anchor {href}')

for path in (ROOT / 'data').glob('*.json'):
    json.loads(path.read_text())
for path in (ROOT / 'portfolio.css', ROOT / 'nav.css'):
    for url in re.findall(r'url\([\"\']?([^\)\"\']+)', path.read_text()):
        if not urlsplit(url).scheme and not (path.parent / url).is_file():
            errors.append(f'{path.name}: missing CSS asset {url}')
art = (ROOT / 'assets/portfolio-art.webp').read_bytes()
if art[:4] != b'RIFF' or art[8:12] != b'WEBP' or int.from_bytes(art[4:8], 'little') + 8 != len(art):
    errors.append('Original portfolio artwork is missing or truncated.')
if errors:
    raise SystemExit('\n'.join(errors))
print(f'Validated {len(pages)} HTML pages, {checked} local references/anchors, JSON and original artwork.')

# Late-stage homepage generators must not overwrite the agreed research identity.
from html import escape
program = json.loads((ROOT / 'data/research-program.json').read_text())
for lang in ('en', 'ar'):
    prefix = 'ar/' if lang == 'ar' else ''
    home = (ROOT / (prefix + 'index.html')).read_text()
    research = (ROOT / (prefix + 'research.html')).read_text()
    assert escape(program[lang]['homeThesis']) in home, f'{lang}: research identity overwritten'
    assert f'href="/{prefix}research.html#research-lineage"' in home, f'{lang}: missing doctoral pathway'
    assert escape(program[lang]['lineageNote']) in research, f'{lang}: missing historical scope distinction'
    for item in program[lang]['timeline']:
        assert escape(item['href'], quote=True) in research, f'{lang}: missing lineage source'
print('Validated bilingual research identity, doctoral sources and historical scope.')

# The public sitemap must contain only discoverable, canonical destinations.
from routes import REDIRECTS
from localize_site import public_path
from xml.etree import ElementTree as ET
ns='{http://www.sitemaps.org/schemas/sitemap/0.9}'
site=ET.parse(ROOT/'sitemap.xml').getroot()
locs=set()
for item in site.findall(ns+'url'):
    path=urlsplit(item.findtext(ns+'loc')).path
    assert path not in locs and re.fullmatch(r'20\d\d-\d\d-\d\d',item.findtext(ns+'lastmod') or ''),path
    locs.add(path)
    doc=(ROOT/(path.lstrip('/')+('index.html' if path.endswith('/') else ''))).read_text()
    assert doc.count('property="og:image"')==1 and re.search(r'property="og:image" content="https://adeebnoor.github.io/assets/[^"]+\.jpg"',doc),path
    assert 'visitor-count.js' not in doc and 'hreflang="en"' in doc and 'hreflang="ar"' in doc,path
    assert 'Research · Advisory · Ventures' not in doc and 'الأبحاث · الاستشارات · المشاريع' not in doc,path
    if path.split('/')[-1] not in ('academic-cv.html','research.html','publications.html','teaching.html','students.html','funders.html','phd.html'):
        assert 'arnoor@kau.edu.sa' not in doc and 'mailto:adeeb.noor@gmail.com' in doc,path
posts=json.loads((ROOT/'data/linkedin-posts.json').read_text())
works=json.loads((ROOT/'data/public-works.json').read_text())
newest=sorted((w for w in works['works'] if w['type']=='article' and w['doi']),key=lambda w:w['date'].replace('-','').ljust(8,'0'),reverse=True)[:3]
for ar in (False,True):
    base = ROOT/('ar' if ar else '')
    for name,(page,anchor) in REDIRECTS.items():
        dest=public_path(page,ar)
        assert public_path(name,ar) not in locs and dest in locs,name
        doc=(base/name).read_text()
        assert f'rel="canonical" href="https://adeebnoor.github.io{dest}"' in doc
        assert f'http-equiv="refresh" content="0;url={dest}'+('#'+anchor if anchor else '')+'"' in doc
    home=(base/'index.html').read_text()
    assert home.count('class="polish-quote"')==4 and home.index('Hussam Al-Baz')<home.index('Michel Dumontier')
    assert 'Michel Dumontier' in (base/'research.html').read_text()
    assert 'Hussam Al-Baz' in (base/'impact.html').read_text()
    assert 'id="posts-archive"' not in home and home.count('class="t-post"')==3
    assert home.count('class="field-paper"')==3 and all(home.count(escape(w['doi']))==1 for w in newest)
    archive=(base/'linkedin.html').read_text()
    assert archive.count('data-entry=')==len(posts['posts']) and 'noindex,follow' in archive
    assert all(escape(p['url']) in archive for p in posts['posts'])
    assert (base/'publications.html').read_text().count('data-entry=')==len(works['works'])
    stories=json.loads((ROOT/'data/paper-stories.json').read_text())
    assert set(stories)<={w['id'] for w in works['works']}
    assert (base/'publications.html').read_text().count('class="paper-story"')==len(stories)
print('Checked',len(locs),'canonical URLs, bilingual redirects, selected work, recommendations and both complete archives.')
