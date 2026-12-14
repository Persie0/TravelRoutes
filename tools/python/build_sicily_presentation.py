#!/usr/bin/env python3
"""Build a photo-embedded Sicily PPTX using Wikimedia Commons file metadata.
Run from repo root: python tools/python/build_sicily_presentation.py
Requires requests, Pillow, python-pptx, cairosvg. Photos retain source/license notes.
"""
from pathlib import Path
import json, io, re, html, time
import requests
from PIL import Image
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
import cairosvg
ROOT=Path(__file__).resolve().parents[2]
TRIP=ROOT/'itineraries/Italy-Sicily'
items=json.loads((TRIP/'data/photo-manifest.json').read_text())
OUT=TRIP/'presentations'
OUT.mkdir(exist_ok=True)
s=requests.Session()
s.headers['User-Agent']='TravelRoutesSicilyPhotoDeck/1.0 (personal travel presentation; https://github.com/Persie0/TravelRoutes)'
def plain(x): return html.unescape(re.sub('<[^>]+>','',x or '')).strip()
def photo(item):
    r=s.get('https://commons.wikimedia.org/w/api.php',params={'action':'query','format':'json','titles':'File:'+item['file'],'prop':'imageinfo','iiprop':'url|extmetadata','iiurlwidth':960},timeout=30)
    r.raise_for_status()
    info=next(iter(r.json()['query']['pages'].values()))['imageinfo'][0]
    meta=info.get('extmetadata',{})
    credit=plain(meta.get('Artist',{}).get('value','')) or 'See original file page'
    license=plain(meta.get('LicenseShortName',{}).get('value','')) or 'See source'
    for attempt in range(4):
        resp=s.get(info.get('thumburl',info['url']),timeout=45)
        if resp.ok: break
        time.sleep(2**attempt)
    resp.raise_for_status()
    im=Image.open(io.BytesIO(resp.content)).convert('RGB')
    im.thumbnail((1200,1200))
    b=io.BytesIO(); im.save(b,format='JPEG',quality=87); b.seek(0)
    return b,credit,license
p=Presentation();p.slide_width=Inches(13.333);p.slide_height=Inches(7.5)
dark='193A43'; paper='F8F3E9'; accent='B95B35'; muted='52656A'
def box(sl,x,y,w,h,fill):
    shape=sl.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x),Inches(y),Inches(w),Inches(h));shape.fill.solid();shape.fill.fore_color.rgb=RGBColor.from_string(fill);shape.line.fill.background();return shape
def text(sl,t,x,y,w,h,size=24,color=dark,bold=False,link=None):
    f=sl.shapes.add_textbox(Inches(x),Inches(y),Inches(w),Inches(h)).text_frame;f.word_wrap=True;f.margin_left=0;f.margin_right=0;f.margin_top=0;f.margin_bottom=0
    q=f.paragraphs[0];r=q.add_run();r.text=t;r.font.name='Aptos';r.font.size=Pt(size);r.font.bold=bold;r.font.color.rgb=RGBColor.from_string(color)
    if link:r.hyperlink.address=link
    return f
def new(k,title,sub=''):
    sl=p.slides.add_slide(p.slide_layouts[6]);sl.background.fill.solid();sl.background.fill.fore_color.rgb=RGBColor.from_string(paper);box(sl,0,0,13.333,.12,accent);text(sl,k.upper(),.55,.37,12,.3,13,accent,True);text(sl,title,.55,.81,12.25,.78,34,dark,True)
    if sub:text(sl,sub,.55,1.58,12.25,.44,16,muted)
    text(sl,'SICILY  /  27 DEC 2026 – 3 JAN 2027',.55,7.15,10,.23,10,muted);text(sl,str(len(p.slides)).zfill(2),12.2,7.15,.55,.23,10,muted)
    return sl
def image(sl,item,x,y,w,h):
    try:
        b,credit,lic=photo(item)
        im=Image.open(b);iw,ih=im.size;b.seek(0);scale=min(w/iw,h/ih);pw,ph=iw*scale,ih*scale
        box(sl,x,y,w,h,'E6E0D4');sl.shapes.add_picture(b,Inches(x+(w-pw)/2),Inches(y+(h-ph)/2),width=Inches(pw),height=Inches(ph))
        text(sl,credit+' · '+lic,x,y+h+.06,w,.31,9,muted,False,item['source'])
        sl.notes_slide.notes_text_frame.text=item['name']+' | '+credit+' | '+lic+' | '+item['source']
    except Exception as e:
        print('PHOTO FAILED:',item['name'],str(e));raise
    text(sl,item['name'],x,y+h+.44,w,.40,19,dark,True,item['source'])
