#!/usr/bin/env python3
"""Render Austria day-trip cluster maps from repository GeoJSON (stdlib only)."""
import json, math, html, pathlib
root=pathlib.Path(__file__).resolve().parents[2]/"itineraries"/"Austria"/"maps"
points=json.loads((root/"stops.geojson").read_text())["features"]
borders=json.loads((root/"states.geojson").read_text())["features"]
colors=["#b45309","#047857","#0369a1","#be185d","#7c3aed","#0f766e","#a16207","#4338ca","#166534","#be123c","#9333ea","#075985","#c2410c","#15803d","#475569","#9a3412","#7c2d12","#1d4ed8","#047857","#9333ea","#be185d"]
def render(city):
    xmin,xmax,ymin,ymax=(16.26,16.49,48.13,48.30) if city else (14.98,17.00,47.57,48.93)
    w=880; h=690; left=55; top=64; mw=570; mh=555
    ratio=math.cos(math.radians((ymin+ymax)/2))
    scale=min(mw/((xmax-xmin)*ratio),mh/(ymax-ymin))
    def xy(c): return (left+(mw-(xmax-xmin)*ratio*scale)/2+(c[0]-xmin)*ratio*scale,top+(mh-(ymax-ymin)*scale)/2+(ymax-c[1])*scale)
    def path(ring): return "M"+" L".join(f"{x:.1f},{y:.1f}" for x,y in map(xy,ring))+" Z"
    a=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}"><rect width="100%" height="100%" fill="#fff"/><style>text{{font-family:Arial,sans-serif;fill:#172b3a}}</style>',
       '<text x="35" y="34" font-size="24" font-weight="bold">'+("Vienna — local sightseeing clusters" if city else "Vienna — regional day-trip clusters")+'</text>',
       '<text x="35" y="53" font-size="12">Ranked sight locations • numbers match route files • not transit tracks</text>',
       f'<defs><clipPath id="m"><rect x="{left}" y="{top}" width="{mw}" height="{mh}"/></clipPath></defs><rect x="{left}" y="{top}" width="{mw}" height="{mh}" fill="#f3f6f8" stroke="#b3c0c9"/><g clip-path="url(#m)">']
    for f in borders:
        for poly in f["geometry"]["coordinates"]:
            a.append('<path d="'+" ".join(path(r) for r in poly)+'" fill="'+("#e5ecd9" if f["properties"]["name"] in ("Wien","Burgenland","Niederösterreich") else "#e8e8e8")+'" fill-rule="evenodd" stroke="#9eaaa5" stroke-width="1"/>')
    groups={}
    for f in points:
        p=f["properties"]; n=int(p["route"][:2]); c=f["geometry"]["coordinates"]
        if p["kind"]!="sights" or (city and not (n>=17 or p["id"]=="kahlenberg")) or (not city and n>=17): continue
        if not (xmin<=c[0]<=xmax and ymin<=c[1]<=ymax): continue
        groups.setdefault(n,[]).append((c,p))
        x,y=xy(c); a.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4.3" fill="{colors[n-1]}" stroke="white" stroke-width="1"><title>{html.escape(p["name"])}</title></circle>')
    # Label one cluster anchor; offset overlapping labels, not the underlying geographic points.
    used=[]
    for n,vals in sorted(groups.items()):
        x,y=xy(vals[0][0]); candidates=[(x+10,y-12),(x+10,y+13),(x-22,y-12),(x-22,y+13),(x+10,y-29),(x-22,y+29),(x+29,y),(x-39,y),(x+27,y-30),(x-30,y-30),(x+32,y+30)]
        tx,ty=next(((xx,yy) for xx,yy in candidates if all(abs(xx-u)>23 or abs(yy-v)>19 for u,v in used) and left+12<xx<left+mw-12 and top+12<yy<top+mh-12),candidates[-1]); used.append((tx,ty))
        a.append(f'<path d="M{x:.1f},{y:.1f} L{tx:.1f},{ty:.1f}" stroke="{colors[n-1]}" stroke-width="1" opacity=".8"/><circle cx="{tx:.1f}" cy="{ty:.1f}" r="10" fill="{colors[n-1]}" stroke="white"/><text x="{tx:.1f}" y="{ty+3.5:.1f}" text-anchor="middle" font-size="10" font-weight="bold" style="fill:white">{n:02}</text>')
    if not city:
        x,y=xy([16.3738,48.2082]); a.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="6" fill="#172b3a" stroke="white" stroke-width="2"/><text x="{x+9:.1f}" y="{y+16:.1f}" font-size="13" font-weight="bold">Vienna</text>')
    a.append('</g>')
    a.append('<text x="636" y="78" font-size="15" font-weight="bold">Day trips</text>')
    names={1:"Wachau",2:"Carnuntum / Donau-Auen",3:"Seewinkel",4:"Eisenstadt / Rust",5:"Baden / Heiligenkreuz",6:"Kreuzenstein / Klosterneuburg",7:"Göttweig / Grafenegg",8:"Schallaburg / St. Pölten",9:"Thayatal / Hardegg",10:"Semmering",11:"Forchtenstein",12:"Ötschergräben",13:"Rax",14:"Schneeberg",15:"Hohe Wand",16:"Myrafälle",17:"Imperial centre",18:"Museum quarter",19:"Schönbrunn",20:"Art / south Vienna",21:"Prater"}
    for i,n in enumerate(sorted(groups)):
        y=100+i*28
        a.append(f'<circle cx="647" cy="{y-4}" r="9" fill="{colors[n-1]}"/><text x="647" y="{y-1}" text-anchor="middle" font-size="9" style="fill:white">{n:02}</text><text x="662" y="{y}" font-size="11">{html.escape(names[n])}</text>')
    km=5 if city else 20; bar=km/111.2*scale
    a.append(f'<path d="M65,640 h{bar:.1f}" stroke="#172b3a" stroke-width="3"/><text x="65" y="656" font-size="11">{km} km approx.</text><text x="575" y="640" font-size="13">↑ N</text><text x="35" y="679" font-size="10">Boundaries: Statistik Austria / Flooh Perlot, CC BY 4.0 • locations: TopTravelList • equirectangular local projection</text></svg>')
    (root/("map-vienna.svg" if city else "map-regional.svg")).write_text("\n".join(a)+"\n")
if __name__=="__main__":
    render(False); render(True)
