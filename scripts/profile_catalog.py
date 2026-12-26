"""Public metadata only. No requests to the personal dashboard or to LinkedIn."""
from html import escape as e
from urllib.parse import quote
import json
import re
from executive import PROFILE, ROOT

CATALOG = json.loads((ROOT/'data/public-works.json').read_text())
WORKS = sorted(CATALOG['works'], key=lambda w: (w['type'] not in ('article','data-paper'), -int(w['date'].replace('-','').ljust(8, '0'))))
STORIES = json.loads((ROOT/'data/paper-stories.json').read_text())
TYPES = {
    'scholar-record': ('Scholar record','سجل في الباحث العلمي'),
    'article': ('Journal article','مقالة دورية'), 'data-paper': ('Data paper','ورقة بيانات'),
    'preprint': ('Preprint','مسودة بحثية'), 'dataset': ('Dataset','بيانات'),
    'software': ('Software','برمجيات'), 'conference-abstract': ('Conference abstract','ملخص مؤتمر'),
    'erratum': ('Correction','تصحيح'), 'conference-paper': ('Conference paper','ورقة مؤتمر'),
    'study-registration': ('Study registration','تسجيل دراسة'), 'dissertation': ('Dissertation','رسالة علمية')
}
GROUPS = {
    'scholar-record': ('Other records','سجلات أخرى'),
    'article': ('Journal & data articles','مقالات ودراسات بيانات'), 'conference': ('Conferences','مؤتمرات'),
    'preprint': ('Preprints','مسودات بحثية'), 'resources': ('Data & software','بيانات وبرمجيات'),
    'study-registration': ('Registrations','تسجيلات الدراسات'), 'erratum': ('Corrections','تصحيحات'),
    'dissertation': ('Dissertations','رسائل علمية')
}


def paper_story(work_id, told, lang):
    ar = lang=='ar'
    parts = [('عمّ يتحدث البحث؟' if ar else 'What is it about?', 'story'), ('لماذا يهم؟' if ar else 'Why does it matter?', 'why')]
    body = ''.join(f'<h4>{label}</h4><p>{e(told[key][lang])}</p>' for label,key in parts)
    if told.get('perspective'):
        body += f'<h4>{"من وجهة نظري" if ar else "In my words"}</h4><blockquote><p>{e(told["perspective"][lang])}</p></blockquote>'
    kudos = (f'<a href="{e(told["kudos"])}" target="_blank" rel="noopener noreferrer" data-analytics-ignore>'
             f'{"الملخص على Kudos" if ar else "Summary on Kudos"} ↗</a>') if told.get('kudos') else ''
    share = (f'<button type="button" class="story-share" data-story="work-{work_id}" hidden>'
             f'{"شارك القصة" if ar else "Share this story"}</button>')
    return (f'<details class="paper-story"><summary>{e(told["question"][lang])}</summary>{body}'
            f'<div class="story-actions">{share}{kudos}</div></details>')


def record(w, lang, summary=False):
    ar = lang=='ar'
    kind = w['type']
    group = {'data-paper':'article','dataset':'resources','software':'resources',
             'conference-abstract':'conference','conference-paper':'conference'}.get(kind,kind)
    scholar = w.get('scholar')
    if scholar and not re.fullmatch(r'[a-zA-Z0-9_-]{6,32}', scholar):
        raise ValueError(scholar)
    scholar_url = ('https://scholar.google.com/citations?view_op=view_citation&hl=en&user=XUQD1WAAAAAJ'
                   '&citation_for_view=XUQD1WAAAAAJ:'+scholar) if scholar else ''
    openalex = re.fullmatch('W[0-9]+',w['id'])
    if group not in GROUPS or not (openalex or (scholar and w['id']=='S'+scholar)):
        raise ValueError(w['id'])
    doi = w['doi']
    if doi and not re.fullmatch(r'10\.[0-9]{4,9}/\S+',doi):
        raise ValueError(doi)
    if doi:
        url = 'https://doi.org/'+quote(doi,safe='/()_.-:')
        info = 'DOI '+doi
    elif w.get('source_url'):
        url = w['source_url']
        if not re.fullmatch(r'https://(?:www\.ijitee\.org/wp-content/uploads/papers/|www\.irjet\.net/archives/|arxiv\.org/abs/)[\w./-]+',url):
            raise ValueError(url)
        info = 'PDF' if url.endswith('.pdf') else ''
    elif openalex:
        url = 'https://openalex.org/'+w['id']
        info = 'OpenAlex'
    else:
        url = scholar_url
        info = ''
    source = e(w.get('journal') or 'OpenAlex')
    year = str(int(w['year'])) if w.get('year') else ('دون تاريخ' if ar else 'Undated')
    line = f'<bdi>{source}</bdi> · {year}'
    title = f'<a href="{e(url)}" target="_blank" rel="noopener noreferrer" data-analytics-ignore><bdi>{e(w["title"])}</bdi> ↗</a>'
    told = STORIES.get(w['id'])
    if summary:
        link = (f'<p class="paper-question"><a href="{"/ar" if ar else ""}/publications.html#work-{w["id"]}" data-analytics-ignore>'
                f'{e(told["question"][lang])}</a></p>') if told else ''
        return f'<article class="field-paper"><small>{line}</small><h3>{title}</h3>{link}</article>'
    story = paper_story(w['id'], told, lang) if told else ''
    meta = [f'<bdi>{source}</bdi>']
    if info and info!=source:
        meta.append(f'<bdi>{e(info)}</bdi>')
    if scholar and scholar_url!=url:
        meta.append(f'<a href="{e(scholar_url)}" target="_blank" rel="noopener noreferrer" data-analytics-ignore>Google Scholar ↗</a>')
    return (f'<article class="record" data-entry="{group}" id="work-{w["id"]}">'
            f'<div class="record-label">{year}<span>{TYPES[kind][ar]}</span></div>'
            f'<div><h3>{title}</h3><p>{" · ".join(meta)}</p>{story}</div></article>')


