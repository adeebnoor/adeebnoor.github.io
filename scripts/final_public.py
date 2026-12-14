"""Compose the merged pages and keep legacy links working in both languages."""
from html import escape
from pathlib import Path
import json
import re
import sys
from urllib.parse import urlsplit
from executive import ROOT, PROFILE, IDENTITY
from localize_site import PAGES, public_path
from build_thought_leadership import put_meta, put_title, profile_schema, ORIGIN, TODAY
from profile_catalog import build_archive, link_icons
from routes import REDIRECTS

SKIP = {'404.html','collaborate.html','analytics/index.html','inquiries/index.html'}
PUBLISHED = (set(PAGES) | {'funders.html','students.html','press.html','academic.html','ledd.html'}) - SKIP
ACADEMIC = {'academic-cv.html','students.html','funders.html','research.html','teaching.html','phd.html','publications.html'}
QUOTES = json.loads((ROOT/'data/testimonials.json').read_text())
SUPPLEMENT = re.compile(r'<!-- unified:start -->.*?<!-- unified:end -->',re.S)
def block(html):
    return '<!-- unified:start -->'+html+'<!-- unified:end -->'

def prepare():
    for pre in ('','ar/'):
        for page in ('impact.html','ventures.html','research.html','ideas/index.html','academic-cv.html','contact.html','publications.html','executive-cv.html'):
            path=ROOT/(pre+page)
            if path.exists():
                path.write_text(SUPPLEMENT.sub('',path.read_text()))

def testimonial(item,lang):
    return block('<figure class="profile-quote"><blockquote>“'+escape(item['excerpt'][lang])+'”</blockquote>'
                 '<figcaption><strong dir="ltr">'+escape(item['name'])+'</strong><span>'+escape(item['title'][lang])+
                 '</span></figcaption></figure>')

def merge(page,doc,lang,base):
    ar = lang=='ar'
    pre = '/ar/' if ar else '/'
    def section(html,anchor):
        return re.search(r'<section class="opp-section" id="'+anchor+r'">.*?</section>',html,re.S)[0]
    if page in ('impact.html','ventures.html'):
        impact = page=='impact.html'
        old=(base/('advisory.html' if impact else 'partnerships.html')).read_text()
        contents=''.join(section(old,s) for s in (('roles','career') if impact else ('bring','track-record')))
        contents='<div class="opp-page merged-opportunities"><div class="opp-wrap">'+contents+'</div></div>'
        style='<link rel="stylesheet" href="/opportunities.css?v=20261214">'
        doc=doc.replace('</head>',block(style)+'</head>')
        if impact:
            doc=doc.replace('<!-- site-audit:proof:start -->',testimonial(QUOTES['items'][0],lang)+'<!-- site-audit:proof:start -->')
            doc=doc.replace('<!-- polish:cta:start -->',block(contents)+'<!-- polish:cta:start -->')
        else:
            doc=doc.replace('<section class="cta-band">',block(contents)+'<section class="cta-band">',1)
    elif page=='academic-cv.html':
        old=(base/'academic.html').read_text()
        body=re.search(r'<main\b[^>]*>(.*?)</main>',old,re.S)[1]
        body='<div class="academic-join" id="collaboration">'+body+'</div>'
        doc=doc.replace('</main>',block(body)+'</main>')
    elif page=='ideas/index.html':
        title = 'الأفكار — أديب نور' if ar else 'Ideas — Adeeb Noor'
        doc=put_title(doc,title)
        doc=re.sub(r'<h1>.*?</h1>','<h1>'+('الأفكار' if ar else 'Ideas')+'</h1>',doc,count=1)
        for attr,key in [('property','og:title'),('name','twitter:title')]:
            doc=put_meta(doc,attr,key,title)
        label='جميع كتاباتي على LinkedIn' if ar else 'All my LinkedIn posts'
        link=f'<p class="ideas-section"><a href="{pre}linkedin.html" data-analytics-ignore>{label} {"←" if ar else "→"}</a></p>'
        doc=doc.replace('<!-- site-audit:updates:start -->',block(link)+'<!-- site-audit:updates:start -->')
    elif page=='research.html':
        doc=re.sub(r'(<section [^>]*id="vision".*?</section>)',lambda m:m[0]+testimonial(QUOTES['research'],lang),doc,count=1,flags=re.S)
    if page in ('contact.html','impact.html','executive-cv.html'):
        info=json.loads(re.search(r'<script[^>]*>(.*?)</script>',profile_schema(lang),re.S)[1])['mainEntity']
        info['@context']='https://schema.org'
        if 'أديب نور' not in info['alternateName']:
            info['alternateName'].insert(0,'أديب نور')
        tag='<script type="application/ld+json">'+json.dumps(info,ensure_ascii=False,separators=(',',':')).replace('<','\\u003c')+'</script>'
        doc=doc.replace('</head>',block(tag)+'</head>')
    return doc

