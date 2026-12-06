"""Generate repository-hosted SVG cards. No third-party stats API or dependencies."""
from collections import Counter
from datetime import date, timedelta, datetime, timezone
from html import escape
from pathlib import Path
import json, os, urllib.request

ROOT = Path(__file__).resolve().parents[1] / 'assets'
USER = 'SaloniK9'
COLORS = ['#a78bfa','#42d8c5','#60a5fa','#fbbf24','#f472b6','#94a3b8']

def svg(w,h,body,title):
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{escape(title,quote=True)}"><title>{escape(title)}</title><defs><linearGradient id="bg" x2="1" y2="1"><stop stop-color="#1b2032"/><stop offset="1" stop-color="#111c28"/></linearGradient></defs><rect x=".5" y=".5" width="{w-1}" height="{h-1}" rx="14" fill="url(#bg)" stroke="#3a4058"/><g font-family="-apple-system,BlinkMacSystemFont,Segoe UI,Arial,sans-serif">{body}</g></svg>'''

def txt(x,y,s,size=13,color='#b9c3d6',weight=400,anchor='start'):
    return f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" font-weight="{weight}" text-anchor="{anchor}">{escape(str(s))}</text>'

def save(name, data):
    (ROOT/name).write_text(data,encoding='utf-8')

def base(title): return txt(18,28,title,15,'#f1f4fa',650)

def stats(total, repos, updated, period):
    b=base('GitHub stats')+txt(18,72,total,34,COLORS[0],700)+txt(18,92,'Contributions · '+period,12)+txt(18,120,f'{repos} public repositories',13,'#e0e6f0',600)+txt(18,145,updated,10,'#9caac0')
    return svg(270,160,b,'GitHub stats: '+str(total)+' contributions, '+str(repos)+' public repositories')

def streak(current,longest,updated):
    b=base('Contribution streak')
    for x,n,l,c in [(75,current,'Current streak',COLORS[0]),(195,longest,'Longest streak',COLORS[1])]:
        b+=txt(x,78,n,36,c,700,'middle')+txt(x,99,l,12,'#c4cde0',500,'middle')
    b+='<path d="M135 49v60" stroke="#40475d"/>'+txt(135,145,updated,10,'#9caac0',400,'middle')
    return svg(270,160,b,f'Current streak {current} days; longest streak {longest} days')

def languages(counts=None):
    b=base('Top languages')
    if not counts:
        b+=txt(18,58,'Languages in pinned projects',12)+txt(18,85,'Python · JavaScript',15,COLORS[0],600)+txt(18,108,'TypeScript · Java',15,COLORS[1],600)+txt(18,145,'Breakdown after first refresh',10)
    else:
        total=sum(counts.values()); items=counts.most_common(5); x=18
        for i,(name,n) in enumerate(items):
            w=234*n/total; b+=f'<rect x="{x:.2f}" y="40" width="{w:.2f}" height="8" rx="2" fill="{COLORS[i]}"/>'; x+=w
        if x<252: b+=f'<rect x="{x:.2f}" y="40" width="{252-x:.2f}" height="8" rx="2" fill="#64748b"/>'
        for i,(name,n) in enumerate(items):
            y=65+18*i; b+=f'<circle cx="22" cy="{y-4}" r="3.5" fill="{COLORS[i]}"/>'+txt(32,y,name[:23],12,'#dce3ef')+txt(252,y,f'{n/total:.0%}',12,'#dce3ef',500,'end')
        b+=txt(18,154,'Public, owned non-fork repos · bytes',9)
    return svg(270,160,b,'Top languages in public repositories')