def tools(lang,types):
    ar = lang=='ar'
    options = ''.join(f'<option value="{key}">{e(labels[ar])}</option>' for key,labels in types.items())
    return ('<div class="catalog-filter" hidden><label>'+('بحث' if ar else 'Search')+
            '<input type="search" autocomplete="off"></label><label>'+('تصفية' if ar else 'Filter')+
            '<select><option value="">'+('الكل' if ar else 'All')+'</option>'+options+
            '</select></label><output aria-live="polite"></output></div>')


def more(lang):
    return '<button type="button" class="more-records" hidden>'+('عرض المزيد' if lang=='ar' else 'Show more')+'</button>'


def latest_articles(count=3):
    return [w for w in WORKS if w['type']=='article' and w['doi']][:count]


def research_entry(lang):
    ar = lang=='ar'
    p = '/ar' if ar else ''
    label = 'المنشورات' if ar else 'Publications'
    title = 'أحدث أبحاثي المنشورة' if ar else 'My latest published research'
    all_pubs = 'كل الأعمال العلمية' if ar else 'All research outputs'
    # WORKS lists journal articles newest first, so this follows every catalog sync.
    cards = ''.join(record(w, lang, True) for w in latest_articles())
    return ('<!-- profile-research:start --><section class="section field-research" id="research-metrics"><div class="wrap" id="latest-research">'
            f'<div class="section-heading"><div><div class="label">{label}</div><h2>{title}</h2></div>'
            f'<a href="{p}/publications.html#catalog" data-analytics-ignore>{all_pubs} ({len(WORKS)}) {"←" if ar else "→"}</a></div>'
            f'<div class="paper-row">{cards}</div><p class="field-links"><a href="{e(PROFILE["scholar"])}">Google Scholar ↗</a>'
            f'<a href="{p}/academic-cv.html">{"السيرة الأكاديمية" if ar else "Academic CV"}</a>'
            f'<a id="adeeb-lab" href="{p}/research.html#projects">{"مشاريع مختبر أديب" if ar else "Adeeb Lab projects"}</a><a href="{p}/publications.html#latest-research">{"مستجدات الأبحاث" if ar else "Research updates"}</a></p></div></section><!-- profile-research:end -->')


def publications(lang):
    ar=lang=='ar'
    date=CATALOG['date']
    scholar_date=CATALOG['scholar_checked']
    title='فهرس الأعمال العلمية' if ar else 'Research catalog'
    label = 'سجلًا علميًا' if ar else 'research outputs'
    note = 'تُعرض المقالات أولًا، وتُصنّف المسودات والتسجيلات والبيانات على حدة.' if ar else 'Journal articles appear first. Preprints, registrations and datasets are listed separately.'
    count = len(WORKS)
    source = 'سجلات OpenAlex حتى' if ar else 'OpenAlex records through'
    cards = ''.join(record(w,lang) for w in WORKS)
    return (f'<section class="catalog" id="catalog" data-catalog><div class="label">{count} {label}</div><h2>{title}</h2>'
            f'<p>{note}</p><p class="field-links"><a href="{e(PROFILE["scholar"])}">Google Scholar · <bdi>{scholar_date}</bdi> ↗</a>'
            f'<a data-analytics-ignore href="{e(CATALOG["source"])}">{source} <bdi>{date}</bdi> ↗</a>'
            f'<a href="#open-source">{"حالة النشر والتصحيحات" if ar else "Publication status"}</a></p>'
            +tools(lang,GROUPS)+f'<div class="entry-list">{cards}</div>'+more(lang)+'</section>')


