"""Typeset the two executive CVs and two share layouts. Run on Linux with
PyGObject, PyCairo, Pango, Inter, Noto Sans Arabic and Poppler (pdftocairo).
Use the existing JPEG portrait as supplied. No external requests.
"""
import cairo
import gi
import subprocess
import tempfile
from pathlib import Path
gi.require_version('Pango','1.0')
gi.require_version('PangoCairo','1.0')
gi.require_version('GdkPixbuf','2.0')
from gi.repository import Pango, PangoCairo, GdkPixbuf
from executive import CV, ROLES, PROFILE, IDENTITY, ROOT, in_lang

# When python3-gi-cairo is absent, use the platform PangoCairo bindings.
try:
    gi.require_foreign('cairo')
    make_layout = PangoCairo.create_layout
    draw_layout = PangoCairo.show_layout
except ImportError:
    import ctypes as ct
    native = ct.CDLL('libpangocairo-1.0.so.0')
    native.pango_cairo_show_layout.argtypes = [ct.c_void_p, ct.c_void_p]
    native.pango_cairo_show_layout.restype = None
    def make_layout(context):
        return Pango.Layout.new(PangoCairo.FontMap.get_default().create_context())
    def draw_layout(context,layout):
        native.pango_cairo_show_layout(hash(context),hash(layout))

green='#005a3b'
ink='#142921'
muted='#425950'
line='#cfded4'
def rgb(color):
    return tuple(int(color[n:n+2],16)/255 for n in (1,3,5))
def rect(x,y,w,h,color):
    cr.set_source_rgb(*rgb(color))
    cr.rectangle(x,y,w,h)
    cr.fill()

def text(t,x,y,w,size,c=ink,bold=False,side=None,lang=None,link=None,spacing=1.12):
    rtl = ar if lang is None else lang=='ar'
    side=side or ('right' if ar else 'left')
    layout=make_layout(cr)
    pc=layout.get_context()
    pc.set_base_dir(Pango.Direction.RTL if rtl else Pango.Direction.LTR)
    pc.set_round_glyph_positions(False)
    layout.set_auto_dir(False)
    font=Pango.FontDescription()
    font.set_family('Noto Sans Arabic, Inter' if rtl else 'Inter, Noto Sans')
    font.set_weight(Pango.Weight.BOLD if bold else Pango.Weight.NORMAL)
    font.set_absolute_size(size*Pango.SCALE)
    layout.set_font_description(font)
    layout.set_alignment({'right':Pango.Alignment.RIGHT,'left':Pango.Alignment.LEFT,'center':Pango.Alignment.CENTER}[side])
    layout.set_width(round(w*Pango.SCALE))
    layout.set_wrap(Pango.WrapMode.WORD_CHAR)
    layout.set_line_spacing(spacing if not rtl else 1.025)
    layout.set_text(t,-1)
    h=layout.get_size()[1]/Pango.SCALE
    cr.set_source_rgb(*rgb(c))
    cr.move_to(x,y)
    if link: cr.tag_begin(cairo.TAG_LINK, f"uri='{link}'")
    draw_layout(cr,layout)
    if link: cr.tag_end(cairo.TAG_LINK)
    return y+h

def row(key,y,scale):
    r=in_lang(ROLES[key],lang)
    cx=42 if not ar else 150
    dx=451 if not ar else 42
    date=text(r['date'],dx,y+1,102,8.8*scale,green,True,'right' if not ar else 'left')
    y=text(r['title'],cx,y,394,12.4*scale,ink,True)
    y=max(y,date)+1
    y=text(r['org'],42,y,511,9.7*scale,green,True)+3
    for t in r['bullets']:
        rect(549 if ar else 43,y+7,2.8,2.8,green)
        y=text(t,42 if ar else 54,y,499,10.35*scale,muted)+1.5
    return y+11*scale

def heading(label,y):
    h=text(label,42,y,511,11,green,True)
    rect(42,h+3,511,.85,line)
    return h+12

