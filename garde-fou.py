#!/usr/bin/env python3
import os,re,json,sys
SITE=os.path.dirname(os.path.abspath(__file__)); BASE='https://deshumidificateurappart.com'
pages=[]
for root,dirs,files in os.walk(SITE):
    if 'catalogue-parts' in root: continue
    if 'index.html' in files:
        rel=os.path.relpath(root,SITE); path='/' if rel=='.' else '/'+rel+'/'
        pages.append((path,open(os.path.join(root,'index.html')).read()))
pages.sort(); problems=[]; titles={}; metas={}; faqs={}; links_from={}
for path,h in pages:
    t=re.search(r'<title>(.*?)</title>',h); m=re.search(r'name="description" content="(.*?)"',h)
    if not t: problems.append(f'{path} title manquant')
    elif len(t.group(1))>60: problems.append(f'{path} title {len(t.group(1))} car.')
    elif t.group(1) in titles: problems.append(f'{path} title dupliqué')
    else: titles[t.group(1)]=path
    if not m: problems.append(f'{path} meta manquante')
    elif len(m.group(1))>160: problems.append(f'{path} meta {len(m.group(1))} car.')
    elif m.group(1) in metas: problems.append(f'{path} meta dupliquée')
    else: metas[m.group(1)]=path
    if len(re.findall(r'<h1[ >]',h))!=1: problems.append(f'{path} H1 != 1')
    if f'<link rel="canonical" href="{BASE}{path}">' not in h: problems.append(f'{path} canonical incorrect')
    if 'Partenaire Amazon' not in h.split('<footer>')[-1]: problems.append(f'{path} mention Partenaire Amazon absente du pied de page')
    for bad in ['prix indicatif','élimine les moisissures','guérit','air pur garanti','testé chez moi pendant']:
        if bad in h.lower() and 'aucun' not in h.lower().split(bad)[0][-40:]: problems.append(f'{path} formulation interdite: {bad}')
    if 'amazon.fr/s?' in h: problems.append(f'{path} lien recherche Amazon interdit')
    for a in re.findall(r'<a class="price" href="([^"]*)"[^>]*>(.*?)</a>',h):
        url,inner=a
        tag=re.search(r'<a class="price" href="'+re.escape(url)+r'"[^>]*>',h).group()
        if 'rel="sponsored nofollow"' not in tag: problems.append(f'{path} lien prix sans sponsored: {url}')
        if 'amazon.fr' in url and ('/dp/' not in url or 'tag=deshumidificateurappart-21' not in url): problems.append(f'{path} lien Amazon non direct ou sans tag: {url}')
        if 'class="amz"' not in inner: problems.append(f'{path} lien prix sans badge marchand: {url}')
    for ld in re.findall(r'application/ld\+json">(.*?)</script>',h):
        try:
            d=json.loads(ld)
            if d.get('@type')=='ItemList':
                for it in d['itemListElement']:
                    if 'image' not in it['item']: problems.append(f'{path} produit JSON-LD sans image')
                    if 'description' not in it['item']: problems.append(f'{path} produit JSON-LD sans description')
                    if 'brand' not in it['item']: problems.append(f'{path} produit JSON-LD sans marque')
                    for bad in ('aggregateRating','review','availability','shippingDetails','hasMerchantReturnPolicy'):
                        if bad in json.dumps(it['item']): problems.append(f'{path} donnée JSON-LD inventée interdite: {bad}')
            if d.get('@type')=='FAQPage':
                for q in d['mainEntity']:
                    if q['name'] in faqs: problems.append(f'{path} FAQ dupliquée: {q["name"]}')
                    faqs[q['name']]=path
        except Exception as e: problems.append(f'{path} JSON-LD invalide: {e}')
    links_from[path]=set(re.findall(r'href="(/[^"#]*)"',h))
paths={p for p,_ in pages}
for path,ls in links_from.items():
    for l in ls:
        if l.startswith('/assets/') or l=='/style.css': continue
        if l not in paths: problems.append(f'{path} lien mort: {l}')
for p in paths:
    if p!='/' and not any(p in ls for q,ls in links_from.items() if q!=p): problems.append(f'{p} page orpheline')
llms=open(f'{SITE}/llms.txt').read()
for p in paths:
    if f'{BASE}{p}' not in llms: problems.append(f'llms.txt sans {p}')
for path,h in pages:
    if path!='/mentions-legales/' and '"FAQPage"' not in h: problems.append(f'{path} FAQPage JSON-LD absent')
    for og in ('og:title','og:description','og:url','og:image'):
        if f'property="{og}"' not in h: problems.append(f'{path} {og} absent')
    if 'class="crumb"' not in h and path!='/': problems.append(f'{path} fil d\'Ariane absent')
sm=open(f'{SITE}/sitemap.xml').read()
for p in paths:
    if f'<loc>{BASE}{p}</loc>' not in sm: problems.append(f'sitemap sans {p}')
if sm.count('<url>')!=len(paths): problems.append('sitemap nombre URL incorrect')
for f in ['robots.txt','llms.txt','wrangler.jsonc','style.css','catalogue.md','catalogue.json']:
    if not os.path.exists(f'{SITE}/{f}'): problems.append(f'fichier manquant {f}')
print(f'{len(pages)} pages, {len(problems)} problème(s)')
for p in problems: print('-',p)
sys.exit(1 if problems else 0)