def linkedin_archive(posts,lang):
    ar=lang=='ar'
    title='تصفّح أرشيف LinkedIn' if ar else 'Browse the LinkedIn archive'
    rows=[]
    seen=set()
    for post in posts:
        link=post['url']
        if not re.fullmatch(r'https://(?:(?:www|[a-z]{2})\.)?linkedin\.com/(?:posts/[-a-zA-Z0-9_%]+|feed/update/urn:li:(?:activity|ugcPost|share):\d+)/?',link):
            raise ValueError('Unexpected LinkedIn URL')
        if link in seen:
            raise ValueError('Duplicate post URL')
        seen.add(link)
        text=' '.join(post['text'].split())
        if len(text)>215:
            text=text[:215].rsplit(' ',1)[0]+'…'
        lang_code = 'ar' if post['lang']=='ar' else 'en'
        date = e(post['date'])
        rows.append(f'<article class="record" data-entry="{lang_code}"><time datetime="{date}" dir="ltr">{date}</time>'
                    f'<p lang="{lang_code}" dir="auto"><a href="{e(link)}" target="_blank" rel="noopener noreferrer" data-analytics-ignore>{e(text)} ↗</a></p></article>')
    return ('<section class="catalog" data-catalog id="posts-archive"><h2>'+title+' ('+str(len(rows))+')</h2>'
            +tools(lang,{'ar':('Arabic','العربية'),'en':('English','الإنجليزية')})+
            '<div class="entry-list">'+''.join(rows)+'</div>'+more(lang)+'</section>')


LINKEDIN = json.loads((ROOT/'data'/'linkedin-posts.json').read_text(encoding='utf-8'))
LINKEDIN_BLOCK = re.compile(r'<!-- polish:linkedin:start -->.*?<!-- polish:linkedin:end -->', re.S)
MONTHS = {'en': ['January','February','March','April','May','June','July','August','September','October','November','December'],
          'ar': ['يناير','فبراير','مارس','أبريل','مايو','يونيو','يوليو','أغسطس','سبتمبر','أكتوبر','نوفمبر','ديسمبر']}


def excerpt(text, limit=240):
    text = ' '.join(text.split())
    return text if len(text) <= limit else text[:limit].rsplit(' ', 1)[0] + '…'


def linkedin(lang):
    # Newest first; very short posts say little on their own.
    posts = sorted((p for p in LINKEDIN['posts'] if len(p['text']) >= 80), key=lambda p: p['date'], reverse=True)[:3]
    if not posts:
        return ''
    ar = lang == 'ar'
    cards = ''
    for post in posts:
        y, m, d = (int(x) for x in post['date'].split('-'))
        date = f'{d} {MONTHS[lang][m-1]} {y}'
        direction = 'rtl' if post.get('lang') == 'ar' else 'ltr'
        cards += (f'<article class="t-post"><time datetime="{post["date"]}">{date}</time>'
                  f'<p lang="{e(post.get("lang","en"))}" dir="{direction}">{e(excerpt(post["text"]))}</p>'
                  f'<a href="{e(post["url"], quote=True)}" target="_blank" rel="noopener noreferrer" data-analytics-ignore>'
                  f'{"اقرأ على LinkedIn" if ar else "Read on LinkedIn"} <span aria-hidden="true">↗</span></a></article>')
    head = ('<div class="section-heading"><div><div class="label">' + ('من LinkedIn' if ar else 'From LinkedIn') + '</div><h2>'
            + ('أحدث ما كتبت' if ar else 'My latest posts') + '</h2></div><a href="' + LINKEDIN['profile'] + '">'
            + ('تابعني على LinkedIn ←' if ar else 'Follow on LinkedIn →') + '</a></div>')
    return ('<!-- polish:linkedin:start --><section class="section t-linkedin" id="linkedin" aria-label="LinkedIn"><div class="wrap">'
            + head + '<div class="t-post-grid">' + cards + '</div>' + '</div></section><!-- polish:linkedin:end -->')



