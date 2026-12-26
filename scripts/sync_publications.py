"""Add newly indexed works to data/public-works.json and data/latest-research.json.

Usage: python scripts/sync_publications.py [--works saved-openalex-response.json]

Source: the public OpenAlex record of the site owner; Crossref confirms journal
articles. The script only adds records. It never edits or removes one, so manual
corrections stay. A work is added when its author name matches and either its
repository record is under that name, or the article carries the owner's ORCID in
Crossref or a King Abdulaziz University affiliation. Anything else is reported and
left out. Report lines go to sync-report.txt; the exit code is 1 only on failure.
"""
from datetime import datetime, timedelta, timezone
from html import unescape
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import quote
from urllib.request import Request, urlopen
import json
import re
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
CATALOG = ROOT / 'data/public-works.json'
LATEST = ROOT / 'data/latest-research.json'
AUTHOR = 'A5052495689'
ORCID = '0000-0002-8251-1853'
API = f'https://api.openalex.org/works?filter=author.id:{AUTHOR}&per-page=200&sort=publication_date:desc'
KNOWN = {'article', 'data-paper', 'preprint', 'dataset', 'software', 'conference-abstract', 'erratum',
         'conference-paper', 'study-registration', 'dissertation'}
ALIASES = {'review': 'article', 'letter': 'article', 'editorial': 'article', 'other': 'dataset'}
REPOSITORY = {'dataset', 'software', 'study-registration', 'preprint'}
NEWS = {'article': ('Journal article', 'مقالة علمية'), 'data-paper': ('Data paper', 'ورقة بيانات')}


def fetch(url):
    request = Request(url, headers={'User-Agent': 'publication-list-sync/1.0'})
    for wait in (5, 15, 0):
        try:
            with urlopen(request, timeout=40) as response:
                return json.load(response)
        except HTTPError as error:
            if not wait or error.code not in (429, 500, 502, 503, 504):
                raise
            time.sleep(wait)


def crossref(doi):
    try:
        return fetch('https://api.crossref.org/works/' + quote(doi, safe='/'))['message']
    except HTTPError as error:
        if error.code == 404:      # registered elsewhere, for example DataCite
            return {}
        raise


def clean(value):
    return re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', '', unescape(value or ''))).strip()


def norm(title):
    return re.sub(r'\W+', '', title).lower()


def convert(work, lookup=crossref):
    """Return (record, reason); exactly one of them is None."""
    title = clean(work.get('title'))
    kind = ALIASES.get(work.get('type'), work.get('type'))
    if work.get('is_retracted') or kind not in KNOWN or not title or re.match(r'(?i)retract', title):
        return None, f'type {work.get("type")}'
    mine = [a for a in work['authorships'] if (a['author'].get('id') or '').endswith('/' + AUTHOR)]
    if not any({'adeeb', 'noor'} <= set(re.findall(r'\w+', (a.get('raw_author_name') or '').lower())) for a in mine):
        return None, 'author name does not match'
    doi = re.sub(r'^https://doi\.org/', '', work.get('doi') or '')
    if doi and not re.fullmatch(r'10\.[0-9]{4,9}/\S+', doi):
        return None, 'unexpected DOI'
    date = work.get('publication_date') or ''
    if not re.fullmatch(r'\d{4}-\d{2}-\d{2}', date):
        return None, 'no publication date'
    if kind not in REPOSITORY:
        record = lookup(doi) if doi else {}
        orcid = any(a.get('ORCID', '').endswith(ORCID) for a in record.get('author', []))
        kau = any('king abdulaziz univ' in s.lower() for a in mine for s in a.get('raw_affiliation_strings', []))
        if not (orcid or kau):
            return None, 'authorship not confirmed by ORCID or affiliation'
        # Journals without a day are indexed as 1 January; use the DOI registration day of the same year.
        created = (record.get('created') or {}).get('date-time', '')[:10]
        if date.endswith('-01-01') and created[:4] == date[:4]:
            date = created
    source = (work.get('primary_location') or {}).get('source') or {}
    return {'id': work['id'].rsplit('/', 1)[-1], 'title': title, 'doi': doi, 'year': int(date[:4]), 'date': date,
            'type': kind, 'journal': clean(source.get('display_name'))}, None


def news(record):
    kind = NEWS[record['type']]
    venue = record['journal']
    label = 'DOI ' + record['doi']
    return {'id': 'work-' + record['id'].lower(), 'date': record['date'], 'kind': {'en': kind[0], 'ar': kind[1]},
            'title': record['title'], 'venue': venue, 'url': 'https://doi.org/' + quote(record['doi'], safe='/()_.-:'),
            'source': {'en': label, 'ar': label},
            'summary': {'en': f'Published in {venue}.', 'ar': f'منشورة في {venue}.'}, 'featured': False}


def merge(works, catalog, latest, today, lookup=crossref):
    ids = {w['id'] for w in catalog['works']}
    dois = {w['doi'].lower() for w in catalog['works'] if w['doi']}
    titles = {(norm(w['title']), w['type']) for w in catalog['works']}
    shown = {norm(i['title']) for i in latest['items']}
    added, report = [], []
    for work in works:
        doi = re.sub(r'^https://doi\.org/', '', work.get('doi') or '').lower()
        if work['id'].rsplit('/', 1)[-1] in ids or (doi and doi in dois):
            continue
        record, reason = convert(work, lookup)
        if record and not record['doi'] and (norm(record['title']), record['type']) in titles:
            continue
        if not record and reason.startswith('type '):
            continue               # not a kind of work the catalog lists
        if not record:
            report.append(f'Left out {work["id"]}: {reason}')
            continue
        added.append(record)
        report.append(f'Added: {record["title"]} ({record["date"]})')
        if record['type'] in NEWS and record['doi'] and record['journal'] and norm(record['title']) not in shown:
            latest['items'].append(news(record))
            latest['updated'] = today
    if added:
        catalog['works'] = sorted(catalog['works'] + added, key=lambda w: w['date'], reverse=True)
        catalog['date'] = today
        latest['items'].sort(key=lambda i: i['date'].ljust(10, '~'), reverse=True)
    return added, report


def main(argv):
    data = json.loads(Path(argv[1]).read_text()) if argv[:1] == ['--works'] else fetch(API)
    works = data.get('results') or []
    catalog, latest = json.loads(CATALOG.read_text()), json.loads(LATEST.read_text())
    if len(works) < len(catalog['works']) // 2:
        sys.exit(f'OpenAlex returned only {len(works)} works; nothing was changed.')
    if data['meta']['count'] > len(works):
        print('::warning::More works than one page holds; only the newest were checked.')
    today = datetime.now(timezone(timedelta(hours=3))).strftime('%Y-%m-%d')
    added, report = merge(works, catalog, latest, today)
    if added:
        for path, value in ((CATALOG, catalog), (LATEST, latest)):
            path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n')
    (ROOT / 'sync-report.txt').write_text('\n'.join(report) + '\n')
    print('\n'.join(report + [f'{len(added)} new works.']))


if __name__ == '__main__':
    main(sys.argv[1:])