def activity(weeks=None, updated=''):
    b=txt(24,30,'A year in commits & contributions',17,'#f1f4fa',650)+txt(816,30,updated,11,'#aab6ca',400,'end')
    if not weeks:
        b+=txt(420,82,'Live contribution grid appears after the first GitHub Actions refresh.',14,'#c6d0e3',500,'middle')+txt(420,105,'Open the GitHub profile to see the live calendar meanwhile.',12,'#aab6ca',400,'middle')
        return svg(840,130,b,'Contribution grid: refresh pending')
    step=14.4; x0=35; y0=49; palette=['#293247','#414065','#6352a4','#8c78d9','#5be0c7']
    for i,week in enumerate(weeks):
        for d in week['contributionDays']:
            n=d['contributionCount']; lev=0 if n==0 else 1 if n==1 else 2 if n<=3 else 3 if n<=6 else 4
            x=x0+i*step; y=y0+d['weekday']*step
            b+=f'<rect x="{x:.1f}" y="{y:.1f}" width="11" height="11" rx="2" fill="{palette[lev]}"><title>{d["date"]}: {n} contributions</title></rect>'
    # Decorative slow scan line; data remains visible when motion is disabled.
    b+='<style>@media (prefers-reduced-motion: reduce){.scan{display:none}}</style><g class="scan" opacity=".35"><rect x="35" y="46" width="2" height="101" fill="#a7f3e5"><animate attributeName="x" values="35;800;35" dur="18s" repeatCount="indefinite"/></rect></g>'
    b+=txt(35,169,'Less',10); b+=''.join(f'<rect x="{67+i*14}" y="160" width="10" height="10" rx="2" fill="{c}"/>' for i,c in enumerate(palette)); b+=txt(142,169,'More',10)+txt(805,169,'Public GitHub contribution calendar',10,'#aab6ca',400,'end')
    return svg(840,185,b,'Animated public GitHub contribution calendar')

def request(url, payload=None):
    token=os.environ['GH_TOKEN']; headers={'Authorization':f'Bearer {token}','Accept':'application/vnd.github+json','User-Agent':'SaloniK9-profile-stats'}
    if payload: headers['Content-Type']='application/json'
    with urllib.request.urlopen(urllib.request.Request(url,data=json.dumps(payload).encode() if payload else None,headers=headers),timeout=30) as r: return json.load(r)

def main():
    q='''query($login:String!){user(login:$login){contributionsCollection{contributionCalendar{totalContributions weeks{contributionDays{date weekday contributionCount}}}}}}'''
    data=request('https://api.github.com/graphql',{'query':q,'variables':{'login':USER}})
    if data.get('errors'): raise RuntimeError(str(data['errors']))
    cal=data['data']['user']['contributionsCollection']['contributionCalendar']; weeks=cal['weeks']
    days={date.fromisoformat(d['date']):d['contributionCount'] for w in weeks for d in w['contributionDays']}
    longest=run=0; prev=None
    for d,n in sorted(days.items()):
        run=(run+1 if prev and d==prev+timedelta(days=1) else 1) if n else 0; longest=max(longest,run); prev=d
    end=max(days); end=end if days[end] else end-timedelta(days=1); current=0
    while days.get(end,0)>0: current+=1; end-=timedelta(days=1)
    user=request(f'https://api.github.com/users/{USER}'); counts=Counter(); page=1
    while True:
        repos=request(f'https://api.github.com/users/{USER}/repos?per_page=100&page={page}&type=owner')
        for repo in repos:
            if not repo['fork'] and not repo['private'] and repo['name'].lower()!=USER.lower(): counts.update(request(repo['languages_url']))
        if len(repos)<100: break
        page+=1
    stamp='Updated '+datetime.now(timezone.utc).strftime('%d %b %Y')
    # Fetch all data before replacing any local assets.
    for name,content in [('stats.svg',stats(cal['totalContributions'],user['public_repos'],stamp,'past year')),('streak.svg',streak(current,longest,'Past year · '+stamp[8:])),('languages.svg',languages(counts)),('activity.svg',activity(weeks,stamp))]: save(name,content)

if __name__=='__main__':
    if '--snapshot' in __import__('sys').argv:
        save('stats.svg',stats(220,21,'Screenshot · 06 Dec 2026','lifetime'))
        save('streak.svg',streak(1,3,'Screenshot · 06 Dec 2026'))
        save('languages.svg',languages()); save('activity.svg',activity())
    else: main()
