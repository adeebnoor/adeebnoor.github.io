"""Offline checks for sync_publications.py: python scripts/test_sync_publications.py"""
from sync_publications import AUTHOR, ORCID, merge


def work(number, **extra):
    base = {'id': f'https://openalex.org/W{number}', 'title': f'Paper {number}', 'doi': f'https://doi.org/10.1000/{number}',
            'type': 'article', 'publication_date': '2027-01-01', 'is_retracted': False,
            'primary_location': {'source': {'display_name': 'Journal'}},
            'authorships': [{'author': {'id': 'https://openalex.org/' + AUTHOR}, 'raw_author_name': 'Noor, Adeeb', 'raw_affiliation_strings': []}]}
    return {**base, **extra}


def run(works, record=None):
    catalog, latest = {'works': [{'id': 'W1', 'title': 'Old', 'doi': '10.1000/OLD', 'type': 'article', 'date': '2020'}]}, {'items': []}
    added, _ = merge(works, catalog, latest, '2027-02-01', lambda doi: record or {})
    return added, catalog, latest


mine = {'author': [{'ORCID': 'https://orcid.org/' + ORCID}], 'created': {'date-time': '2027-01-20T00:00:00Z'}}
added, catalog, latest = run([work(2)], mine)
assert added[0]['date'] == '2027-01-20' and catalog['works'][0]['id'] == 'W2' and len(latest['items']) == 1
assert not run([work(2)])[0], 'an unconfirmed article must be left out'
assert not run([work(2, is_retracted=True)], mine)[0] and not run([work(2, type='retraction')], mine)[0]
assert not run([work(1)], mine)[0] and not run([work(3, doi='https://doi.org/10.1000/old')], mine)[0], 'no duplicates'
other = [{**work(2)['authorships'][0], 'raw_author_name': 'A. Noor'}]
assert not run([work(2, authorships=other)], mine)[0]
added, _, latest = run([work(4, type='dataset')])
assert added and not latest['items'], 'datasets go to the catalog only'
print('Publication sync checks passed.')
