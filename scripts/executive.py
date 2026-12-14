"""Shared bilingual executive identity. Render from the same record as the PDF editions."""
from html import escape as esc
from pathlib import Path
import json

ROOT = Path(__file__).resolve().parents[1]
IDENTITY = json.loads((ROOT/'data/site_identity.json').read_text())
PROFILE = IDENTITY['executive']
CV = json.loads((ROOT/'data/master_cv.json').read_text())
ROLES = {r['key']: r for r in CV['experience'] if 'executive' in r['audiences']}


def in_lang(role, lang):
    return role if lang == 'en' else role['ar']


def hero(lang):
    ar = lang == 'ar'
    prefix = '/ar' if ar else ''
    name = '<span>أديب</span> نور' if ar else '<span>Adeeb</span> Noor'
    alt = 'أديب نور' if ar else 'Adeeb Noor'
    def value(k):
        return esc(PROFILE[k][lang])
    download, record, contact, publications = (('السيرة التنفيذية (PDF)', 'السجل القيادي','تواصل','المنشورات العلمية')
        if ar else ('Executive CV (PDF)', 'Leadership record','Contact','Publications'))
    return (f'<section class="hero"><div class="wrap executive-hero"><div class="eyebrow">{value("eyebrow")}</div>'
            f'<h1>{name}</h1><p class="exec-role">{value("lead")}</p><p class="exec-intro">{value("intro")}</p>'
            f'<div class="actions"><a class="button primary" href="{value("pdf")}" data-analytics-ignore download>{download}'
            '<svg aria-hidden="true" viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="1.6"><path d="M10 2v11m-5-5 5 5 5-5M3 14v3h14v-3"/></svg></a>'
            f'<a class="button" href="{prefix}/impact.html">{record}</a><a class="button" href="{prefix}/contact.html">{contact}</a></div>'
            f'<p class="exec-links"><a href="{prefix}/publications.html#catalog" data-analytics-ignore>{publications}</a>'
            f'<a href="{prefix}/research.html">{"الأبحاث والمختبر" if ar else "Research &amp; Lab"}</a>'
            f'<a href="#linkedin" data-analytics-ignore>LinkedIn</a></p>'
            f'<img class="exec-portrait" src="/assets/adeeb-portrait.jpg" width="480" height="480" alt="{alt}" fetchpriority="high"></div></section>')


def stats(lang):
    p = '/ar' if lang == 'ar' else ''
    cards = []
    for item in PROFILE['stats']:
        url = p + '/executive-cv.html#' + item['target']
        cards.append(f'<a class="exec-stat" href="{url}" data-analytics-ignore><b>{esc(item["value"][lang])}</b>'
                     f'<span>{esc(item["caption"][lang])}</span><small>{esc(item["source"][lang])}</small></a>')
    label = 'نطاق المسؤولية' if p else 'Leadership in numbers'
    return f'<section class="stats" aria-label="{label}"><div class="wrap executive-stats">' + ''.join(cards) + '</div></section>'


def render_cv(lang):
    ar = lang == 'ar'
    p = '/ar' if ar else ''
    name = 'أديب نور' if ar else 'Adeeb Noor'
    email = IDENTITY['opportunities_email']
    mail = IDENTITY['institutional_email']
    i = PROFILE
    title, download, record, printable, location = (('السيرة التنفيذية','تحميل PDF','السجل القيادي','طباعة','جدة، المملكة العربية السعودية')
        if ar else ('Executive CV','Download PDF','Leadership record','Print','Jeddah, Saudi Arabia'))
    sections = [f'<div class="cv-toolbar"><b>{title}</b><div class="actions"><a class="primary" href="{i["pdf"][lang]}" data-analytics-ignore download>{download}</a>'
                f'<a href="{p}/impact.html">{record}</a><button onclick="window.print()">{printable}</button></div></div>',
                f'<article class="cv-sheet executive-sheet"><header class="cv-head"><div><h1>{name}</h1>'
                f'<div class="cv-title">{esc(i["role"][lang])}</div><div class="cv-subtitle">{esc(i["faculty"][lang])}</div></div>'
                f'<div class="cv-contact">{location}<br><a href="mailto:{email}" data-site="opportunities-email" dir="ltr"><strong>{email}</strong></a>'
                f'<br><a href="mailto:{mail}" data-site="institutional-email" dir="ltr">{mail}</a><br><a href="{esc(i["linkedin"])}">LinkedIn</a> · '
                f'<a href="{p}/publications.html#catalog" data-analytics-ignore>{"المنشورات" if ar else "Publications"}</a></div></header>',
                '<section id="experience-basis" class="cv-section"><h2>'+('نبذة تنفيذية' if ar else 'Executive profile')+'</h2>'
                '<p class="cv-summary">'+esc(CV['summary_ar' if ar else 'summary'])+'</p></section>']
    for section in CV['executive_sections']:
        sections.append('<section class="cv-section"><h2>'+esc(section['title'][lang])+'</h2>')
        for key in section.get('roles',[]):
            item = in_lang(ROLES[key], lang)
            anchor = {'ministry':'educator-scope', 'hospital':'hospital-it'}.get(key,key)
            portfolio = ' id="portfolio-scope"' if key=='ministry' else ''
            lines = ''.join('<li>'+esc(x)+'</li>' for x in item['bullets'])
            sections.append(f'<div id="{anchor}" class="cv-role"><div class="cv-when">{esc(item["date"])}</div><div>'
                            f'<h3>{esc(item["title"])}</h3><p><strong>{esc(item["org"])}</strong></p><ul{portfolio}>{lines}</ul></div></div>')
        if section.get('items'):
            sections.append('<ul class="cv-bullets">'+''.join('<li>'+esc(pt[lang])+'</li>' for pt in section['items'])+'</ul>')
        sections.append('</section>')
    sections.append('<p class="cv-evidence" id="metric-sources">'+esc(IDENTITY['evidence']['note'][lang])+'</p></article>')
    return ''.join(sections)
