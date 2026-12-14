"""Connect Adeeb Lab, now part of the Research & Lab page, to the rest of the site.

Idempotent and marker-delimited, like the other build steps:
- the homepage now links to the lab through the selected publications section;
- a one-line pointer to those projects at the top of Students and Partnerships.
It also removes leftovers of the separate /lab/ page (the About pointer and the
sitemap entry); /lab/ itself is only a redirect to research.html.
"""
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
ORIGIN = 'https://adeebnoor.github.io'

STYLE = ('<style>'
         '.lab-pointer{margin:0 0 20px;padding:12px 16px;border:1px solid #D5DEE2;border-inline-start:4px solid #0F7C78;border-radius:10px;background:#fff}'
         '.lab-pointer a{color:#0F7C78;font-weight:700}'
         '</style>')

POINTER = {
    'en': '<p class="lab-pointer">Current research projects and partnership opportunities are on <a href="/research.html#projects">Research &amp; Lab → Projects</a>.</p>',
    'ar': '<p class="lab-pointer">المشاريع البحثية القائمة وفرص الشراكة في <a href="/ar/research.html#projects">الأبحاث والمختبر ← المشاريع</a>.</p>',
}


def put(source, name, html, anchor, after=True):
    """Insert html between name markers next to anchor (a regex), replacing any earlier copy."""
    start, end = f'<!-- {name}:start -->', f'<!-- {name}:end -->'
    source = re.sub(re.escape(start) + r'.*?' + re.escape(end), '', source, flags=re.S)
    match = re.search(anchor, source)
    if not match:
        raise SystemExit(f'{name}: insertion point not found')
    at = match.end() if after else match.start()
    return source[:at] + start + html + end + source[at:]


def style(source):
    source = re.sub(r'<!-- lab-style:start -->.*?<!-- lab-style:end -->', '', source, flags=re.S)
    return source.replace('</head>', '<!-- lab-style:start -->' + STYLE + '<!-- lab-style:end --></head>', 1)


def main():
    for lang, prefix in (('en', ''), ('ar', 'ar/')):
        for page in ('students.html', 'partnerships.html'):
            path = ROOT / prefix / page
            s = put(path.read_text(encoding='utf-8'), 'lab-pointer', POINTER[lang], r'<main[^>]*>')
            if page == 'partnerships.html':  # full-bleed hero: give the line the page width
                s = s.replace('<!-- lab-pointer:start --><p class="lab-pointer">', '<!-- lab-pointer:start --><div class="wrap" style="padding-top:18px"><p class="lab-pointer">', 1)
                s = s.replace('</p><!-- lab-pointer:end -->', '</p></div><!-- lab-pointer:end -->', 1)
            path.write_text(style(s), encoding='utf-8')
        about = ROOT / prefix / 'about.html'  # the separate Lab "About Adeeb" pointer is retired
        s = re.sub(r'<!-- lab-about:start -->.*?<!-- lab-about:end -->', '', about.read_text(encoding='utf-8'), flags=re.S)
        s = re.sub(r'<!-- lab-style:start -->.*?<!-- lab-style:end -->', '', s, flags=re.S)
        about.write_text(s, encoding='utf-8')

    sitemap = ROOT / 'sitemap.xml'
    s = sitemap.read_text(encoding='utf-8')
    entry = f'<url><loc>{ORIGIN}/lab/</loc></url>'  # /lab/ is a redirect: not in the sitemap
    if entry in s:
        sitemap.write_text(s.replace(entry, ''), encoding='utf-8')
    print('Linked the Research & Lab projects from both homepages, Students and Partnerships.')


if __name__ == '__main__':
    main()