def identity(page,doc,lang):
    tagline=escape(PROFILE['role'][lang]+' · '+PROFILE['faculty'][lang])
    email=IDENTITY['opportunities_email']
    official=IDENTITY['institutional_email']
    def footer(m):
        html=m[0]
        for language in ('en','ar'):
            former=escape(PROFILE['role'][language]+' · '+PROFILE['faculty'][language])
            html=html.replace(former,tagline)
        for old in ['Research · Advisory · Ventures','الأبحاث · الاستشارات · المشاريع',
            'Saudi National · Professor of Data Science and Artificial Intelligence','سعودي الجنسية · أستاذ دكتور في علم البيانات والذكاء الاصطناعي',
            'Professor of Data Science &amp; AI, King Abdulaziz University','أستاذ علوم البيانات والذكاء الاصطناعي، جامعة الملك عبدالعزيز',
            'Research, innovation &amp; institutional transformation','البحث والابتكار والتحول المؤسسي']:
            html=html.replace('>'+old+'<','>'+tagline+'<')
        for role in PROFILE['role'].values():
            html=html.replace('>'+escape(role)+'<br>','>'+tagline+'<br>')
        for old in ('Research, innovation &amp; institutional transformation','البحث والابتكار والتحول المؤسسي'):
            html=html.replace(' · '+old+'</div>','</div>')
        if lang=='ar':
            html=html.replace('© 2026 Adeeb Noor','© 2026 أديب نور')
        if html.count(tagline)>1:
            html=html.replace('<span>'+tagline+'</span>','')
        if 'class="footer-nav"' in html and email not in html:
            html=html.replace('</nav>',f'<a href="mailto:{email}">{email}</a></nav>',1)
        if email in html:
            html=re.sub(r'<a [^>]*href="mailto:'+re.escape(official)+r'"[^>]*>[^<]*</a>','',html)
        return html.replace(official,email).replace('data-site="institutional-email"','data-site="opportunities-email"')
    doc=re.sub(r'<footer\b.*?</footer>',footer,doc,flags=re.S)
    if page=='contact.html':
        doc=re.sub(r'<p class="audit-note">[^<]*<a href="mailto:arnoor@kau\.edu\.sa".*?</p>','',doc,flags=re.S)
        doc=re.sub(r'<section class="cta-band">(?:(?!</section>).)*?mailto:arnoor@kau\.edu\.sa.*?</section>','',doc,flags=re.S)
    if page not in ACADEMIC:
        doc=doc.replace(official,email).replace('data-site="institutional-email"','data-site="opportunities-email"')
    if page in ('press.html','ledd.html') and 'mailto:'+email not in doc:
        contact=f'<footer class="footer"><div class="wrap"><p>{tagline}</p><a dir="ltr" href="mailto:{email}">{email}</a></div></footer>'
        if '<footer' in doc:
            doc=re.sub(r'<footer\b.*?</footer>',lambda m:contact,doc,flags=re.S)
        else:
            doc=doc.replace('</main>','</main>'+contact)
    card=ORIGIN+('/assets/adeeb-lab-card.jpg' if page=='research.html' and lang=='en' else PROFILE['card'][lang])
    for attr,key,value in [('property','og:image',card),('name','twitter:image',card),('property','og:image:width','1200'),
                          ('property','og:image:height','630'),('property','og:image:type','image/jpeg'),
                          ('name','twitter:card','summary_large_image'),('property','og:image:alt',
                           'Adeeb Lab for Responsible Decision Intelligence' if page=='research.html' and lang=='en' else PROFILE['title'][lang])]:
        doc=put_meta(doc,attr,key,value)
    return doc

def redirect(name,lang):
    ar=lang=='ar'
    page,fragment=REDIRECTS[name]
    dest=public_path(page,ar)
    anchor=('#'+fragment) if fragment else ''
    label='الانتقال إلى الصفحة الجديدة' if ar else 'Continue to the updated page'
    aliases={'advisory.html':{'#delivered':'#main-content','#start':'#polish-cta-title'},
             'partnerships.html':{'#ventures-open':'#projects','#start':'#bring'}}.get(name,{})
    return (f'<!doctype html><html lang="{lang}" dir="{"rtl" if ar else "ltr"}"><head><meta charset="utf-8">'
            f'<title>{label}</title><link rel="canonical" href="{ORIGIN}{dest}">'
            f'<script>const anchors={json.dumps(aliases)};location.replace("{dest}"+location.search+(anchors[location.hash]||location.hash||"{anchor}"))</script>'
            f'<meta http-equiv="refresh" content="0;url={dest}{anchor}"><meta property="og:image" content="{ORIGIN}{PROFILE["card"][lang]}">'
            f'</head><body><a href="{dest}{anchor}">{label}</a></body></html>')

def build():
    for lang in ('en','ar'):
        ar=lang=='ar'
        base=ROOT/('ar' if ar else '')
        redirects={public_path(n,ar):public_path(p,ar)+('#'+f if f else '') for n,(p,f) in REDIRECTS.items()}
        def relink(m):
            target=redirects.get(m[2])
            if not target:
                return m[0]
            link=m[1]+target+m[3]
            if '#' in target and 'data-analytics-ignore' not in link:
                link=link[:-1]+' data-analytics-ignore>'
            return link
        for page in sorted(PUBLISHED-set(REDIRECTS)):
            file=base/page
            doc=merge(page,file.read_text(),lang,base)
            doc=identity(page,doc,lang)
            doc=re.sub(r'(<a\b[^>]*\bhref=")([^"]+)("[^>]*>)',relink,doc)
            file.write_text(link_icons(doc))
        (base/'linkedin.html').write_text(link_icons(build_archive(lang)))
        for name in REDIRECTS:
            (base/name).write_text(redirect(name,lang))
    path=ROOT/'sitemap.xml'
    old={public_path(n,ar) for n in REDIRECTS for ar in (False,True)}
    def stamp(m):
        if urlsplit(m[1]).path in old:
            return ''
        return m[0].replace('</loc>','</loc><lastmod>'+TODAY+'</lastmod>')
    doc=re.sub(r'<url>\s*<loc>([^<]+)</loc>.*?</url>',stamp,path.read_text(),flags=re.S)
    path.write_text(doc)

if __name__=='__main__':
    prepare() if '--prepare' in sys.argv else build()