def pair(k,title,sub,indices):
    sl=new(k,title,sub)
    w=(12.23-.24*(len(indices)-1))/len(indices)
    for i,idx in enumerate(indices):image(sl,items[idx],.55+i*(w+.24),2.12,w,3.98)
    return sl
sl=new('Road trip','Sicily at New Year','Six sightseeing days • five-day rental car • €121.88 basic return flights')
image(sl,items[12],.55,2.1,7.8,4.0)
text(sl,'27 DEC → 3 JAN',8.65,2.36,4.12,.7,29,accent,True);text(sl,'Palermo → Agrigento → Syracuse → Etna → Taormina → Cefalù',8.65,3.2,4.1,2.1,25,dark,True)
sl=new('Flight plan','Bratislava ↔ Palermo','Prices from supplied screenshots; not booked')
for y,day,route,price,details in [(2.25,'27 DEC','18:50 BTS  →  20:55 PMO','€54.89','Wizz Air · 2h 5min'),(4.05,'2 JAN','22:20 PMO  →  00:20 BTS (+1)','€66.99','Ryanair / Buzz FR 5802 · 2h')]:
    text(sl,day,.65,y,2,.4,16,accent,True);text(sl,route,2.4,y,8,.7,26,dark,True);text(sl,price,10.8,y,2,.6,25,dark,True);text(sl,details,2.4,y+.7,8,.45,18,muted)
text(sl,'Total €121.88  •  plan the after-midnight Vienna transfer',.65,6.1,12,.5,20,accent,True)
sl=new('Route','One loop around Sicily','~700–850 km including detours; map connectors are schematic.')
mapbytes=cairosvg.svg2png(url=str(TRIP/'maps/map-dated-route.svg'),output_width=1400)
sl.shapes.add_picture(io.BytesIO(mapbytes),Inches(.55),Inches(2.05),height=Inches(4.88))
text(sl,'2 nights Palermo\n1 Agrigento\n1 Syracuse\n1 Catania / Nicolosi\n1 Taormina area',8.2,2.4,4.5,2.7,23,dark,True)
text(sl,'Car: 29 Dec → 2 Jan\nNo car in Palermo',8.2,5.48,4.5,1.1,19,accent,True)
pair('28 December','Palermo','Morning market • Norman Palace • historic cathedral',[0,1,2])
pair('28 December','Monreale','Afternoon mosaics and cloister; return to Palermo',[3])
pair('29 December','Agrigento','Valley of the Temples; white cliffs only if time and legal access permit',[4,5])
pair('30 December','Mosaics & Ortigia','Villa Romana del Casale in the morning; Syracuse by evening',[6,7])
pair('31 December','Syracuse to Catania','Neapolis or optional Noto; New Year’s Eve in Catania',[8,9,10])
pair('1 January','Etna & Taormina','Check road, weather and holiday opening; swap days if needed',[11,12])
pair('2 January','Cefalù','Leave by 15:00; return car by 18:30; flight at 22:20',[13])
pair('Longer trip only','Three worthwhile extensions','Not included in the fixed six-day loop',[14,15,16])
sl=new('Budget','Estimated €738–1,230','Per solo traveler; indicative, before extra insurance or night transfer.')
for j,(label,amount) in enumerate([('Flights','€122'),('Ground transfers','€26–48'),('5-day rental','€75–175'),('Fuel / parking / tolls','€100–155'),('6 hotel nights','€240–420'),('Food / admissions','€175–310')]):
    x=.6+(j%2)*6.15;y=2.2+(j//2)*1.3;text(sl,label,x,y,5.8,.4,17,muted);text(sl,amount,x,y+.4,5.8,.6,29,dark,True)
sl=new('Before booking','Four things to confirm','No reservations have been made.')
for j,body in enumerate(['After-midnight transfer from Bratislava on 3 Jan','Rental deposit, winter equipment, city pickup / PMO return','New Year’s Day opening hours and Etna road / weather conditions','Parking outside ZTL and New Year’s Eve dinner reservation']):
    text(sl,str(j+1).zfill(2),.65,2.2+j*1.03,1,.6,22,accent,True);text(sl,body,1.55,2.2+j*1.03,11,.8,23,dark,True)
text(sl,'Full itinerary and photo credits',.65,6.55,11,.4,18,accent,True,'https://github.com/Persie0/TravelRoutes/tree/main/itineraries/Italy-Sicily')
p.save(OUT/'Sicily-New-Year-Road-Trip.pptx')
print('Created',OUT/'Sicily-New-Year-Road-Trip.pptx',len(p.slides),'slides')