def link_icons(doc):
    """Use vector arrows even on systems that lack a northeast-arrow glyph."""
    icon = '<svg width="0.82em" height="0.82em" viewBox="0 0 16 16" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.6" style="display:inline-block;vertical-align:baseline"><path d="M2 14 14 2M3 2h11v11"/></svg>'
    return doc.replace('↗</a>',icon+'</a>').replace('↗</span>',icon+'</span>')


def build_archive(lang):
    """Preserve the whole archive separately from the three newest posts."""
    ar = lang == 'ar'
    base = ROOT/('ar' if ar else '')
    home = (base/'index.html').read_text()
    header = re.search(r'<header class="site-header">.*?</header>',home,re.S)[0]
    header = re.sub(r'(<a class="site-language" href=")[^"]+"',r'\1'+('/linkedin.html' if ar else '/ar/linkedin.html')+'"',header)
    assets = ''.join(re.findall(r'<(?:link rel="stylesheet" href="/(?:portfolio|site-nav|polish|theme|profile)\.css[^>]*>|script defer src="/(?:site-nav|profile-catalog)\.js[^>]*></script>)',home))
    title = 'أرشيف LinkedIn · أديب نور' if ar else 'LinkedIn archive · Adeeb Noor'
    prefix = '/ar/' if ar else '/'
    root = 'https://adeebnoor.github.io'
    card = root + PROFILE['card'][lang]
    archive = linkedin_archive(LINKEDIN['posts'],lang)
    archive = archive.replace('<h2>','<h1>').replace('</h2>','</h1>')
    return (f'<!doctype html><html lang="{lang}" dir="{"rtl" if ar else "ltr"}"><head><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width,initial-scale=1"><title>{title}</title>'
            '<meta name="robots" content="noindex,follow">'
            f'<link rel="canonical" href="{root}{prefix}linkedin.html">'
            f'<link rel="alternate" hreflang="en" href="{root}/linkedin.html"><link rel="alternate" hreflang="ar" href="{root}/ar/linkedin.html">'
            f'<meta property="og:title" content="{title}"><meta property="og:image" content="{card}">'
            '<meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">'
            f'<meta name="twitter:card" content="summary_large_image"><meta name="twitter:image" content="{card}">{assets}</head>'
            f'<body class="linkedin-archive">{header}<main class="wrap content" id="content">'
            f'<p class="field-links"><a href="{prefix}ideas/">{"الأفكار والمقالات" if ar else "Ideas and essays"}</a>'
            f'<a href="{LINKEDIN["profile"]}">{"حسابي على LinkedIn" if ar else "My LinkedIn profile"} ↗</a></p>{archive}</main>'
            f'<footer class="footer"><div class="wrap"><a href="{prefix}contact.html">{"تواصل" if ar else "Contact"}</a> · '
            '<a href="mailto:adeeb.noor@gmail.com">adeeb.noor@gmail.com</a></div></footer></body></html>')


def refresh_catalogs():
    """Refresh the six generated pages from a small checkout without build dependencies."""
    files = {}
    if not WORKS or len(WORKS) != len({w['id'] for w in WORKS}):
        raise ValueError('Missing or duplicate work IDs')
    dois = [w['doi'].lower() for w in WORKS if w['doi']]
    if len(set(dois)) != len(dois):
        raise ValueError('Duplicate DOI')
    for lang in ('en', 'ar'):
        base = ROOT / ('ar' if lang=='ar' else '')
        files[base/'linkedin.html'] = build_archive(lang)
        for page, marker, replacement in [
            ('index', 'polish:linkedin', linkedin(lang)),
            ('index', 'profile-research', research_entry(lang)),
            ('publications', 'site-audit:public-catalog', '<!-- site-audit:public-catalog:start -->'+publications(lang)+'<!-- site-audit:public-catalog:end -->'),
        ]:
            file = base / (page+'.html')
            doc = files.get(file, file.read_text(encoding='utf-8'))
            block = re.compile(r'<!-- '+marker+':start -->.*?<!-- '+marker+':end -->',re.S)
            if len(block.findall(doc)) != 1 or not replacement:
                raise ValueError(f'Check {marker} in {file}')
            files[file] = block.sub(lambda _: replacement, doc)
    for path, doc in files.items():
        doc = link_icons(doc)
        if not path.exists() or doc != path.read_text(encoding='utf-8'):
            path.write_text(doc, encoding='utf-8')
            print('Updated', path.relative_to(ROOT))


if __name__ == '__main__':
    refresh_catalogs()