def page(n,scale):
    name='أديب نور' if ar else 'Adeeb Noor'
    rect(0,0,595.28,5,green)
    label='السيرة التنفيذية' if ar else 'EXECUTIVE CV'
    if n==1:
        text(label,42,25,510,9,green,True)
        y=text(name,42,39,320 if not ar else 511,29,ink,True)
        y=text(PROFILE['role'][lang],42,y,511,12.9,green,True)
        y=text(PROFILE['faculty'][lang],42,y,511,10.7,ink)
        x=42 if ar else 338
        side='left' if ar else 'right'
        text('جدة، المملكة العربية السعودية' if ar else 'Jeddah, Saudi Arabia',x,32,215,9,muted,False,side)
        for i,email in enumerate([IDENTITY['opportunities_email'], IDENTITY['institutional_email']]):
            text(email,x,51+i*15,215,9.8,green,i==0,side,'en','mailto:'+email)
        text('LinkedIn ↗',x,82,215,9.3,green,True,side,'en',PROFILE['linkedin'])
        y+=11
        rect(42,y,511,1,green)
        y=text(CV['summary_ar' if ar else 'summary'],42,y+10,511,10.65*scale,ink)+13
        stats=[('540,000+','Educators in 49 districts','معلم ومعلمة في 49 إدارة تعليمية'),
               ('SAR 18.8M','Annual IT operating budget','ميزانية التشغيل السنوية للتقنية'),
               ('SAR 190M','Program portfolios','قيمة محافظ البرامج')]
        rect(42,y,511,61,'#edf4ed')
        for j,(num,en,arabic) in enumerate(stats):
            x=42+(2-j if ar else j)*511/3
            text(num,x,y+9,511/3,16,green,True,'center','en')
            text(arabic if ar else en,x+2,y+33,511/3-4,8.45,muted,False,'center')
            if j:rect(x+(511/3 if ar else 0),y+12,.8,36,line)
        y=heading(CV['executive_sections'][0]['title'][lang],y+77)
        for key in ('kau','ministry','madinah','data'):
            y=row(key,y,scale)
    else:
        text(name,42,22,511,16,ink,True)
        text(label,42,26,511,9,green,True,'left' if ar else 'right')
        y=heading('الخبرة القيادية' if ar else 'Executive experience',56)
        for key in ('hospital','systems'):
            y=row(key,y,scale)
        y=heading(CV['executive_sections'][1]['title'][lang],y)
        for key in CV['executive_sections'][1]['roles']:
            y=row(key,y,scale)
        y=heading(CV['executive_sections'][2]['title'][lang],y)
        for t in CV['executive_sections'][2]['items']:
            y=text(t[lang],42,y,511,10.35*scale,ink)+6
        y=text(IDENTITY['evidence']['note'][lang],42,y+3,511,8.5,muted)
    rect(42,791,511,.85,line)
    text('adeebnoor.github.io',42,799,179,9,green,True,'left','en','https://adeebnoor.github.io/'+('ar/' if ar else ''))
    text('المنشورات العلمية ↗' if ar else 'Research and publications ↗',182,797,225,9,green,False,'center',lang,'https://adeebnoor.github.io/'+('ar/' if ar else '')+'publications.html#catalog')
    text(f'{n}   /   2',462,799,90,9,muted,True,'right','en')
    return y

def pdf_surface(file,w,h):
    surface=cairo.PDFSurface(str(file),w,h)
    surface.set_metadata(cairo.PDF_METADATA_AUTHOR,'Adeeb Noor')
    surface.set_metadata(cairo.PDF_METADATA_TITLE,'أديب نور | السيرة التنفيذية' if ar else 'Adeeb Noor | Executive CV')
    surface.set_metadata(cairo.PDF_METADATA_CREATE_DATE,'2026-12-14T00:00:00Z')
    return surface

def card():
    # Native JPEG placement. All typography is drawn separately from the photo.
    jpeg=ROOT/'assets/adeeb-portrait.jpg'
    x=60 if ar else 685
    cr.save()
    cr.translate(x,89)
    cr.scale(452/480,452/480)
    pic=GdkPixbuf.Pixbuf.new_from_file(str(jpeg))
    rgba=pic.add_alpha(False,0,0,0)
    buf=bytearray(rgba.get_pixels())
    buf[::4],buf[2::4]=buf[2::4],buf[::4]
    photo=cairo.ImageSurface.create_for_data(buf,cairo.FORMAT_ARGB32,480,480,rgba.get_rowstride())
    photo.set_mime_data('image/jpeg',jpeg.read_bytes())
    cr.set_source_surface(photo)
    cr.paint()
    cr.restore()

for lang in ('en','ar'):
    ar=lang=='ar'
    with tempfile.TemporaryDirectory() as tmp:
        # Find the largest type scale that fits both A4 pages before export.
        for percent in range(112,75,-1):
            surf=pdf_surface(Path(tmp)/'proof.pdf',595.28,841.89)
            cr=cairo.Context(surf)
            values=[]
            for n in (1,2):
                values.append(round(page(n,percent/100),1));cr.show_page()
            surf.finish()
            if max(values)<779:break
        if max(values)>=779:raise ValueError('CV overflow')
        print(lang,percent,values)
        (ROOT/PROFILE['pdf'][lang].lstrip('/')).write_bytes((Path(tmp)/'proof.pdf').read_bytes())
        surf=pdf_surface(Path(tmp)/'card.pdf',1200,630)
        cr=cairo.Context(surf)
        rect(0,0,1200,630,'#f7f6f2')
        rect(0,0,1200,12,green)
        card()
        x=548 if ar else 60
        w=590
        text('جدة · المملكة العربية السعودية' if ar else 'JEDDAH  /  SAUDI ARABIA',x,86,w,21,green,True)
        text('أديب نور' if ar else 'Adeeb Noor',x,123 if ar else 151,w,76,ink,True)
        role=PROFILE['role'][lang].replace(' والتحول', '\nوالتحول')
        a=text(role,x,256 if ar else 278,w,30 if ar else 36,green,True)
        b=text(PROFILE['faculty'][lang],x,a+8,w,24 if ar else 29,muted)
        if b>469:raise ValueError('Share layout overflow')
        rect(x,476,w,2,line)
        text('adeebnoor.github.io',x,505,w,23,green,True,lang='en')
        cr.show_page();surf.finish()
        out=ROOT/PROFILE['card'][lang].lstrip('/')
        subprocess.run(['pdftocairo','-singlefile','-r','72','-jpeg','-jpegopt','quality=94',str(Path(tmp)/'card.pdf'),str(out.with_suffix(''))],check=True)
