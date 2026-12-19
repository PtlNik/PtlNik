"""Render Nik's profile. Run with --refresh to update JSON from GitHub first."""
import base64
import calendar
import json
import math
import os
import subprocess
import sys
import tempfile
from datetime import date, datetime, timedelta, timezone
from html import escape
from pathlib import Path
from urllib.request import Request, urlopen
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parent
DATA = ROOT / 'contributions.json'
STATIC = os.getenv('STATIC') == '1'
GH = 'https://github.com/PtlNik'
GREEN, INK, GRAY, LINE, PAPER, PALE = '#527260','#202924','#5e6962','#d9dfda','#f7f8f6','#eef1ed'
DAY = timedelta(days=1)


def refresh():
    now = datetime.now(timezone.utc)
    start = (now - 364*DAY).replace(hour=0, minute=0, second=0, microsecond=0)
    query = """query($start: DateTime!, $end: DateTime!) {
      user(login:"PtlNik") { contributionsCollection(from:$start,to:$end) {
        contributionCalendar { weeks { contributionDays { date contributionCount } } }
      } }
    }"""
    body = dict(query=query, variables=dict(start=start.isoformat(), end=now.isoformat()))
    request = Request('https://api.github.com/graphql', json.dumps(body).encode(),
                      {'Authorization':'Bearer '+os.environ['GH_TOKEN'], 'Content-Type':'application/json'})
    with urlopen(request, timeout=40) as response:
        result = json.load(response)
    if result.get('errors'):
        raise RuntimeError(result['errors'])
    weeks = result['data']['user']['contributionsCollection']['contributionCalendar']['weeks']
    counts = {d['date']: d['contributionCount'] for w in weeks for d in w['contributionDays']}
    # Reject incomplete API responses before replacing the last good snapshot.
    days = {}
    for i in range(365):
        key = (start.date()+i*DAY).isoformat()
        if counts[key]:
            days[key] = counts[key]
    snapshot = dict(through=now.date().isoformat(), days=days)
    DATA.write_text(json.dumps(snapshot, indent=2)+'\n', encoding='utf8')


def font(chars):
    with tempfile.TemporaryDirectory() as temp:
        path = Path(temp)/'subset.woff'
        # fontTools.subset is the pyftsubset CLI entry point.
        subprocess.run([sys.executable,'-m','fontTools.subset',str(ROOT/'fonts/DMMono-Medium.ttf'),
                        '--flavor=woff','--text='+''.join(sorted(set(chars))),
                        '--output-file='+str(path)],check=True)
        return base64.b64encode(path.read_bytes()).decode()


def txt(x,y,s,size=18,color=INK,bold=False,anchor='start',spacing=0,mono=False):
    face = ' class="mono"' if mono else ''
    return (f'<text{face} x="{x}" y="{y}" text-anchor="{anchor}" font-size="{size}" '
            f'letter-spacing="{spacing}" font-weight="{700 if bold else 400}" fill="{color}">'
            f'{escape(str(s))}</text>')


def label(x,y,s,anchor='start',size=15,color=GREEN):
    return txt(x,y,s,size,color,anchor=anchor,spacing=1,mono=True)


def box(x,y,w,h,c,r=0):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{c}"/>'


def arrow(x,y):
    return (f'<path transform="translate({x} {y})" d="M0 18 18 0M2 0H18V16" '
            f'fill="none" stroke="{GREEN}" stroke-width="2.6" stroke-linecap="round"/>')


def card(name,alt,body,h,delay,w=960,bg=PAPER,link=None):
    words = ''.join(el.text or '' for el in ET.fromstring('<g>'+body+'</g>').findall('.//text[@class="mono"]'))
    css = f"""@font-face{{font-family:DM;src:url(data:font/woff;base64,{font(words)}) format("woff")}}
    text{{font-family:Arial,Helvetica,sans-serif}}.mono{{font-family:DM,monospace}}"""
    glint = ''
    if not STATIC:
        css += f"""
        .moving{{display:none}}
        @media (prefers-reduced-motion:no-preference){{
          .moving{{display:inline}}
          .enter{{animation:rise .52s {delay:.2f}s both ease-out}}
          .bar{{transform-box:fill-box;transform-origin:bottom;animation:grow .55s calc({delay:.2f}s + var(--lag)) both ease-out}}
        }}
        @keyframes rise{{from{{opacity:0;transform:translateY(9px)}}to{{opacity:1;transform:none}}}}
        @keyframes grow{{from{{transform:scaleY(0)}}to{{transform:scaleY(1)}}}}
        @media (prefers-reduced-motion:reduce){{*{{animation:none!important}}.moving{{display:none!important}}}}"""
        # SMIL only drives a decorative overlay. Its static and reduced-motion state is absent.
        glint = (f'<g class="moving"><rect x="-90" y="1" width="86" height="2" fill="{GREEN}">'
                 f'<animate attributeName="x" from="-90" to="{w}" begin="{delay:.2f}s" dur=".78s" fill="freeze"/>'
                 '</rect></g>')
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">'
           f'<title>{escape(alt)}</title><style>{css}</style>'
           f'<rect x=".5" y=".5" width="{w-1}" height="{h-1}" rx="18" stroke="{LINE}" fill="{bg}"/>'
           f'<g class="enter">{body}</g>{glint}</svg>')
    ET.fromstring(svg)
    path = 'cards/'+name+'.svg'
    (ROOT/path).write_text(svg,encoding='utf8')
    width = '100%' if w==960 else '32.5%'
    tag = f'<img src="{path}" width="{width}" alt="{escape(alt)}">'
    return f'<a href="{escape(link)}">{tag}</a>' if link else tag


