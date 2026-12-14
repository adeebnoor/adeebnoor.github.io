"""Attach the shared profile UI after all content and navigation passes."""
from pathlib import Path
import hashlib
import re
from html import escape
from executive import PROFILE, ROOT
from build_thought_leadership import put_meta, put_title
from localize_site import public_path

DOMAIN='https://adeebnoor.github.io'
def asset(name):
    return '/'+name+'?v='+hashlib.sha256((ROOT/name).read_bytes()).hexdigest()[:12]

for lang in ('en','ar'):
    ar=lang=='ar'
    prefix='ar/' if ar else ''
    for key in ('index','about','executive-cv','impact','publications','contact','research','academic-cv','advisory'):
        path = ROOT / prefix / (key+'.html')
        doc = re.sub(r'<!-- profile-assets:start -->.*?<!-- profile-assets:end -->','',path.read_text(),flags=re.S)
        links=f'<link rel="stylesheet" href="{asset("profile.css")}">'
        if key in ('index','publications'):
            links += f'<script defer src="{asset("profile-catalog.js")}"></script>'
        doc=doc.replace('</head>','<!-- profile-assets:start -->'+links+'<!-- profile-assets:end --></head>',1)
        if key in ('index','about','executive-cv','impact','contact','advisory','publications'):
            name='أديب نور' if ar else 'Adeeb Noor'
            heading={'about':('About','نبذة'), 'executive-cv':('Executive CV','السيرة التنفيذية'),
                     'impact':('Leadership record','السجل القيادي'),'contact':('Contact','تواصل'),
                     'publications':('Publications & open research','المنشورات والأبحاث المفتوحة')}
            desc=PROFILE['description'][lang]
            if key in heading:
                title=name+' | '+heading[key][ar]
                if key in ('executive-cv','impact','about'):title+=' · '+PROFILE['role'][lang]
                if key=='publications':
                    desc=('ابحث في أعمال أديب نور العلمية وافتح كل ورقة من مصدرها. يشمل الفهرس المقالات والتسجيلات والبيانات والبرمجيات.' if ar else 'Search Adeeb Noor’s publications by title, year, journal or DOI. Open the original articles, registrations, software and data.')
                if key=='contact':
                    desc=('للتواصل مع أديب نور بشأن المناصب التنفيذية ومجالس الإدارة والبحث والشراكات.' if ar else 'Contact Adeeb Noor about executive search, board appointments, research and partnerships.')
                doc=put_title(doc,title)
                for prop,tag,value in [('name','description',desc),('property','og:title',title),('property','og:description',desc),
                                     ('name','twitter:title',title),('name','twitter:description',desc)]:
                    doc=put_meta(doc,prop,tag,value)
            image=DOMAIN+PROFILE['card'][lang]
            for prop,tag,value in [('name','twitter:card','summary_large_image'),('property','og:image',image),
               ('property','og:image:alt',PROFILE['title'][lang]),('name','twitter:image',image),
               ('property','og:image:width','1200'),('property','og:image:height','630'),('property','og:type','profile'),
               ('property','og:url',DOMAIN+public_path(key+'.html',ar)),('property','og:locale','ar_SA' if ar else 'en_US')]:
                doc=put_meta(doc,prop,tag,value)
        if key=='publications':
            catalog=re.search(r'<!-- site-audit:public-catalog:start -->.*?<!-- site-audit:public-catalog:end -->',doc,re.S)[0]
            doc=re.sub(r'(<main\b[^>]*>)',lambda x:x[1]+catalog,doc.replace(catalog,''),count=1)
        if key=='impact':
            partners=re.search(r'<!-- site-audit:proof:start -->.*?<!-- site-audit:proof:end -->',doc,re.S)[0]
            doc=doc.replace(partners,'')
            doc=re.sub(r'(<section class="theme-grid exec-results">.*?</section>)',lambda x:x[1]+partners,doc,count=1,flags=re.S)
        if key in ('research','academic-cv'):
            label='فهرس المنشورات' if ar else 'Publication catalog'
            doc=re.sub(r'<!-- site-audit:catalog-link:start -->.*?<!-- site-audit:catalog-link:end -->','',doc,flags=re.S)
            link=f'<!-- site-audit:catalog-link:start --><a class="catalog-quick" href="/{prefix}publications.html#catalog" data-analytics-ignore>{label}</a><!-- site-audit:catalog-link:end -->'
            anchor=r'(<div class="hero-actions">)' if key=='research' else r'(<div class="actions">)'
            doc=re.sub(anchor,lambda x:x[1]+link,doc,count=1)

        # These new page fragments are outside the analytics service's fixed allowlist.
        doc = re.sub(r'<a\b[^>]*\bhref="[^"]*#(?:catalog|hospital-it|portfolio-scope)"[^>]*>',
                     lambda m: m[0] if 'data-analytics-ignore' in m[0] else m[0][:-1]+' data-analytics-ignore>',doc)
        if ar and key in ('index','impact','about','advisory','executive-cv'):
            # Keep numeric ranges in chronological order and on a single line in RTL.
            def years(match):
                return re.sub(r'(?<![0-9])20[0-9]{2}–20[0-9]{2}(?![0-9])',
                              r'<bdi dir="ltr" class="year-span">\g<0></bdi>', match[0])
            doc = re.sub(r'(?<!class="year-span")>[^<>]{0,150}20[0-9]{2}–20[0-9]{2}[^<>]{0,90}(?=<)',years,doc)
        path.write_text(doc)