def hero():
    # A small lakeside landscape, drawn entirely with SVG geometry.
    art = '<clipPath id="lake"><rect x="638" y="22" width="300" height="232" rx="13"/></clipPath>'
    art += '<g clip-path="url(#lake)">'+box(638,22,300,232,'#dee7de')
    art += '<circle cx="835" cy="94" r="44" fill="#fffff8"/>'
    for i,c in enumerate(['#c0d0c3','#91ab99',GREEN]):
        ridge = ' '.join(f'{x},{round(125+i*22+18*math.sin(x/54+i*3)+5*math.sin(x/18+i))}' for x in range(635,945,3))
        art += f'<polygon points="635,205 {ridge} 945,205" fill="{c}"/>'
    art += box(638,183,300,76,'#b3c9bb')
    for i in range(17):
        art += box(805+17*math.sin(i*9),186+4*i,60-i*3,1.7,PAPER)
    for x,ground,height in [(654,224,153),(698,216,99),(722,222,72),(915,235,118),(887,241,68),(942,233,158)]:
        for i in range(4):
            y = ground-height+i*height*.18
            a = (i+2)*height*.045
            art += f'<path fill="{INK}" d="M{x} {y}l-{a} {height*.42}h{2*a}Z"/>'
    art += f'<path fill="{INK}" d="M634 205Q728 205 803 260H634ZM940 210Q893 217 847 260H940Z"/></g>'
    bio = 'I build web apps and explore networking and cloud computing.'
    body = (label(40,61,'SOFTWARE ENGINEERING STUDENT')+
            txt(36,153,'Nik Patel.',94,INK,True,spacing=-5)+
            
            txt(40,209,bio,19,GRAY)+art)
    return card('hero','Nik Patel, software engineering student. '+bio,body,276,0)


def tiles():
    links = [('Portfolio',GH+'/portfolio','M0 6H11L15 10H30V28H0Z'),
             ('LinkedIn','https://www.linkedin.com/in/nikkikumar-patel-571195247','M3 11V28M3 4V5M12 28V11M12 19C12 8 27 8 27 18V28'),
             ('Email','mailto:nickptl07@gmail.com','M0 5H30V27H0ZM0 6L15 18L30 6')]
    row = []
    for i,(name,url,icon) in enumerate(links):
        body = (f'<path transform="translate(24 28)" d="{icon}" stroke="{GREEN}" stroke-width="3" '
                'stroke-linecap="round" stroke-linejoin="round" fill="none"/>'+
                label(73,54,name,size=25,color=INK)+arrow(265,35))
        row.append(card('link-portfolio' if i==0 else name.lower(),name,body,90,.32+i*.13,312,PALE,url))
    return ''.join(row)


def charts():
    data = json.loads(DATA.read_text(encoding='utf8'))
    end = date.fromisoformat(data['through'])
    start = end-364*DAY
    counts = {d:data['days'].get(d.isoformat(),0) for d in (start+i*DAY for i in range(365))}
    months = {}
    streak = best = active = 0
    for d,n in counts.items():
        key = d.replace(day=1)
        months[key] = months.get(key,0)+n
        active += int(n>0)
        streak = streak+1 if n else 0
        best = max(best,streak)
    current = streak
    if not counts[end]:
        while current<364 and counts[end-(current+1)*DAY]:
            current += 1
    peak = max(counts,key=counts.get)
    busiest = f'{peak:%b %d} ({counts[peak]})' if active else 'None'
    total = sum(counts.values())
    period = f'{start:%d %b %Y} - {end:%d %b %Y}'
    body = txt(38,57,'Monthly contributions',34,INK,True,spacing=-1)+label(922,54,period,'end')
    body += box(40,239,880,1,LINE)
    step = 880/len(months)
    for i,(month,n) in enumerate(months.items()):
        x = round(40+step*(i+.5))
        h = round(122*n/max(1,max(months.values())))
        color = GREEN if n==max(months.values()) else '#95ad9d'
        body += (f'<g class="bar" style="--lag:{i*.035:.3f}s">'+box(x-19,239-h,38,h,color,5)+'</g>'+
                 txt(x,229-h,n,17,INK,True,'middle')+label(x,266,calendar.month_abbr[month.month],'middle',14,GRAY))
    body += box(40,289,880,1,LINE)
    stats = [('CURRENT STREAK','1 day' if current==1 else f'{current} days'),('BEST STREAK','1 day' if best==1 else f'{best} days'),
             ('ACTIVE DAYS',active),('BUSIEST DAY',busiest)]
    for i,(key,value) in enumerate(stats):
        x = 40+i*220
        body += label(x,324,key,size=14)+txt(x,363,value,29,INK,True)
    alt = f'{period}. {total} contributions, {current} day streak, best streak {best} days, {active} active days. Busiest day {busiest}.'
    chart = card('monthly',alt,body,395,.76,bg='#fff')
    shades = ['#e7ece7','#c5d6c9','#a1bbaa','#789985',GREEN]
    grid = txt(38,54,f'{total} contributions',33,INK,True,spacing=-1)+label(922,52,'LAST 365 DAYS','end')
    offset = (start.weekday()+1)%7
    for i,(d,n) in enumerate(counts.items()):
        col,row = divmod(offset+i,7)
        x,y = 79+col*16,109+row*16
        if d.day==1 and col<=50:
            grid += label(x,94,d.strftime('%b'),size=13,color=GRAY)
        level = sum(n>=v for v in (1,2,4,7))
        grid += box(x,y,13,13,shades[level],3)
    for i,s in [(1,'Mo'),(3,'We'),(5,'Fr')]:
        grid += label(40,120+16*i,s,size=14,color=GRAY)
    grid += label(40,253,period,size=14,color=GRAY)+label(721,253,'Less',size=14,color=GRAY)
    grid += ''.join(box(772+19*i,241,14,14,c,3) for i,c in enumerate(shades))+label(878,253,'More',size=14,color=GRAY)
    return chart,card('calendar',alt,grid,278,2.52,bg='#fff',link=GH)


def projects():
    items = [
        ('Drive_FI','DriveFI','Riders offer a fare. Drivers can accept it or suggest a new price.','JAVASCRIPT',
         '<path d="M22 90C130 90 12 23 119 23" stroke-dasharray="6 6"/><circle cx="22" cy="90" r="8"/><circle cx="119" cy="23" r="8"/>'),
        ('restaurant-cards','TasteTrail','Browse Finnish restaurants by cuisine, price range and rating.','JAVASCRIPT',
         '<circle cx="72" cy="57" r="39"/><circle cx="72" cy="57" r="29"/><path d="M14 19V48Q22 60 30 48V19M22 19V96M125 95V19Q111 31 117 62H125"/>'),
        ('portfolio','Personal portfolio','My projects, background and what I’m learning in software engineering.','HTML / CSS',
         '<rect x="14" y="16" width="116" height="82" rx="8"/><path d="M14 36H130M26 26H30M38 26H42M38 57H75M38 70H62M88 51H114V82H88Z"/>')]
    for i,(slug,title,summary,stack,icon) in enumerate(items):
        body = (box(20,20,145,116,'#e1ebe2',12)+
                f'<g transform="translate(20 20)" fill="none" stroke="{GREEN}" stroke-width="3" stroke-linecap="round">{icon}</g>'+
                label(193,42,f'0{i+1}  /  {stack}',size=14)+txt(192,84,title,36,INK,True,spacing=-1)+
                txt(193,119,summary,19,GRAY)+arrow(896,34))
        yield card(slug,title+'. '+summary,body,156,1.52+i*.33,link=GH+'/'+slug)


def main():
    if '--refresh' in sys.argv:
        refresh()
    (ROOT/'cards').mkdir(exist_ok=True)
    monthly,graph = charts()
    rows = [hero(),tiles(),monthly,*projects(),graph]
    page = '\n\n'.join(f'<p align="center">{row}</p>' for row in rows)+'\n'
    (ROOT/'README.md').write_text(page,encoding='utf8')
    if STATIC:
        for path in (ROOT/'cards').glob('*.svg'):
            encoded = base64.b64encode(path.read_bytes()).decode()
            page = page.replace('src="cards/'+path.name+'"','src="data:image/svg+xml;base64,'+encoded+'"')
        header = ('<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width">'
                  '<title>Nik Patel | GitHub profile</title><style>body{max-width:960px;margin:20px auto;padding:0 12px}'
                  'p{margin:0 0 12px}img{vertical-align:middle}a+a{margin-left:1.25%}</style>')
        (ROOT/'preview.html').write_text(header+page,encoding='utf8')


if __name__ == '__main__':
    main()
