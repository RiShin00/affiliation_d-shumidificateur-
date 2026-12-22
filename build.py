#!/usr/bin/env python3
import json, os, html, urllib.parse, shutil, re
SITE=os.path.dirname(os.path.abspath(__file__)); BASE='https://deshumidificateurappart.com'
P={p['slug']:p for p in json.load(open(f'{SITE}/catalogue.json'))}
ALL=sorted(P.values(),key=lambda p:-p['total'])
def byname(part):
    for p in ALL:
        if part.lower() in p['nom'].lower(): return p
    raise KeyError(part)
def capfmt(v):
    r=round(v); return str(r) if abs(v-r)<0.25 else f'{v:g}'
def eur(v): return f"{v:,.2f} €".replace(',',' ').replace('.',',').replace(' 00','') if v else 'Prix non vérifié'
def esc(s): return html.escape(str(s))
AMAZON_TAG='deshumidificateurappart-21'
ASINS={k:v.get('asin') for k,v in json.load(open(f'{SITE}/asins-amazon.json')).items()}
LIENS=json.load(open(f'{SITE}/liens-marchands.json'))
def buy_link(p):
    # Lien direct fiche produit uniquement, jamais de recherche : marchand au bon prix d'abord, sinon Amazon dp tagué.
    m=LIENS.get(p['slug'])
    if m: return m['url'],m['badge']
    asin=ASINS.get(p['slug'])
    if asin: return f'https://www.amazon.fr/dp/{asin}?tag='+AMAZON_TAG,'amazon'
    raise KeyError('aucun lien direct pour '+p['slug'])
def price_link(p,txt='Voir le prix ›'):
    url,badge=buy_link(p)
    return f'<a class="price" href="{esc(url)}" rel="sponsored nofollow" target="_blank">{txt} <span class="amz" aria-label="chez {esc(badge)}">{esc(badge)}</span></a>'
def img(p,cls=''):
    if os.path.exists(f"{SITE}/assets/{p['slug']}.jpg"):
        return f'<img src="/assets/{p["slug"]}.svg" alt="Photo du déshumidificateur {esc(p["nom"])}" width="800" height="800" loading="lazy">'
    return f'<img src="/assets/{p["slug"]}.svg" alt="Illustration du déshumidificateur {esc(p["nom"])}" width="600" height="600" loading="lazy">'
CRIT=[('capacite','Capacité réaliste',25),('bruit','Bruit',15),('consommation','Consommation',12),('reservoir','Réservoir / drainage',12),('reglages','Réglages',10),('encombrement','Encombrement',8),('securite','Sécurité salle de bain',8),('garantie','Garantie / entretien',5),('rapport','Rapport qualité-prix',5)]
def verdict(items):
    cards=''
    for tag,p in items:
        cards+=f'<div class="vcard"><div class="tag">{esc(tag)}</div>{img(p)}<div class="name">{esc(p["nom"])}</div><div class="sp"><b>{p["total"]}/100</b> · {eur(p["prix"])}</div>{price_link(p)}</div>'
    return f'<section class="verdict" id="verdict"><h2>Le verdict en 20 secondes</h2><div class="vgrid">{cards}</div></section>'
def frnum(v): return f'{v:g}'.replace('.',',')
def short_bullet(x):
    # Puces de carte courtes et homogènes : une idée, le chiffre utile, rien d'inventé.
    exact={
     "Capacité aussi publiée à 20 °C / 60 % HR, conditions proches d'un logement":"Capacité publiée à 20 °C / 60 % HR",
     "Consommation contenue : 136 W à 20 °C / 60 % HR ; 182 W à 30 °C / 80 % HR ; 155 W annoncés en consommation électrique sur la fiche":"Consommation contenue : 136 à 182 W",
     "Consommation contenue : 151 W à 20 °C / 60 % HR ; 198 W à 30 °C / 80 % HR":"Consommation contenue : 151 à 198 W",
     "Consommation contenue : Environ 200 W (0,2 kWh par heure à puissance nominale, fabricant)":"Consommation contenue : environ 200 W",
     "Consommation contenue : 180 W à 30 °C / 80 % HR":"Consommation contenue : 180 W",
     "Consommation élevée : 426 W (Galaxus) à 436 W (Fnac) selon revendeurs ; non publiée sur la page fabricant FR consultée":"Consommation élevée : 426 à 436 W",
     "Garantie fabricant de 5 ans incluse":"Garantie fabricant 5 ans",
     "Indice de protection contre l'eau non publié : prudence en salle de bain":"Indice IP non publié : prudence salle de bain",
     "Conditions de mesure de la capacité non publiées":"Conditions de capacité non publiées",
     "Capacité annoncée de 20 L/j pour les pièces les plus humides":"20 L/j pour pièces très humides",
     "Mode ou fonction séchage du linge":"Mode séchage du linge",
     "Prix élevé face aux modèles de capacité proche":"Prix élevé pour sa capacité",
     "Garantie non publiée sur la fiche relevée":"Garantie non publiée",
     "Encombrant et lourd : 15.2 kg":"Encombrant et lourd : 15,2 kg",
    }
    if x in exact: return exact[x]
    x=re.sub(r"Bruit annoncé dès ([0-9,]+) dB, parmi les plus bas du comparatif",r"Bruit dès \1 dB, parmi les plus bas",x)
    x=re.sub(r"Bruit annoncé de ([0-9,]+) dB, élevé pour une chambre",r"Bruit \1 dB, élevé pour une chambre",x)
    x=re.sub(r"Petit réservoir de ([0-9.]+) L, à vider souvent sans drainage",lambda m:"Petit réservoir "+m.group(1).replace('.',',')+" L, vidages fréquents",x)
    x=re.sub(r"Grand réservoir de ([0-9.]+) L, vidages espacés",lambda m:"Grand réservoir "+m.group(1).replace('.',',')+" L, vidages espacés",x)
    return x
def card(rank,label,p):
    bars=''
    for k,name,mx in [c for c in CRIT if c[0] not in ('capacite','reglages','securite')]:
        v=p['scores'][k]; bars+=f'<div class="bar"><span>{name}</span><span class="track"><span class="fill" style="display:block;width:{round(v/mx*100)}%"></span></span></div>'
    pros=''.join(f'<li>{esc(short_bullet(x))}</li>' for x in p['avantages'][:3]) or '<li>—</li>'
    cons=''.join(f'<li>{esc(short_bullet(x))}</li>' for x in p['inconvenients'][:2]) or '<li>—</li>'
    spec1=f"{capfmt(p['capacite'])} L/j annoncés"+(f" · dès {frnum(p['bruit_min'])} dB" if p.get('bruit_min') else '')
    spec2=' · '.join(x for x in [f"Réservoir {frnum(p['reservoir'])} L" if p.get('reservoir') else '', f"{frnum(p['poids'])} kg" if p.get('poids') else ''] if x)
    return f'''<article class="card"><p class="rank">#{rank} {esc(label)}</p><div class="card-head">{img(p)}<div style="min-width:0;flex:1"><div class="ttl">{esc(p['nom'])}</div>
<div class="score"><b>{p['total']}/100</b></div>
<div class="bigprice">{eur(p['prix'])}{price_link(p)}</div>
<p class="spec">{spec1}<br>{spec2}</p></div></div>
<div class="bars">{bars}</div>
<div class="proscons"><div class="pros"><h4>Avantages</h4><ul>{pros}</ul></div><div class="cons"><h4>Inconvénients</h4><ul>{cons}</ul></div></div></article>'''
def cards(items): return '<div class="cards-grid">'+''.join(card(i+1,label,p) for i,(label,p) in enumerate(items))+'</div>'
def table(items):
    rows=''
    for p in items:
        rows+=f'<tr><td>{img(p)}</td><td><b>{esc(p["nom"])}</b><br>{p["total"]}/100</td><td>{capfmt(p["capacite"])} L/j<br><small>{esc(p["conditions"])}</small></td><td>{esc(p["bruit"])}</td><td>{esc(p["conso"])}</td><td>{p["reservoir"]:g} L</td><td class="pr">{eur(p["prix"])}<br>{price_link(p)}</td></tr>'
    return f'<div class="tblwrap"><table class="cmp"><thead><tr><th>Photo</th><th>Modèle</th><th>Capacité annoncée</th><th>Bruit</th><th>Consommation</th><th>Réservoir</th><th>Prix</th></tr></thead><tbody>{rows}</tbody></table></div>'
def others(items):
    out='<h2>Autres modèles étudiés</h2>'
    for p in items:
        pros=''.join(f'<li>{esc(x)}</li>' for x in p['avantages'][:3]) or '<li>—</li>'
        cons=''.join(f'<li>{esc(x)}</li>' for x in p['inconvenients'][:3]) or '<li>—</li>'
        out+=f'''<article class="other">{img(p)}<div style="min-width:0;flex:1"><div class="nm">{esc(p['nom'])} <span class="sp">— {p['total']}/100 · {eur(p['prix'])}</span></div>
<div class="pc"><div class="pros"><h4 style="color:var(--sage)">Points forts</h4><ul>{pros}</ul></div><div class="cons"><h4 style="color:var(--red)">Points faibles</h4><ul>{cons}</ul></div></div>
<details class="more"><summary>Voir plus d'informations</summary><p>Capacité annoncée : {capfmt(p['capacite'])} L/j, {esc(p['conditions'])}. Bruit : {esc(p['bruit'])}. Consommation : {esc(p['conso'])}. Réservoir {p['reservoir']:g} L, drainage : {esc(p['drainage'])}. Hygrostat : {esc(p['hygrostat'])}. Indice de protection : {esc(p['ip'])}. Garantie : {esc(p['garantie'])}. {price_link(p)}</p></details></div></article>'''
    return out
def functable(items):
    feats=[('Mode linge',lambda p:'✓' if p['linge'].lower().startswith('oui') else '—'),
           ('Mode nuit / silence',lambda p:'✓' if (p['nuit'].lower().startswith('oui') or 'silence' in p['nuit'].lower() or 'sommeil' in p['nuit'].lower()) else '—'),
           ('Minuterie',lambda p:'✓' if p['minuterie'].lower().startswith('oui') else '—'),
           ('Drainage continu',lambda p:'✓' if p['drainage'].lower().startswith('oui') else '—'),
           ('Redémarrage auto',lambda p:'✓' if p['redemarrage'].lower().startswith('oui') else '—'),
           ('Indice IP publié',lambda p:p['ip'] if p['ip'].lower()!='non publié' else '—'),
           ('Garantie',lambda p:p['garantie'])]
    head=''.join(f'<th>{img(p)}<br>{esc(p["nom"])}<br>{eur(p["prix"])} {price_link(p)}</th>' for p in items)
    rows=''.join('<tr><td><b>'+n+'</b></td>'+''.join(f'<td>{esc(fn(p))}</td>' for p in items)+'</tr>' for n,fn in feats)
    return f'<div class="tblwrap"><table class="cmp"><thead><tr><th>Fonction</th>{head}</tr></thead><tbody>{rows}</tbody></table></div><p>« — » veut dire : non publié sur la fiche relevée, pas forcément absent. Je ne remplis jamais une case au hasard.</p>'
NAV=[('Comparatif','/deshumidificateur/'),('Studio','/deshumidificateur/studio/'),('Salle de bain','/deshumidificateur/salle-de-bain-sans-fenetre/'),('Chambre','/deshumidificateur/chambre-silencieux/'),('Linge','/deshumidificateur/sechage-linge/'),('Guides','/guides/capacite-litres-par-jour/'),('Calculateur','/outils/calculateur-deshumidificateur/')]
LOGO='<svg width="30" height="30" viewBox="0 0 48 48" aria-hidden="true"><rect x="12" y="5" width="24" height="38" rx="8" fill="#fff" stroke="#c24e12" stroke-width="3"/><path d="M24 15 q7 9 0 15 q-7 -6 0 -15" fill="#c24e12"/><line x1="17" y1="36" x2="31" y2="36" stroke="#3f7a52" stroke-width="3" stroke-linecap="round"/></svg>'
def render(pg):
    path=pg['path']; url=BASE+path
    nav=''.join(f'<a href="{u}"{" class=on" if u==path else ""}>{n}</a>' for n,u in NAV)
    crumb=''
    if path!='/':
        parts=[x for x in path.split('/') if x]
        crumb='<nav class="crumb" aria-label="Fil d\'Ariane"><a href="/">Accueil</a>'
        if len(parts)>1 and parts[0]=='deshumidificateur': crumb+=f' › <a href="/{parts[0]}/">Comparatif</a>'
        elif len(parts)>1: crumb+=f' › {esc(parts[0].replace("-"," ").capitalize())}'
        crumb+=f' › {esc(pg["crumb"])}</nav>'
    faq_html=''
    if pg.get('faq'):
        faq_html='<section class="faq" id="faq"><h2>Questions fréquentes</h2>'+''.join(f'<details><summary>{esc(q)}</summary><p>{a}</p></details>' for q,a in pg['faq'])+'</section>'
    nxt=''
    if pg.get('next'):
        nxt='<h2>À lire ensuite</h2><div class="next">'+''.join(f'<a href="{u}">{esc(t)}<span>{esc(d)}</span></a>' for t,d,u in pg['next'])+'</div>'
    ld=[{"@context":"https://schema.org","@type":"WebPage","name":pg['title'],"url":url,"inLanguage":"fr-FR",
         "author":{"@type":"Person","name":"Mathieu"},"publisher":{"@type":"Organization","name":"Déshumidificateur Appart","url":BASE}}]
    if path=='/': ld.append({"@context":"https://schema.org","@type":"WebSite","name":"Déshumidificateur Appart","url":BASE})
    if pg.get('faq'): ld.append({"@context":"https://schema.org","@type":"FAQPage","mainEntity":[{"@type":"Question","name":q,"acceptedAnswer":{"@type":"Answer","text":__import__('re').sub('<[^>]+>','',a)}} for q,a in pg['faq']]})
    if pg.get('products'):
        ld.append({"@context":"https://schema.org","@type":"ItemList","itemListElement":[{"@type":"ListItem","position":i+1,"item":{"@type":"Product","name":p['nom'],"image":BASE+'/assets/'+p['slug']+'.svg',"description":f"Déshumidificateur {p['nom']} : {p['technologie']}. Capacité annoncée {capfmt(p['capacite'])} L/j.",**({"brand":{"@type":"Brand","name":p['marque']}} if p.get('marque') and len(p['marque'])<=30 else {}),**({"offers":{"@type":"Offer","price":p['prix'],"priceCurrency":"EUR"}} if p['prix'] else {})}} for i,p in enumerate(pg['products'])]})
    if path!='/':
        items=[{"@type":"ListItem","position":1,"name":"Accueil","item":BASE+'/'}]
        parts=[x for x in path.split('/') if x]
        if len(parts)>1: items.append({"@type":"ListItem","position":2,"name":parts[0].replace('-',' ').capitalize(),"item":BASE+f'/{parts[0]}/'})
        items.append({"@type":"ListItem","position":len(items)+1,"name":pg['crumb'],"item":url})
        ld.append({"@context":"https://schema.org","@type":"BreadcrumbList","itemListElement":items})
    body=pg['body']
    body=body.replace('{VERDICT}',verdict(pg['verdict']) if pg.get('verdict') else '')
    body=body.replace('{CARDS}',cards(pg['cards']) if pg.get('cards') else '')
    body=body.replace('{TABLE}',table(pg['table']) if pg.get('table') else '')
    body=body.replace('{OTHERS}',others(pg['others']) if pg.get('others') else '')
    body=body.replace('{FUNC}',functable(pg['func']) if pg.get('func') else '')
    byline='<p class="byline"><b>Mathieu, l\'auteur</b> · Mis à jour le 21 décembre 2026</p>' if path=='/' else ''
    cta='<a class="cta-fixed" href="#verdict">Voir mon verdict</a>' if pg.get('verdict') else ''
    return f'''<!DOCTYPE html>
<html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(pg['title'])}</title><meta name="description" content="{esc(pg['meta'])}">
<link rel="canonical" href="{url}"><meta property="og:title" content="{esc(pg['title'])}"><meta property="og:description" content="{esc(pg['meta'])}">
<meta property="og:url" content="{url}"><meta property="og:type" content="website"><meta property="og:image" content="{BASE}/assets/hero-appart.svg">
<link rel="icon" href="/assets/favicon.svg" type="image/svg+xml"><link rel="stylesheet" href="/style.css">
{''.join('<script type="application/ld+json">'+json.dumps(x,ensure_ascii=False)+'</script>' for x in ld)}
</head><body><div class="progress" id="prog"></div>
<header class="top"><div class="top-in"><a class="logo" href="/">{LOGO}Déshumidificateur <em>Appart</em></a><nav class="main" aria-label="Navigation principale">{nav}</nav></div></header>
<main class="wrap">{crumb}<h1>{esc(pg['h1'])}</h1>{byline}{body}{faq_html}{nxt}</main>
<footer><nav><a href="/a-propos/">À propos</a><a href="/methode/">Ma méthode</a><a href="/contact/">Contact</a><a href="/mentions-legales/">Mentions légales</a></nav>
<p>Déshumidificateur Appart — je compare les fiches fabricants, je ne prétends pas avoir tout testé chez moi.</p>
<p class="affil">En tant que Partenaire Amazon, je réalise un bénéfice sur les achats remplissant les conditions requises. Si tu achètes via un lien « Voir le prix », je peux toucher une commission, sans surcoût pour toi. Les prix affichés sont ceux relevés chez les marchands ; ils peuvent changer.</p></footer>
{cta}<script>addEventListener('scroll',()=>{{const h=document.documentElement;document.getElementById('prog').style.width=(h.scrollTop/(h.scrollHeight-h.clientHeight)*100)+'%'}})</script>
</body></html>'''

ONE12=byname('Arete One 12L'); ONE20=byname('Arete One 20L'); TWO12=byname('Arete Two 12L')
PRO=byname('Pro Breeze'); COM10=byname('Aqua Dry'); COM16=byname('MDDF-16')
TTK53=byname('TTK 53'); TTK66=byname('TTK 66'); MDK11=byname('MDK11'); MDK21=byname('MDK21')
SHINCO=byname('Shinco'); AIRME=byname('MADINE'); ROW16=byname('DH5260'); DDSX=byname('DDSX220')
DEXD=byname('DEXD214F'); GOOD=byname('GoodHome'); BLYSS=byname('Blyss'); D002=byname('D002A')
OLIMPIA=byname('Aquaria'); TTK71=byname('TTK 71'); ROWOLD=byname('DH4236')
PRICED=[p for p in ALL if p['prix']]
def why(titre,texte): return f'<section class="why"><h2>{titre}</h2><p>{texte}</p></section>'
def criteres():
    items=''.join(f'<li><span>{name}</span><b>{mx} pts</b></li>' for k,name,mx in CRIT)
    return f'''<section class="criteres"><h2>Mes critères</h2>
<p>Neuf critères, pondérations affichées. Une donnée non publiée fait perdre des points, elle n'est jamais inventée. Le détail du barème est sur ma <a href="/methode/">page méthode</a>.</p>
<ul class="crit-list">{items}</ul>
<p>Le gros chiffre sur la boîte — 12, 16, 20 litres par jour — est presque toujours mesuré à 30 °C et 80 % d'humidité, des conditions bien plus favorables que ton studio chauffé à 20 °C. Je l'affiche donc toujours avec ses conditions, et je donne un avantage aux fabricants qui publient aussi la capacité à 20 °C / 60 % HR, comme Meaco. Ensuite viennent le bruit annoncé, la consommation en watts, la taille du réservoir, le drainage, les réglages et la garantie.</p>
</section>'''
PAGES=[]
PAGES.append(dict(path='/',crumb='Accueil',
 title='Déshumidificateur studio et salle de bain | Appart',
 meta='Je compare les déshumidificateurs adaptés aux studios et salles de bain : capacité réelle, bruit, consommation et prix, scores sur fiches fabricants.',
 h1='Déshumidificateur pour petit appart',
 verdict=[('#1 Studio équilibré',ONE12),('#2 Chambre silencieuse',TWO12),('#3 Salle de bain prudente',TTK53),('#4 Linge et grande pièce',ONE20)],
 cards=[('Studio équilibré',ONE12),('Chambre silencieuse',TWO12),('Salle de bain prudente',TTK53),('Linge et grande pièce',ONE20)],
 products=[ONE12,TWO12,TTK53,ONE20],
 body=f'''<div class="hero"><p class="sub">pour un air sec, sans machine démesurée.</p>
<p class="author-quote"><b>Mathieu l'auteur</b> <i>« J'ai toujours été fasciné par la science et les mécanismes physiques. Pendant longtemps, j'ai moi aussi galéré avec l'humidité dans mon appartement, fatigué de me réveiller face à des fenêtres couvertes de buée. Je me suis donc plongé dans la science de l'hygrométrie et de l'air intérieur. J'ai compris à quel point un air sec pouvait tout changer. Aujourd'hui, je partage cette passion et mes recherches pour aider tous ceux qui, comme moi, cherchent à retrouver un logement plus sain. »</i></p>
<img class="hero-img" src="/assets/hero-appart.svg" alt="Illustration d'un déshumidificateur dans un petit appartement lumineux" width="1200" height="760">
<div class="badges"><span><b>{len(ALL)} modèles</b> étudiés</span><span><b>9 critères</b> notés</span><span><b>0</b> faux avis</span><span>Capacité <b>avec conditions</b> de mesure</span></div></div>
{{VERDICT}}
{why("D'abord, pourquoi un déshumidificateur ?","Parce qu'aérer ne suffit pas toujours : en hiver, ouvrir 10 minutes fait chuter la température sans toujours faire baisser l'humidité durablement, surtout si tu sèches du linge dedans. Mais l'inverse est vrai aussi : si ta VMC est bouchée ou si l'eau entre par le mur, aucune machine ne réglera le problème. Je commence donc toujours par le diagnostic, puis seulement par les modèles.")}
{criteres()}
<h2>Les quatre choix que je recommande</h2>
{{CARDS}}
<h2>Choisis selon ta pièce</h2>
<div class="profiles">
<a href="/deshumidificateur/studio/"><b>Studio</b><span>Dormir, vivre et sécher le linge dans une seule pièce : bruit et encombrement d'abord.</span></a>
<a href="/deshumidificateur/petit-appartement/"><b>Petit appartement</b><span>Deux pièces, une seule machine : circulation d'air et porte ouverte ou fermée.</span></a>
<a href="/deshumidificateur/salle-de-bain-sans-fenetre/"><b>Salle de bain sans fenêtre</b><span>Sécher après la douche, en sécurité électrique, sans laisser tourner une machine bruyante.</span></a>
<a href="/deshumidificateur/chambre-silencieux/"><b>Chambre silencieuse</b><span>Les modèles annoncés dès 32 à 38 dB, et ce que ces chiffres valent vraiment.</span></a>
<a href="/deshumidificateur/sechage-linge/"><b>Séchage du linge</b><span>Mode linge, capacité et consommation par session, sans humidifier tout le studio.</span></a>
<a href="/deshumidificateur/location/"><b>Location sans travaux</b><span>Solution réversible, sans perçage, qui repart avec toi au déménagement.</span></a>
</div>
<p>Mon comparatif complet classe {len(ALL)} modèles étudiés, avec un tableau fonction par fonction et les inconvénients réels de chacun. Si tu ne sais pas quelle capacité viser, mon calculateur te donne une fourchette honnête selon ta pièce, sans fausse précision.</p>
<div class="chips"><a href="/deshumidificateur/">Comparatif complet</a><a href="/outils/calculateur-deshumidificateur/">Calculateur</a><a href="/humidite/condensation/">Condensation : diagnostic</a><a href="/alternatives/absorbeur-vmc-aeration/">Absorbeur, VMC ou machine ?</a><a href="/methode/">Ma méthode de notation</a></div>''',
 faq=[("Quel déshumidificateur pour un studio de 25 m² ?","Un modèle annoncé à 12 L/jour suffit dans la plupart des cas, à condition que le bruit reste bas pour dormir dans la même pièce. Mon choix équilibré est le MeacoDry Arete One 12L, parce que sa capacité est aussi publiée à 20 °C / 60 % HR."),
      ("Un déshumidificateur consomme-t-il beaucoup d'électricité ?","Cela dépend des watts et des heures de marche. Un modèle de 200 W qui tourne 6 heures consomme 1,2 kWh. L'hygrostat change tout : il arrête la machine quand l'air est assez sec, au lieu de la laisser tourner pour rien."),
      ("Faut-il un déshumidificateur ou un absorbeur d'humidité ?","L'absorbeur convient aux placards et très petites pièces sans prise. Dès qu'il s'agit d'un studio, d'une salle de bain ou de linge à sécher, l'absorbeur est trop faible : il faut une machine électrique, ou d'abord réparer la ventilation."),
      ("Tes scores viennent-ils de tests chez toi ?","Non, et je l'assume : je compare les fiches et notices fabricants avec une grille de 9 critères affichée sur ma page méthode. Aucun faux test, aucun avis inventé.")],
 next=[('Comparatif complet','Les modèles notés, par profil','/deshumidificateur/'),('Studio','Le choix pour une pièce unique','/deshumidificateur/studio/'),('Calculateur','Quelle capacité pour ta pièce ?','/outils/calculateur-deshumidificateur/')]))

PAGES.append(dict(path='/deshumidificateur/',crumb='Comparatif',
 title='Meilleur déshumidificateur : comparatif par pièce',
 meta='Comparatif déshumidificateur noté sur fiches fabricants : studio, salle de bain, chambre silencieuse et linge, capacité avec conditions de mesure.',
 h1='Comparatif déshumidificateurs pour appart',
 verdict=[('#1 Meilleure qualité',TWO12),('#2 Grande capacité',ONE20),('#3 Studio équilibré',ONE12),('#4 Rapport qualité-prix',PRO)],
 cards=[('Meilleure qualité',TWO12),('Grande capacité',ONE20),('Studio équilibré',ONE12),('Rapport qualité-prix',PRO)],
 table=PRICED[:8], func=[TWO12,ONE20,ONE12,PRO],
 others=[p for p in PRICED[4:12]],
 products=PRICED[:8],
 body=f'''<p class="lede">Il n'y a pas un meilleur déshumidificateur dans l'absolu : il y a le bon modèle pour ta pièce. Voici mon classement calculé sur {len(ALL)} modèles étudiés, fiches fabricants à l'appui, avec la capacité toujours affichée dans ses conditions de mesure.</p>
{why("D'abord, pourquoi un déshumidificateur plutôt qu'aérer ?","Aérer et ventiler restent le premier réflexe, et je le dis dans mon guide des alternatives. Mais quand la condensation revient malgré une aération correcte, ou que le linge sèche dedans, la machine fait ce que l'aération seule ne fait plus. Fuite ou mur malade : diagnostic d'abord, pas d'achat.")}
{{VERDICT}}
<div class="chips"><a href="/deshumidificateur/petit-appartement/">Petit appartement</a><a href="#tableau">Tableau comparatif</a><a href="#cartes">Cartes notées</a><a href="#fonctions">Fonction par fonction</a><a href="/outils/calculateur-deshumidificateur/">Calculateur</a><a href="/methode/">Méthode</a></div>
<h2 id="tableau">Le tableau comparatif</h2>
<p>Les huit modèles les mieux notés parmi ceux dont le prix français est vérifié. Regarde la colonne capacité de près : 20 L/jour à 30 °C / 80 % HR ne veut pas dire 20 litres chez toi. Les fabricants qui publient aussi le chiffre à 20 °C / 60 % HR sont les plus honnêtes, et je les récompense dans le score.</p>
{{TABLE}}
<h2 id="cartes">Les quatre choix que je recommande</h2>
{{CARDS}}
<h2 id="fonctions">Fonction par fonction</h2>
{{FUNC}}
<h2>Comment je note</h2>
<p>Neuf critères, pondérations affichées : capacité réaliste 25 points, bruit 15, consommation 12, réservoir et drainage 12, réglages 10, encombrement 8, sécurité salle de bain 8, garantie 5, rapport qualité-prix 5. Une donnée non publiée fait perdre des points, elle n'est jamais inventée. Le détail du barème est sur ma <a href="/methode/">page méthode</a>.</p>
<p>Un point de vigilance que je répète partout : l'indice de protection contre l'eau est rarement publié sur ces machines. Sans indice IP confirmé par la notice, je ne présente jamais un modèle comme « adapté salle de bain » : je dis où le placer et quelles précautions prendre, dans la page dédiée.</p>
{{OTHERS}}''',
 faq=[("Quelle capacité choisir pour un appartement ?","Pour un studio ou une chambre, 10 à 12 L/jour annoncés suffisent le plus souvent. Pour sécher du linge régulièrement ou traiter une pièce très humide, vise 16 à 20 L/jour. Mon calculateur affine selon ta surface et ton usage."),
      ("Pourquoi les litres par jour sont-ils trompeurs ?","Parce qu'ils sont mesurés dans des conditions chaudes et très humides, souvent 30 °C et 80 % HR. À 20 °C dans un logement, l'extraction réelle est nettement inférieure. Je compare donc les modèles à conditions égales quand c'est possible."),
      ("Quel modèle pour une salle de bain ?","Seulement un modèle dont la notice et l'indice de protection le permettent, placé hors de portée des projections d'eau. Dans mon catalogue, le Trotec TTK 53 E publie un indice IPX2 ; pour les autres, je signale l'absence d'indice au lieu de promettre."),
      ("Le drainage continu vaut-il le coup ?","Oui si tu as une évacuation accessible : tu ne vides plus le réservoir. En location sans évacuation, un grand réservoir avec arrêt automatique est plus réaliste qu'un tuyau qui traverse la pièce.")],
 next=[('Studio','Dormir et sécher le linge dans une pièce','/deshumidificateur/studio/'),('Salle de bain sans fenêtre','Sécurité et séchage rapide','/deshumidificateur/salle-de-bain-sans-fenetre/'),('Capacité litres/jour','Le chiffre le plus trompeur du marché','/guides/capacite-litres-par-jour/')]))

PAGES.append(dict(path='/deshumidificateur/studio/',crumb='Studio',
 title='Déshumidificateur studio : lequel choisir ?',
 meta='Déshumidificateur pour studio : capacité, bruit pour dormir, réservoir et linge. Sélection notée sur fiches fabricants, sans faux test.',
 h1='Déshumidificateur studio : dormir, vivre, sécher',
 verdict=[('#1 Studio équilibré',ONE12),('#2 Le plus complet',TWO12),('#3 Rapport qualité-prix',PRO),('#4 Petit prix sérieux',COM10)],
 cards=[('Studio équilibré',ONE12),('Le plus complet',TWO12),('Rapport qualité-prix',PRO),('Petit prix sérieux',COM10)],
 table=[ONE12,TWO12,PRO,COM10,SHINCO,AIRME], func=[ONE12,TWO12,PRO,COM10],
 others=[SHINCO,AIRME,GOOD,D002], products=[ONE12,TWO12,PRO,COM10],
 body=f'''<p class="lede">En studio, la machine vit avec toi : elle tourne à deux mètres du lit, elle prend de la place au sol et elle doit aussi absorber le linge qui sèche. Le bon choix n'est donc pas le plus puissant, c'est le plus équilibré.</p>
{why("D'abord, pourquoi un déshumidificateur en studio ?","Parce que tout se passe dans une seule pièce : respiration la nuit, douche, cuisine et linge. L'humidité monte vite et la buée du matin en est le symptôme. Aérer reste indispensable, mais en hiver tu ne peux pas laisser la fenêtre ouverte des heures. La machine prend le relais, à condition de ne pas te réveiller.")}
{{VERDICT}}
<h2>Quelle capacité pour un studio ?</h2>
<p>Pour 20 à 30 m² chauffés normalement, un modèle annoncé à 12 L/jour est le bon format. Attention au piège : ce chiffre est mesuré à 30 °C / 80 % HR. Le MeacoDry Arete One 12L publie aussi 5,23 L/jour à 20 °C / 60 % HR : c'est ce type de transparence que je récompense, parce que c'est le chiffre proche de ta réalité. Un 20 L/jour en studio, c'est plus de bruit, plus de place et plus de watts pour un gain faible.</p>
<h2>Le bruit, critère numéro un</h2>
<p>Tu dors dans la pièce traitée. Vise un modèle annoncé dès 35 à 38 dB en vitesse basse, avec un mode nuit. Les dB fabricants ne sont pas toujours mesurés pareil, donc je compare les ordres de grandeur, pas les décimales. Astuce simple : fais tourner la machine en fin de journée avec l'hygrostat réglé, plutôt que toute la nuit à pleine vitesse.</p>
{{TABLE}}
<h2>Ma sélection studio</h2>
{{CARDS}}
<h2>Fonction par fonction</h2>
{{FUNC}}
<h2>Où le placer, et le réservoir</h2>
<p>Laisse de l'air circuler autour de l'appareil, loin du mur et des rideaux, plutôt au centre de la pièce ou près de la source d'humidité. En location, le drainage par tuyau est souvent impossible : un réservoir de 2,5 L avec arrêt automatique se vide tous les un à trois jours selon l'humidité. Si tu sèches du linge souvent, regarde aussi ma page <a href="/deshumidificateur/sechage-linge/">séchage du linge</a>.</p>
{{OTHERS}}''',
 faq=[("12 L/jour suffisent-ils pour un studio de 25 m² ?","Oui dans la plupart des cas, surtout si le modèle publie sa capacité à température de logement. Si tu sèches du linge tous les jours ou si la condensation persiste malgré une bonne aération, monte en gamme ou vérifie d'abord la ventilation."),
      ("Peut-on dormir avec un déshumidificateur allumé ?","Oui si le bruit annoncé en mode nuit reste autour de 35-38 dB et que tu n'es pas très sensible. Sinon, programme-le avant le coucher avec l'hygrostat : l'air sec se maintient plusieurs heures."),
      ("Où placer le déshumidificateur dans un studio ?","Au sol, avec de l'espace libre autour des grilles, pas collé au mur ni derrière un meuble. Près du linge quand tu sèches, sinon plutôt au centre de la pièce."),
      ("Faut-il vider le réservoir souvent ?","Avec 2,5 L, compte un vidage tous les un à trois jours en usage normal. L'arrêt automatique évite les débordements quand tu oublies.")],
 next=[('Petit appartement','Deux pièces, une seule machine','/deshumidificateur/petit-appartement/'),('Chambre silencieuse','Les modèles les plus discrets la nuit','/deshumidificateur/chambre-silencieux/'),('Condensation','Buée le matin : diagnostic complet','/humidite/condensation/'),('Location sans travaux','Solutions réversibles','/deshumidificateur/location/')]))

PAGES.append(dict(path='/deshumidificateur/salle-de-bain-sans-fenetre/',crumb='Salle de bain sans fenêtre',
 title='Déshumidificateur salle de bain sans fenêtre',
 meta='Salle de bain sans fenêtre : ventilation d\'abord, sécurité électrique, indice IP et modèles adaptés, sans promesse dangereuse.',
 h1='Salle de bain sans fenêtre : sécher en sécurité',
 verdict=[('#1 Indice IP publié',TTK53),('#2 IPX1 et compact',MDK11),('#3 Grand réservoir',MDK21),('#4 Efficace, à placer hors zone',ONE12)],
 cards=[('Indice IP publié',TTK53),('IPX1 et compact',MDK11),('Grand réservoir',MDK21),('Efficace, hors zone à risque',ONE12)],
 table=[TTK53,MDK11,MDK21,ONE12,PRO], func=[TTK53,MDK11,MDK21,ONE12],
 others=[PRO,COM10,GOOD], products=[TTK53,MDK11,MDK21,ONE12],
 body=f'''<p class="lede">Une salle de bain sans fenêtre, c'est de la vapeur qui reste, des joints qui noircissent et une odeur de renfermé. Un déshumidificateur peut aider, mais c'est la pièce où je suis le plus prudent : eau et électricité ne font pas bon ménage.</p>
{why("D'abord, pourquoi pas seulement la VMC ?","La ventilation est le premier traitement : bouche d'extraction propre, porte entrouverte après la douche, aération de la pièce voisine. Si malgré ça l'humidité stagne — VMC faible, gaine longue, logement ancien — la machine devient un appoint utile. Elle ne remplace ni une VMC en panne, ni la réparation d'une fuite.")}
{{VERDICT}}
<h2>Sécurité électrique : ce que je vérifie</h2>
<p>L'indice IP indique la protection contre l'eau : plus le deuxième chiffre est élevé, mieux l'appareil est protégé. Le problème, c'est que la plupart des fabricants ne le publient pas pour ces machines. Dans mon catalogue, le Trotec TTK 53 E annonce IPX2 dans sa notice, les Wood's MDK11 et MDK21 IPX1, et l'Olimpia Splendid Aquaria IPX0, c'est-à-dire aucune protection particulière. Pour tous les autres, j'écris « non publié » et je ne les présente pas comme adaptés à la salle de bain.</p>
<p>Dans tous les cas : jamais à portée des projections de la douche ou de la baignoire, jamais sur une rallonge improvisée dans une pièce humide, et toujours selon les consignes de la notice. Souvent, le plus sûr est de placer l'appareil juste devant la porte entrouverte, ou de le faire tourner porte fermée une fois la pièce libérée.</p>
<h2>Capacité et réglages utiles</h2>
<p>La pièce est petite mais l'humidité y est intense après la douche : 12 à 14 L/jour annoncés suffisent largement. Ce qui compte, c'est l'hygrostat pour démarrer et s'arrêter tout seul, la minuterie pour sécher une heure après la douche, et un réservoir assez grand pour ne pas le vider chaque jour — ou le drainage si une évacuation est accessible.</p>
{{TABLE}}
<h2>Ma sélection, avec les précautions</h2>
{{CARDS}}
<h2>Fonction par fonction</h2>
{{FUNC}}
{{OTHERS}}''',
 faq=[("Peut-on mettre un déshumidificateur dans une salle de bain ?","Seulement si la notice et l'indice de protection le permettent, et toujours hors de portée des projections d'eau. Sans indice IP publié, place-le devant la porte entrouverte ou fais-le tourner pièce libérée."),
      ("Que veut dire IPX2 ou IPX4 ?","C'est la protection contre l'eau : IPX1 protège des gouttes verticales, IPX2 des gouttes inclinées, IPX4 des éclaboussures. Plus le chiffre est élevé, mieux c'est, mais cela ne dispense jamais des consignes du fabricant."),
      ("Combien de temps le laisser tourner après la douche ?","Le temps que l'hygrostat atteigne sa cible, souvent 30 à 90 minutes selon la pièce. La minuterie évite de le laisser tourner pour rien."),
      ("Et si les joints noircissent quand même ?","Cherche la cause : ventilation insuffisante, fuite, joint à refaire. Assécher l'air aide, mais ne répare ni une fuite ni un mur malade. Ma page moisissures détaille les limites.")],
 next=[('Moisissures','Causes, limites et quand appeler un pro','/humidite/moisissures/'),('Alternatives VMC','Ventiler avant d\'acheter','/alternatives/absorbeur-vmc-aeration/'),('Drainage et réservoir','Éviter la corvée de vidage','/guides/drainage-pompe-reservoir/')]))

PAGES.append(dict(path='/deshumidificateur/chambre-silencieux/',crumb='Chambre silencieux',
 title='Déshumidificateur silencieux pour la chambre',
 meta='Déshumidificateur silencieux chambre : modèles annoncés dès 32 dB, mode nuit, et limites des chiffres fabricants.',
 h1='Déshumidificateur silencieux : dormir au sec',
 verdict=[('#1 Le plus complet',TWO12),('#2 Studio et chambre',ONE12),('#3 Annoncé dès 32 dB',AIRME),('#4 Rapport qualité-prix',PRO)],
 cards=[('Le plus complet',TWO12),('Studio et chambre',ONE12),('Annoncé dès 32 dB',AIRME),('Rapport qualité-prix',PRO)],
 table=[TWO12,ONE12,AIRME,PRO,COM10,SHINCO], func=[TWO12,ONE12,AIRME,PRO],
 others=[COM10,SHINCO,DEXD], products=[TWO12,ONE12,AIRME,PRO],
 body=f'''<p class="lede">Un déshumidificateur efficace mais insupportable à côté du lit ne sert à rien : tu finiras par l'éteindre. Voici les modèles dont le bruit annoncé permet d'envisager la nuit, et comment lire ces chiffres sans te faire avoir.</p>
{why("D'abord, pourquoi traiter la chambre ?","On respire toute la nuit dans une pièce fermée : l'humidité monte, la buée apparaît, l'odeur de renfermé s'installe. Assécher l'air avant et pendant la nuit change le confort, à condition que la machine se fasse oublier. Sinon, mieux vaut la faire tourner en soirée avec l'hygrostat, puis l'arrêter.")}
{{VERDICT}}
<h2>Lire les décibels sans illusion</h2>
<p>Les fabricants annoncent souvent le bruit en vitesse basse, parfois sans préciser la distance de mesure. Un modèle « dès 35 dB » peut monter bien plus haut en vitesse maximale. Je retiens donc le minimum annoncé comme ordre de grandeur, je pénalise les fiches muettes, et je te conseille de raisonner ainsi : autour de 35-38 dB, la plupart des gens dorment ; au-delà de 44 dB, c'est une machine de journée ou de pièce voisine.</p>
<p>Regarde aussi le mode nuit et l'extinction de l'affichage quand ils sont publiés. Et rappelle-toi que le compresseur démarre et s'arrête : ce sont souvent ces cycles, plus que le bruit continu, qui réveillent.</p>
{{TABLE}}
<h2>Ma sélection nuit</h2>
{{CARDS}}
<h2>Fonction par fonction</h2>
{{FUNC}}
{{OTHERS}}''',
 faq=[("Quel bruit viser pour dormir ?","Autour de 35 à 38 dB annoncés en vitesse basse. Au-delà de 44 dB, fais tourner la machine avant le coucher plutôt que toute la nuit."),
      ("Le mode nuit sert-il vraiment ?","Oui s'il baisse la ventilation et l'affichage. Vérifie dans la fiche qu'il existe vraiment, certains fabricants parlent de mode sommeil sans publier le bruit correspondant."),
      ("Faut-il laisser tourner toute la nuit ?","Pas forcément : avec un hygrostat bien réglé, la machine s'arrête quand l'air est assez sec. C'est plus silencieux et plus économe."),
      ("Un modèle silencieux est-il moins efficace ?","En vitesse basse, oui, il extrait moins. C'est pour ça que je regarde la capacité publiée à température de logement et pas seulement le bruit.")],
 next=[('Studio','Une pièce pour tout faire','/deshumidificateur/studio/'),('Bruit et consommation','Lire dB et watts','/guides/bruit-consommation/'),('Taux d\'humidité idéal','Mesurer avant d\'acheter','/humidite/taux-humidite-ideal/')]))

PAGES.append(dict(path='/deshumidificateur/sechage-linge/',crumb='Séchage du linge',
 title='Déshumidificateur séchage linge en appartement',
 meta='Sécher le linge en intérieur sans humidifier le studio : mode linge, capacité, consommation par session et modèles notés.',
 h1='Sécher le linge dedans, sans humidifier l\'appart',
 verdict=[('#1 Grande capacité',ONE20),('#2 Fonction buanderie',DDSX),('#3 Grand réservoir',TTK53),('#4 Mode séchage dédié',ROW16)],
 cards=[('Grande capacité',ONE20),('Fonction buanderie',DDSX),('Grand réservoir',TTK53),('Mode séchage dédié',ROW16)],
 table=[ONE20,DDSX,TTK53,ROW16,MDK21,TTK66], func=[ONE20,DDSX,TTK53,ROW16],
 others=[MDK21,TTK66,COM16], products=[ONE20,DDSX,TTK53,ROW16],
 body=f'''<p class="lede">Une machine de linge qui sèche sur un étendoir, c'est plusieurs litres d'eau relâchés dans ton appartement. Sans extraction, c'est la condensation assurée. Un déshumidificateur adapté sèche plus vite et protège tes murs.</p>
{why("D'abord, pourquoi pas juste ouvrir la fenêtre ?","En été, oui. En hiver, ouvrir refroidit la pièce et ralentit le séchage, pendant que l'humidité du linge continue de monter. La machine, elle, retire l'eau de l'air et souffle un air plus sec sur le linge : les deux effets accélèrent le séchage. Porte fermée, pièce petite, étendoir près de l'appareil : c'est la configuration qui marche.")}
{{VERDICT}}
<h2>Ce qu'il faut pour le linge</h2>
<p>Un mode linge ou buanderie quand il existe, une capacité de 16 à 20 L/jour annoncés si tu sèches souvent, et surtout un réservoir grand ou un drainage : une session de séchage peut remplir plusieurs litres. Le Trotec TTK 53 E, avec ses 5,5 L de réservoir, évite de vider en pleine session. Côté consommation, le calcul est simple et je l'affiche : watts divisés par 1 000, multipliés par les heures de marche, donnent les kWh de la session.</p>
{{TABLE}}
<h2>Ma sélection linge</h2>
{{CARDS}}
<h2>Fonction par fonction</h2>
{{FUNC}}
{{OTHERS}}''',
 faq=[("Un déshumidificateur sèche-t-il vraiment le linge ?","Oui, en retirant l'humidité de l'air de la pièce fermée où se trouve l'étendoir. Le gain dépend de la capacité, de la température et de la quantité de linge ; je ne promets aucun temps de séchage chiffré sans mesure."),
      ("Porte ouverte ou fermée pendant le séchage ?","Fermée, dans la plus petite pièce possible : la machine traite un volume d'air limité et le linge sèche plus vite."),
      ("Combien coûte une session ?","Multiplie les watts par les heures, divise par 1 000 : tu obtiens les kWh. Un modèle de 250 W pendant 5 heures consomme 1,25 kWh, à multiplier par ton prix du kWh."),
      ("16 ou 20 L/jour pour le linge ?","16 L/jour annoncés suffisent pour un usage régulier en petit logement ; 20 L/jour si tu sèches souvent de grosses machines ou si la pièce est déjà très humide.")],
 next=[('Studio','Le linge dans une pièce unique','/deshumidificateur/studio/'),('Capacité litres/jour','Dimensionner sans surpayer','/guides/capacite-litres-par-jour/'),('Bruit et consommation','Le coût d\'usage en clair','/guides/bruit-consommation/')]))

PAGES.append(dict(path='/deshumidificateur/location/',crumb='Location',
 title='Déshumidificateur en location, sans travaux',
 meta='Condensation en location : solutions sans perçage ni travaux, appareil déplaçable, et quand prévenir le bailleur.',
 h1='En location : assécher sans travaux ni perçage',
 verdict=[('#1 Petit prix',SHINCO),('#2 Compact et complet',COM10),('#3 Rapport qualité-prix',PRO),('#4 Studio équilibré',ONE12)],
 cards=[('Petit prix',SHINCO),('Compact et complet',COM10),('Rapport qualité-prix',PRO),('Studio équilibré',ONE12)],
 table=[SHINCO,COM10,PRO,ONE12,GOOD], func=[SHINCO,COM10,PRO,ONE12],
 others=[GOOD,D002,BLYSS], products=[SHINCO,COM10,PRO,ONE12],
 body=f'''<p class="lede">Tu ne peux ni percer, ni refaire la VMC, ni installer un drainage fixe. Bonne nouvelle : un déshumidificateur électrique est justement une solution réversible, qui repart avec toi au déménagement.</p>
{why("D'abord, humidité d'usage ou problème du logement ?","Buée le matin, linge qui sèche dedans, salle de bain sans fenêtre : c'est de l'humidité d'usage, la machine peut aider. Taches qui s'étendent, eau qui suinte, odeur persistante malgré l'aération : ça peut venir du logement — fuite, infiltration, ventilation défaillante — et ça se signale au bailleur, photos à l'appui. Ne paie pas une machine pour masquer un défaut du logement.")}
{{VERDICT}}
<h2>Les critères qui comptent en location</h2>
<p>Déplaçable d'une pièce à l'autre, donc poids contenu et poignée ou roulettes. Réservoir plutôt que tuyau, puisque tu n'as pas forcément d'évacuation accessible. Bruit bas pour les voisins comme pour toi. Et arrêt automatique quand le bac est plein, parce qu'un débordement sur un parquet de location coûte plus cher que la machine.</p>
{{TABLE}}
<h2>Ma sélection location</h2>
{{CARDS}}
<h2>Fonction par fonction</h2>
{{FUNC}}
{{OTHERS}}''',
 faq=[("Puis-je utiliser un déshumidificateur sans l'accord du bailleur ?","Oui, c'est un appareil électrique posé au sol, sans travaux ni modification du logement. Il repart avec toi."),
      ("Quand dois-je prévenir le bailleur ?","Si l'humidité vient du logement : fuite, infiltration, VMC en panne, moisissures étendues. Signale-le par écrit avec des photos, et garde une trace."),
      ("Drainage ou réservoir en location ?","Réservoir, dans la plupart des cas : pas d'évacuation accessible ni de tuyau qui traverse la pièce. Un grand bac espace les vidages."),
      ("La machine va-t-elle gêner les voisins ?","Un modèle annoncé autour de 36-40 dB en vitesse basse reste discret. Évite les modèles annoncés à 48 dB si les murs sont fins.")],
 next=[('Condensation','Diagnostic avant achat','/humidite/condensation/'),('Moisissures','Quand ce n\'est plus ton problème','/humidite/moisissures/'),('Alternatives','Absorbeur, VMC, aération','/alternatives/absorbeur-vmc-aeration/')]))

PAGES.append(dict(path='/deshumidificateur/petit-appartement/',crumb='Petit appartement',
 title='Déshumidificateur petit appartement : lequel choisir ?',
 meta='Petit appartement de 30 à 40 m², deux pièces : une seule machine, où la placer, porte ouverte ou fermée, modèles notés sur fiches fabricants.',
 h1='Petit appartement : un déshumidificateur pour 2 pièces',
 verdict=[('#1 Deux pièces, linge compris',ONE20),('#2 Équilibré, porte ouverte',TWO12),('#3 Léger et déplaçable',DEXD),('#4 Rapport qualité-prix',PRO)],
 cards=[('Deux pièces, linge compris',ONE20),('Équilibré, porte ouverte',TWO12),('Léger et déplaçable',DEXD),('Rapport qualité-prix',PRO)],
 table=[ONE20,TWO12,DEXD,PRO,ONE12,ROW16], func=[ONE20,TWO12,DEXD,PRO],
 others=[ONE12,ROW16,COM10,SHINCO], products=[ONE20,TWO12,DEXD,PRO],
 body=f'''<p class="author-quote"><b>Mathieu l'auteur</b> <i>« Un studio, c'est une pièce à traiter. Un petit appartement, c'en est deux, et c'est là que les gens se trompent : ils achètent la machine du studio, ferment la porte de la chambre, et s'étonnent que la buée reste. Ici, je raisonne circulation d'air entre les pièces, pas seulement litres par jour. »</i></p>
{{VERDICT}}
{why("D'abord, pourquoi un petit appartement n'est pas un grand studio ?","Dans un studio, tout l'air est dans la même pièce : la machine traite ce qu'elle respire. Dans un deux-pièces de 30 à 40 m², une porte fermée coupe le logement en deux volumes, et l'appareil n'assèche vraiment que la pièce où il se trouve. La question n'est donc pas seulement « quelle capacité », mais « comment l'air circule entre la pièce de vie, la chambre et la salle de bain ». Et comme partout : si l'eau entre par un mur ou si la ventilation est en panne, aucune machine ne réglera le problème, c'est un diagnostic d'abord.")}
{criteres()}
<h2>Les quatre choix que je recommande</h2>
{{CARDS}}
<h2>Porte ouverte ou porte fermée ?</h2>
<p>Porte ouverte, une seule machine bien placée peut traiter les deux pièces à tour de rôle : l'air sec circule, l'humidité des deux volumes baisse ensemble, plus lentement. C'est le scénario où un bon 12 L/jour annoncé suffit pour 30 à 40 m² chauffés normalement, si l'humidité reste modérée. Le MeacoDry Arete Two 12L publie 5,40 L/jour à 20 °C / 60 % HR : voilà ce qu'il extrait vraiment à température de logement, et c'est ce chiffre-là qu'il faut comparer.</p>
<p>Porte fermée la nuit, en revanche, la chambre redevient un volume séparé : la machine restée dans le séjour n'y fera presque rien. Deux options honnêtes : déplacer l'appareil dans la chambre le soir — d'où l'intérêt d'un modèle léger comme le De'Longhi DEXD214F et ses 9 kg — ou viser plus gros et traiter fort en journée, porte ouverte, pour que les deux pièces partent sèches le soir venu. C'est le terrain du MeacoDry Arete One 20L : 8,5 L/jour publiés à 20 °C / 60 % HR, et un réservoir de 4,8 L qui évite de vider en pleine session.</p>
<h2>Où placer la machine dans un deux-pièces</h2>
<ul><li><b>Au centre de la circulation d'air</b> : dans la pièce de vie, près de l'ouverture vers le couloir ou la chambre, jamais collée au mur ni derrière un meuble.</li>
<li><b>Près de la source quand elle tourne</b> : devant la salle de bain porte entrouverte après la douche, près de l'étendoir quand le linge sèche, porte de la pièce fermée dans ce cas précis.</li>
<li><b>Pas dans la chambre en permanence si le bruit gêne</b> : traite en journée et en soirée avec l'hygrostat, l'air sec se maintient plusieurs heures.</li></ul>
<h2>Quelle capacité pour 30 à 40 m² ?</h2>
<p>Humidité modérée, portes ouvertes, pas de linge tous les jours : 12 L/jour annoncés suffisent, à condition de choisir un modèle transparent sur ses conditions de mesure. Linge régulier, condensation tenace ou chambre fermée la nuit : monte à 14-20 L/jour annoncés, en acceptant plus de poids et de watts. Attention au chiffre de la boîte : il est mesuré à 30 °C / 80 % HR chez la plupart des fabricants, donc très au-dessus de ce que la machine extraira chez toi. Mon guide <a href="/guides/10-litres-ou-12-litres/">10 L ou 12 L</a> détaille ce piège, et le <a href="/outils/calculateur-deshumidificateur/">calculateur</a> donne ta fourchette.</p>
{{TABLE}}
<h2>Fonction par fonction</h2>
{{FUNC}}
<p>Tu n'as qu'une seule pièce ? Alors ce n'est pas cette page qu'il te faut, mais ma sélection <a href="/deshumidificateur/studio/">studio</a>, pensée pour dormir à deux mètres de la machine. Et pour le classement complet, le <a href="/deshumidificateur/">comparatif</a> note tous les modèles étudiés.</p>
{{OTHERS}}''',
 faq=[("Un seul déshumidificateur suffit-il pour un deux-pièces ?","Oui, si les portes restent ouvertes une bonne partie de la journée et si la capacité suit : 12 L/jour annoncés pour une humidité modérée, 14 à 20 si tu sèches du linge ou si la condensation persiste. Porte de chambre fermée la nuit, la machine doit être dans la chambre ou avoir traité fort avant le coucher."),
      ("Faut-il laisser les portes ouvertes ?","Pour traiter les deux pièces avec une seule machine, oui, au moins pendant qu'elle tourne. Une porte fermée isole le volume : l'appareil n'assèche que sa pièce."),
      ("12 ou 20 L/jour pour 35 m² ?","12 L/jour annoncés si l'humidité est modérée et les portes ouvertes. 20 L/jour annoncés si tu sèches du linge souvent, si la buée revient malgré une bonne aération, ou si tu veux traiter vite en journée puis arrêter la nuit."),
      ("Où placer l'appareil entre séjour et chambre ?","Dans la pièce de vie, près du passage vers l'autre pièce, avec de l'air libre autour des grilles. Déplace-le ponctuellement devant la salle de bain ou près de l'étendoir quand la source d'humidité est là.")],
 next=[('Studio','Une seule pièce : le choix équilibré','/deshumidificateur/studio/'),('10 L ou 12 L','Le piège des conditions de mesure','/guides/10-litres-ou-12-litres/'),('Comparatif complet','Tous les modèles notés','/deshumidificateur/')]))

def guide(path,crumb,title,meta,h1,body,faq,next_,verdict_=None,cards_=None,table_=None,func_=None,others_=None,products=None):
    PAGES.append(dict(path=path,crumb=crumb,title=title,meta=meta,h1=h1,body=body,faq=faq,next=next_,
                      verdict=verdict_,cards=cards_,table=table_,func=func_,others=others_,products=products or []))

guide('/humidite/condensation/','Condensation','Condensation fenêtres : que faire vraiment ?',
 'Buée sur les fenêtres le matin : causes, aération, ventilation, parois froides, et quand un déshumidificateur aide vraiment.',
 'Condensation sur les fenêtres : le diagnostic',
 f'''<p class="lede">La buée du matin est un signal, pas automatiquement un achat. Voici comment je distingue l'humidité d'usage, que tu peux traiter, du problème de logement, qu'il faut signaler.</p>
{why("D'abord, pourquoi ça condense ?","L'air chaud de ta pièce contient de la vapeur d'eau : respiration, douche, cuisine, linge. Quand cet air touche une surface froide — vitre, mur extérieur, angle mal isolé — la vapeur redevient liquide. Plus l'air est humide et plus la paroi est froide, plus ça condense.")}
<h2>Le plan d'action, dans l'ordre</h2>
<ul><li><b>Aère franchement</b> 5 à 10 minutes matin et soir, fenêtres grandes ouvertes plutôt qu'entrebâillées des heures.</li>
<li><b>Vérifie la ventilation</b> : bouches d'extraction propres et non bouchées, entrée d'air libre, porte de salle de bain entrouverte après la douche.</li>
<li><b>Mesure</b> avec un hygromètre placé loin des sources directes : tu sauras si tu es à 55 % ou à 75 % d'humidité, ce qui change tout.</li>
<li><b>Réduis les sources</b> : couvercles sur les casseroles, linge séché dans une pièce fermée et traitée, pas dans la chambre.</li>
<li><b>Seulement ensuite</b>, si la condensation persiste malgré tout ça, un déshumidificateur dimensionné pour la pièce devient pertinent.</li></ul>
<h2>Quand ce n'est pas qu'une question d'air</h2>
<p>Condensation localisée sur un seul mur, tache qui s'étend, peinture qui cloque, eau qui suinte : pense fuite, infiltration ou paroi très froide. Un déshumidificateur assèche l'air, il ne répare pas l'eau qui entre dans le bâtiment. En location, signale-le au bailleur avec des photos datées.</p>
<h2>Le rôle exact de la machine</h2>
<p>Elle fait baisser l'humidité de l'air de la pièce où elle tourne, donc la buée diminue si la cause principale est l'humidité d'usage. Choisis-la selon la pièce : <a href="/deshumidificateur/studio/">studio</a>, <a href="/deshumidificateur/salle-de-bain-sans-fenetre/">salle de bain sans fenêtre</a>, ou passe par mon <a href="/outils/calculateur-deshumidificateur/">calculateur</a>.</p>''',
 [("La buée le matin est-elle grave ?","Occasionnelle, non. Tous les matins avec des gouttes qui coulent, oui : c'est le signe d'une humidité trop élevée ou d'une paroi très froide, et à terme les joints et peintures souffrent."),
  ("Aérer en hiver ne refroidit-il pas trop ?","Une aération courte et franche renouvelle l'air sans refroidir les murs. C'est l'entrebâillement permanent qui gaspille le chauffage."),
  ("Un absorbeur suffit-il contre la condensation ?","Dans un placard, oui. Dans un studio entier, non : sa capacité est très inférieure à l'humidité produite chaque jour."),
  ("Combien de temps pour voir un effet avec une machine ?","La buée diminue souvent dès les premières nuits si la cause est l'humidité d'usage. Si rien ne change après une semaine d'usage correct, cherche une autre cause.")],
 [('Taux d\'humidité idéal','Mesurer avant de dépenser','/humidite/taux-humidite-ideal/'),('Studio','Le choix pour une pièce unique','/deshumidificateur/studio/'),('Alternatives','Absorbeur, VMC, aération','/alternatives/absorbeur-vmc-aeration/')])

guide('/humidite/moisissures/','Moisissures','Moisissures salle de bain : causes et limites',
 'Taches noires et moisissures : chercher la cause, rôle limité du déshumidificateur, location et quand appeler un professionnel.',
 'Moisissures : assécher l\'air ne suffit pas toujours',
 f'''<p class="lede">Je vais être direct : aucun déshumidificateur n'élimine les moisissures ni ne soigne quoi que ce soit. Il peut aider à faire baisser l'humidité de l'air, à condition de traiter la cause. Voici comment je raisonne.</p>
{why("D'abord, d'où viennent les moisissures ?","Elles se développent là où l'humidité reste élevée longtemps : joints de douche, angles froids, derrière les meubles contre un mur extérieur. Les sources sont presque toujours les mêmes : ventilation insuffisante, paroi froide, fuite ou infiltration. Tant que la source est là, nettoyer ne fait que repousser le problème.")}
<h2>Ce qu'il faut faire, dans l'ordre</h2>
<ul><li><b>Chercher la cause</b> : ventilation qui fonctionne, pas de fuite visible, pas d'eau dans le mur.</li>
<li><b>Nettoyer</b> les surfaces atteintes avec les précautions d'usage, et aérer pendant et après.</li>
<li><b>Mesurer l'humidité</b> de la pièce sur plusieurs jours pour savoir si l'air est durablement trop humide.</li>
<li><b>Assécher l'air</b> si besoin : ventilation améliorée d'abord, machine en appoint si l'humidité persiste.</li>
<li><b>En location</b>, prévenir le bailleur par écrit si les taches s'étendent ou reviennent vite.</li></ul>
<h2>Quand appeler un professionnel</h2>
<p>Surface étendue, odeur persistante, eau visible, mur qui sonne creux ou peinture qui cloque : ce n'est plus du petit entretien. Un professionnel du bâtiment cherchera l'origine de l'eau. Pour les questions de santé, c'est un professionnel de santé qui répond, pas un site de comparatif.</p>
<h2>Le rôle limité, mais réel, de la machine</h2>
<p>Si la cause est traitée et que l'air reste trop humide — salle de bain sans fenêtre, studio où le linge sèche — un déshumidificateur aide à maintenir un air plus sec, donc des surfaces moins favorables aux moisissures. C'est un appoint, pas un traitement. Ma page <a href="/deshumidificateur/salle-de-bain-sans-fenetre/">salle de bain sans fenêtre</a> détaille les précautions.</p>''',
 [("Un déshumidificateur élimine-t-il les moisissures ?","Non. Il fait baisser l'humidité de l'air, ce qui rend les surfaces moins favorables, mais il ne nettoie pas les taches et ne répare ni fuite ni mur malade."),
  ("Faut-il acheter avant de nettoyer ?","Non : cherche la cause, nettoie, mesure. Achète seulement si l'humidité de l'air reste élevée malgré une ventilation correcte."),
  ("En location, qui doit traiter les moisissures ?","L'entretien courant et l'aération relèvent de l'occupant ; une fuite, une infiltration ou une ventilation défaillante relèvent du logement. Signale-le au bailleur par écrit avec des photos."),
  ("L'air sec suffit-il à empêcher le retour ?","Il aide, à condition que la cause soit traitée. Sans ça, les taches reviennent, machine ou pas.")],
 [('Condensation','Le diagnostic complet','/humidite/condensation/'),('Salle de bain sans fenêtre','Sécher en sécurité','/deshumidificateur/salle-de-bain-sans-fenetre/'),('Taux d\'humidité idéal','La plage à viser','/humidite/taux-humidite-ideal/')])

guide('/humidite/taux-humidite-ideal/','Taux d\'humidité idéal','Taux d\'humidité idéal dans un logement',
 'Quel taux d\'humidité viser, où placer l\'hygromètre, erreurs de mesure et quoi faire selon le relevé.',
 'Taux d\'humidité idéal : mesure avant d\'acheter',
 f'''<p class="lede">Avant de dépenser 150 € dans une machine, mesure. Un hygromètre coûte peu et te dit si ton problème est réel, et dans quelle pièce il se joue.</p>
{why("D'abord, pourquoi mesurer ?","Parce que la sensation d'air humide trompe : un logement froid paraît humide même à taux correct, et inversement. Le relevé, pris au bon endroit pendant quelques jours, décide si tu as besoin d'aérer plus, de ventiler mieux, ou d'une machine.")}
<h2>La plage à viser</h2>
<p>Dans un logement chauffé, on vise couramment une humidité relative autour de 40 à 60 %. En dessous, l'air paraît sec ; durablement au-dessus de 60 %, condensation et moisissures deviennent probables, surtout sur les parois froides. Ce sont des repères, pas des seuils magiques : la température de la pièce et de ses murs compte autant.</p>
<h2>Bien mesurer</h2>
<ul><li>Place l'hygromètre à hauteur de vie, loin de la douche, de la cuisine et des fenêtres.</li>
<li>Relève matin et soir pendant plusieurs jours, pas une seule fois après la douche.</li>
<li>L'hygromètre intégré à un déshumidificateur est utile pour piloter la machine, mais il mesure l'air près de l'appareil : pas une vérité absolue.</li></ul>
<h2>Quoi faire selon le relevé</h2>
<ul><li><b>40 à 60 %</b> : rien à acheter, continue d'aérer normalement.</li>
<li><b>60 à 70 % durablement</b> : ventilation à vérifier, sources d'humidité à réduire, machine envisageable pour la pièce concernée.</li>
<li><b>Plus de 70 % ou taches</b> : cherche la cause avant tout achat, fuite et infiltration comprises.</li></ul>
<p>Ensuite, mon <a href="/outils/calculateur-deshumidificateur/">calculateur</a> traduit ton relevé et ta surface en fourchette de capacité.</p>''',
 [("Quel taux d'humidité dans une chambre la nuit ?","La même plage repère, autour de 40 à 60 %. Si tu te réveilles avec de la buée tous les matins, mesure : tu es probablement au-dessus durablement."),
  ("60 % d'humidité, est-ce trop ?","C'est la limite haute du repère courant. Durablement au-dessus, surtout avec des parois froides, la condensation devient probable."),
  ("L'hygrostat de la machine suffit-il ?","Pour piloter la machine, oui. Pour diagnostiquer ton logement, un hygromètre indépendant placé au bon endroit est plus fiable."),
  ("Où placer l'hygromètre ?","À hauteur de vie, loin des sources directes d'humidité et des fenêtres, dans la pièce qui pose problème.")],
 [('Condensation','Buée et parois froides','/humidite/condensation/'),('Calculateur','De la mesure au choix','/outils/calculateur-deshumidificateur/'),('Chambre silencieuse','Traiter la nuit sans bruit','/deshumidificateur/chambre-silencieux/')])

guide('/guides/capacite-litres-par-jour/','Capacité litres par jour','Déshumidificateur : combien de litres par jour ?',
 '10, 12, 16 ou 20 L/jour : conditions de mesure, capacité réelle à 20 °C et fourchettes par pièce, sans coefficient inventé.',
 'Litres par jour : le chiffre à ne pas croire tel quel',
 f'''<p class="lede">C'est le chiffre le plus trompeur du marché. Voici comment je le lis, et comment choisir ta capacité sans surpayer une machine trop grosse.</p>
{why("D'abord, pourquoi les conditions changent tout ?","Un déshumidificateur à compresseur extrait d'autant plus d'eau que l'air est chaud et humide. Mesuré à 30 °C et 80 % d'humidité, il affiche un gros chiffre. Dans ton studio à 20 °C, il extraira nettement moins. Ce n'est pas un mensonge, c'est une condition de mesure qu'il faut afficher.")}
<h2>Ce que publient les fabricants honnêtes</h2>
<p>Meaco, par exemple, publie pour son Arete One 12L : 12,18 L/jour à 30 °C / 80 % HR, mais aussi 5,23 L/jour à 20 °C / 60 % HR. Voilà le chiffre proche de ta réalité. Quand un fabricant ne publie que le gros chiffre, j'écris « conditions non publiées » ou je cite les conditions chaudes, et le score de transparence baisse. Je n'applique jamais de coefficient de conversion inventé.</p>
<h2>Fourchettes par usage</h2>
<ul><li><b>Chambre ou studio 20-30 m²</b> : 10 à 12 L/jour annoncés.</li>
<li><b>Salle de bain sans fenêtre</b> : 12 à 14 L/jour annoncés, l'hygrostat compte plus que la capacité.</li>
<li><b>Séchage du linge régulier</b> : 16 à 20 L/jour annoncés, grand réservoir ou drainage.</li>
<li><b>Pièce très humide ou grande surface</b> : 20 L/jour annoncés, en vérifiant bruit et consommation.</li></ul>
<p>Surdimensionner n'est pas gratuit : machine plus lourde, plus bruyante, plus gourmande. Sous-dimensionner fait tourner l'appareil en continu sans atteindre la cible. Mon <a href="/outils/calculateur-deshumidificateur/">calculateur</a> te donne la fourchette selon ta pièce, et mon guide <a href="/guides/10-litres-ou-12-litres/">10 L ou 12 L</a> tranche le cas le plus fréquent, modèles du catalogue à l'appui.</p>''',
 [("20 L/jour veut-il dire 20 litres chez moi ?","Non : ce chiffre est mesuré dans des conditions chaudes et très humides. À température de logement, attends-toi à nettement moins."),
  ("10, 12 ou 16 L/jour pour un studio ?","12 L/jour annoncés est le format équilibré pour 20 à 30 m². 10 L/jour si l'humidité est modérée, 16 si tu sèches du linge souvent."),
  ("La surface conseillée par le fabricant est-elle fiable ?","C'est une indication aux hypothèses rarement précisées. Je la cite comme telle et je dimensionne plutôt par usage et par conditions de mesure."),
  ("Pourquoi pénaliser les conditions non publiées ?","Parce qu'on ne peut pas comparer honnêtement un chiffre sans ses conditions. La transparence fait partie de mon score.")],
 [('10 L ou 12 L','Le cas le plus fréquent, tranché','/guides/10-litres-ou-12-litres/'),('Calculateur','Ta fourchette en 30 secondes','/outils/calculateur-deshumidificateur/'),('Comparatif','Capacité avec conditions, modèle par modèle','/deshumidificateur/'),('Technologies','Compresseur, dessiccant, Peltier','/guides/compresseur-dessiccant-peltier/')])

guide('/guides/10-litres-ou-12-litres/','10 L ou 12 L','10 L ou 12 L : quelle capacité de déshumidificateur ?',
 '10 L ou 12 L par jour : conditions de mesure, capacité réelle à 20 °C, pour quelle pièce, et quand passer au 20 L.',
 'Déshumidificateur 10 L ou 12 L : lequel choisir ?',
 f'''<p class="lede">Entre un 10 L et un 12 L, l'écart réel est souvent plus petit que l'écart affiché sur la boîte. Voici comment je tranche, chiffres de mon catalogue à l'appui.</p>
{{VERDICT}}
{why("D'abord, pourquoi l'écart affiché trompe ?","Parce que les litres par jour sont mesurés dans des conditions chaudes et très humides, le plus souvent 30 °C et 80 % d'humidité. Dans ton logement à 20 °C, la même machine extrait nettement moins. Un 12 L mesuré en conditions favorables peut donc extraire moins chez toi qu'un 10 L honnête mesuré à température de logement. Je compare donc d'abord les conditions, ensuite seulement le chiffre.")}
<h2>Ce que valent 10 et 12 L à 20 °C</h2>
<p>Les fabricants transparents publient la capacité à 20 °C / 60 % HR, proche de ta réalité. Dans mon catalogue, le MeacoDry Arete One 12L annonce 12,18 L/jour à 30 °C / 80 % HR, mais 5,23 L/jour à 20 °C / 60 % HR ; l'Arete Two 12L passe de 11,99 à 5,40 L/jour dans les mêmes conditions. Retiens l'ordre de grandeur : à température de logement, un « 12 L » extrait environ 5 litres par jour. Pour les 10 L du catalogue, les conditions sont moins bien publiées : le Comfee Aqua Dry annonce 10 L/jour à 30 °C / 80 % HR selon un comparateur, conditions non publiées sur sa fiche fabricant ; le Shinco YDL5-10D ne publie pas ses conditions du tout, et je le pénalise dans le score. Le Wood's MDK11, lui, annonce 10 l/24h à 30 °C / 80 % HR, proprement.</p>
<h2>Pour quelle pièce, concrètement</h2>
<ul><li><b>Chambre ou petite pièce, humidité modérée</b> : un 10 L/jour annoncé suffit, surtout si le bruit et le prix comptent. Le Comfee Aqua Dry et le Shinco YDL5-10D sont mes deux 10 L les mieux notés.</li>
<li><b>Studio de 20 à 30 m², ou pièce où tu dors et vis</b> : vise 12 L/jour annoncés. C'est le format équilibré, et les meilleurs 12 L publient leur capacité à 20 °C.</li>
<li><b>Deux pièces, portes ouvertes</b> : 12 L/jour annoncés si l'humidité reste modérée, sinon monte en gamme. Ma page <a href="/deshumidificateur/petit-appartement/">petit appartement</a> détaille le raisonnement circulation d'air.</li>
<li><b>Linge régulier ou condensation tenace</b> : ni 10 ni 12, passe au 16-20 L/jour annoncés, grand réservoir ou drainage.</li></ul>
<h2>Les modèles des deux camps, dans mon catalogue</h2>
{{TABLE}}
<h2>Quand passer directement au 20 L</h2>
<p>Si tu sèches du linge plusieurs fois par semaine, si la buée revient malgré une aération et une ventilation correctes, ou si tu dois traiter deux pièces porte fermée à tour de rôle, le 20 L/jour annoncé évite de faire tourner un petit modèle en continu sans atteindre la cible. Mon repère dans ce format : le MeacoDry Arete One 20L, {eur(ONE20['prix'])}, qui publie 8,5 L/jour à 20 °C / 60 % HR {price_link(ONE20)}. En contrepartie, accepte plus de poids, plus de watts et un prix plus élevé : surdimensionner pour une chambre modérée, c'est payer pour rien.</p>
<p>Le reste du raisonnement capacité est dans mon guide <a href="/guides/capacite-litres-par-jour/">litres par jour</a>, et le <a href="/outils/calculateur-deshumidificateur/">calculateur</a> traduit ta pièce en fourchette.</p>
{{OTHERS}}''',
 [("Un 10 L suffit-il pour un studio ?","Pour un petit studio à humidité modérée, oui. Dès 25 m², avec du linge qui sèche dedans ou une condensation tenace, un 12 L/jour annoncé est plus adapté."),
  ("Pourquoi un 12 L n'extrait-il que 5 litres chez moi ?","Parce que le 12 L est mesuré à 30 °C et 80 % d'humidité. À 20 °C / 60 % HR, les fabricants qui publient ce chiffre annoncent environ 5,2 à 5,4 L/jour pour leurs 12 L. Ce n'est pas un défaut, c'est la physique des conditions de mesure."),
  ("10 L pas cher ou 12 L de marque ?","Regarde d'abord la transparence : conditions de mesure publiées, bruit annoncé, garantie. Un 10 L opaque peut extraire moins qu'annoncé, un 12 L transparent te dit exactement ce qu'il fera chez toi."),
  ("Quand faut-il passer au 20 L ?","Linge fréquent, deux pièces à traiter, condensation qui persiste malgré une bonne ventilation. Pour une seule chambre modérée, c'est surdimensionné.")],
 [('Capacité litres/jour','Le guide complet du chiffre trompeur','/guides/capacite-litres-par-jour/'),('Petit appartement','Deux pièces, une machine','/deshumidificateur/petit-appartement/'),('Studio','Le format équilibré en pièce unique','/deshumidificateur/studio/')],
 verdict_=[('#1 12 L le plus complet',TWO12),('#2 12 L équilibré',ONE12),('#3 10 L sérieux',COM10),('#4 10 L petit prix',SHINCO)],
 table_=[TWO12,ONE12,PRO,AIRME,COM10,SHINCO,MDK11],
 others_=[AIRME,MDK11], products=[TWO12,ONE12,COM10,SHINCO,AIRME,MDK11])

guide('/guides/compresseur-dessiccant-peltier/','Technologies','Compresseur, dessiccant ou Peltier : trancher',
 'Quelle technologie selon la température de ta pièce : compresseur en logement chauffé, dessiccant au froid, Peltier en placard.',
 'Compresseur, dessiccant, Peltier : la température décide',
 f'''<p class="lede">Trois technologies, trois terrains de jeu. Pour un studio ou une salle de bain chauffés, la réponse est presque toujours la même, et je t'explique pourquoi.</p>
{why("D'abord, pourquoi la température décide ?","Le compresseur condense l'eau sur une surface froide : il est efficace quand l'air est assez chaud, et perd en rendement quand la pièce est froide. Le dessiccant absorbe l'humidité dans un matériau régénéré par chaleur : il garde son efficacité au froid, mais consomme davantage. Le Peltier est minuscule et faible : placard, pas pièce de vie.")}
<h2>Compresseur : le choix par défaut en logement</h2>
<p>Tous les modèles de mon comparatif principal sont à compresseur, parce que ton studio et ta salle de bain sont chauffés. C'est le meilleur rapport capacité, consommation et prix dans ces conditions. Vérifie la plage de température publiée : beaucoup démarrent à 5 °C, certains seulement à 16 °C, ce qui compte pour une pièce peu chauffée.</p>
<h2>Dessiccant : pour le froid durable</h2>
<p>Cave froide, garage, résidence secondaire peu chauffée : là, le dessiccant garde son efficacité là où le compresseur s'essouffle. En contrepartie, la consommation est plus élevée et l'air rejeté plus chaud. Ce n'est pas mon angle de lancement, mais c'est la bonne réponse dans ces pièces-là.</p>
<h2>Peltier et absorbeur : les très petits volumes</h2>
<p>Un mini-modèle Peltier extrait quelques centaines de millilitres par jour : placard, dressing, camping-car. L'absorbeur sans électricité joue le même rôle sans prise. Pour une pièce de vie, les deux sont trop faibles, et je le dis dans mon guide des <a href="/alternatives/absorbeur-vmc-aeration/">alternatives</a>.</p>''',
 [("Compresseur ou dessiccant pour un studio ?","Compresseur : la pièce est chauffée, c'est là qu'il est le plus efficace et le plus économe."),
  ("Et pour une cave froide ?","Le dessiccant garde son efficacité à basse température. Vérifie quand même la plage de fonctionnement publiée par le fabricant."),
  ("Un mini Peltier suffit-il pour une chambre ?","Non : sa capacité se compte en centaines de millilitres par jour. Placard ou dressing, oui ; chambre, non."),
  ("Pourquoi tous tes modèles sont-ils à compresseur ?","Parce que mon angle est le petit logement chauffé. Je préfère un comparatif homogène et comparable plutôt que mélanger les technologies.")],
 [('Comparatif','Les modèles à compresseur notés','/deshumidificateur/'),('Alternatives','Absorbeur et VMC','/alternatives/absorbeur-vmc-aeration/'),('Capacité','Lire les litres par jour','/guides/capacite-litres-par-jour/')])

guide('/guides/drainage-pompe-reservoir/','Drainage, pompe, réservoir','Drainage continu, pompe ou réservoir ?',
 'Éviter la corvée de vidage : taille de réservoir, drainage gravitaire, pompe de relevage et cas de la location.',
 'Réservoir, drainage, pompe : éviter la corvée',
 f'''<p class="lede">Le meilleur déshumidificateur est aussi celui que tu n'as pas à vider tous les jours. Voici comment choisir entre réservoir, drainage et pompe selon ton logement.</p>
{why("D'abord, pourquoi ça compte autant ?","Une machine qui s'arrête bac plein en pleine nuit ou en pleine session de linge ne sert plus à rien. La fréquence de vidage dépend du réservoir et de l'humidité réelle : c'est un critère d'usage quotidien, pas un détail de fiche technique.")}
<h2>Le réservoir : simple, mais à vider</h2>
<p>De 2 L à plus de 5 L selon les modèles. En usage studio normal, 2,5 L se vide tous les un à trois jours ; pour le linge, un grand réservoir comme les 5,5 L du Trotec TTK 53 E change la vie. Exige l'arrêt automatique bac plein, et vérifie qu'il est publié, pas supposé.</p>
<h2>Le drainage continu : idéal si évacuation accessible</h2>
<p>Un tuyau vers un siphon ou une évacuation, et tu oublies le bac. Vérifie si le tuyau est inclus ou à acheter, et si l'écoulement peut se faire par gravité : l'eau ne remonte pas toute seule.</p>
<h2>La pompe de relevage : seulement si contrainte réelle</h2>
<p>Elle pousse l'eau vers une évacuation en hauteur. Dans mon catalogue, aucune pompe intégrée n'est confirmée sur les modèles grand public relevés : ce sont des accessoires optionnels chez Meaco et air&amp;me, par exemple. Ne paie pour une pompe que si ton évacuation l'exige vraiment.</p>
<p>En <a href="/deshumidificateur/location/">location</a>, le réservoir reste le choix réaliste dans la plupart des cas.</p>''',
 [("Quand le drainage continu vaut-il vraiment le coup ?","Quand une évacuation est accessible en gravité : fini les vidages. Sinon, un grand réservoir avec arrêt automatique est plus simple."),
  ("Le tuyau est-il toujours inclus ?","Non, et c'est un piège classique : je vérifie modèle par modèle et je l'écris dans le catalogue."),
  ("Faut-il une pompe de relevage ?","Seulement si l'évacuation est plus haute que l'appareil. Sinon, c'est un accessoire payant sans bénéfice."),
  ("Que se passe-t-il quand le bac est plein ?","L'arrêt automatique, quand il est publié par le fabricant, stoppe la machine. Sans lui, risque de débordement.")],
 [('Séchage du linge','Grand réservoir ou drainage','/deshumidificateur/sechage-linge/'),('Location','Sans évacuation fixe','/deshumidificateur/location/'),('Comparatif','Réservoir modèle par modèle','/deshumidificateur/')])

guide('/guides/bruit-consommation/','Bruit et consommation','Bruit et consommation : lire dB et watts',
 'Lire les décibels et les watts des fiches fabricants, calculer le coût d\'usage avec une formule transparente.',
 'Bruit et consommation : les coûts cachés',
 f'''<p class="lede">Le prix d'achat n'est que la moitié de l'histoire. L'autre moitié, c'est le bruit que tu supportes et l'électricité que tu paies. Voici comment je lis ces deux chiffres.</p>
{why("D'abord, pourquoi les fiches sont-elles floues ?","Le bruit est souvent annoncé en vitesse basse, sans distance de mesure. La consommation est donnée à une condition précise, parfois en valeur maximale. Je retiens donc les ordres de grandeur, je cite la donnée telle quelle, et je pénalise les fiches muettes dans le score.")}
<h2>Les décibels, en pratique</h2>
<ul><li><b>32 à 38 dB annoncés</b> : envisageable la nuit pour la plupart des gens.</li>
<li><b>40 à 44 dB</b> : journée, ou pièce voisine porte entrouverte.</li>
<li><b>46 dB et plus</b> : machine de linge ou de pièce technique, pas de chambre.</li>
<li><b>Non publié</b> : je mets zéro au critère bruit. Un fabricant qui cache ce chiffre ne mérite pas le bénéfice du doute.</li></ul>
<h2>Les watts et le coût d'usage</h2>
<p>La formule est simple et je l'affiche partout : <b>kWh = watts ÷ 1 000 × heures de marche</b>. Un modèle de 200 W pendant 6 heures consomme 1,2 kWh ; multiplie par ton prix du kWh pour le coût. Ce qui fait vraiment baisser la facture, c'est l'hygrostat : la machine s'arrête quand l'air est assez sec au lieu de tourner en continu.</p>
<p>Compare les modèles sobres de mon <a href="/deshumidificateur/chambre-silencieux/">sélection chambre</a> : les plus silencieux sont souvent aussi les moins gourmands en vitesse basse.</p>''',
 [("Combien coûte un déshumidificateur en électricité ?","Watts divisés par 1 000, multipliés par les heures : tu obtiens les kWh, à multiplier par ton prix du kWh. L'hygrostat réduit fortement les heures de marche."),
  ("Les dB annoncés sont-ils comparables ?","Pas toujours : vitesse et distance de mesure varient. Je compare les ordres de grandeur et je signale les fiches qui ne publient rien."),
  ("Un modèle puissant consomme-t-il forcément plus ?","À usage égal, il tourne moins longtemps. Ce qui compte, c'est le couple watts et heures de marche, piloté par l'hygrostat."),
  ("Pourquoi zéro point si le bruit n'est pas publié ?","Parce qu'en studio, le bruit est un critère d'achat majeur. Le cacher doit coûter des points, sinon je récompenserais l'opacité.")],
 [('Chambre silencieuse','Les plus discrets','/deshumidificateur/chambre-silencieux/'),('Studio','Bruit et place au sol','/deshumidificateur/studio/'),('Méthode','Le barème complet','/methode/')])

guide('/alternatives/absorbeur-vmc-aeration/','Alternatives','Absorbeur, VMC, aération ou déshumidificateur ?',
 'Quand ne pas acheter : aération, VMC, absorbeur pour placard, et le périmètre exact de chaque solution.',
 'Absorbeur, VMC, aération : quand ne pas acheter',
 f'''<p class="lede">Je vends des comparatifs, mais je commence par te dire quand tu n'as rien à acheter. Chaque outil a son périmètre, et les confondre coûte cher.</p>
{why("D'abord, pourquoi cette page existe ?","Parce qu'un déshumidificateur acheté pour un problème de ventilation bouchée ou de fuite est de l'argent perdu. Si l'aération ou la VMC règlent ton cas, je préfère que tu le saches avant de cliquer sur un prix.")}
<h2>Aérer : le premier réflexe, gratuit</h2>
<p>5 à 10 minutes fenêtres grandes ouvertes, matin et soir, surtout après la douche et la cuisine. En hiver, c'est court et franc : l'air se renouvelle sans refroidir les murs.</p>
<h2>La VMC : le traitement de fond</h2>
<p>Bouches d'extraction propres, entrées d'air libres, porte de salle de bain entrouverte : si la ventilation fonctionne, beaucoup de problèmes d'humidité reculent. Si elle est en panne ou absente, c'est un sujet de logement, pas d'appareil d'appoint — et en location, ça se signale au bailleur.</p>
<h2>L'absorbeur : placards et très petites pièces</h2>
<p>Sans électricité, silencieux, pas cher : parfait pour un placard, un dressing, un camping-car. Mais sa capacité est très inférieure à l'humidité d'un studio ou d'une salle de bain utilisée chaque jour. Le présenter comme alternative à une machine pour une pièce de vie serait malhonnête.</p>
<h2>La machine électrique : quand le reste ne suffit plus</h2>
<p>Condensation persistante malgré aération et ventilation correctes, linge séché dedans, salle de bain sans fenêtre : là, le déshumidificateur a sa place. Commence par mon <a href="/humidite/condensation/">diagnostic condensation</a>, puis choisis selon ta pièce.</p>''',
 [("Absorbeur ou déshumidificateur pour un studio ?","Déshumidificateur : l'absorbeur est trop faible pour une pièce de vie. Il garde son utilité dans les placards."),
  ("La VMC suffit-elle toujours ?","Si elle fonctionne et que les bouches sont propres, souvent oui. Si l'humidité persiste malgré ça, cherche une autre cause avant d'acheter."),
  ("Aérer en hiver, vraiment ?","Oui, court et franc. C'est l'entrebâillement permanent qui gaspille le chauffage, pas les 10 minutes d'aération."),
  ("Quand la machine devient-elle nécessaire ?","Quand condensation ou linge persistent malgré aération et ventilation correctes, ou quand la salle de bain n'a ni fenêtre ni extraction efficace.")],
 [('Condensation','Diagnostic avant achat','/humidite/condensation/'),('Salle de bain sans fenêtre','Le cas typique','/deshumidificateur/salle-de-bain-sans-fenetre/'),('Comparatif','Si la machine s\'impose','/deshumidificateur/')])

guide('/outils/calculateur-deshumidificateur/','Calculateur','Calculateur déshumidificateur : quelle capacité ?',
 'Aide au choix : surface, pièce, usage et drainage donnent une fourchette de capacité honnête, hypothèses affichées.',
 'Calculateur : quelle capacité pour ta pièce ?',
 f'''<p class="lede">Réponds à quatre questions, je te donne une fourchette de capacité et les critères à exiger. Pas de fausse précision : les hypothèses sont affichées sous le résultat.</p>
<div class="calc">
<label for="piece">La pièce</label>
<select id="piece"><option value="studio">Studio</option><option value="sdb">Salle de bain sans fenêtre</option><option value="chambre">Chambre</option><option value="linge">Séchage du linge</option><option value="cave">Cave ou pièce froide</option></select>
<label for="surface">Surface approximative (m²)</label>
<input id="surface" type="number" min="4" max="120" value="25">
<label for="temp">Température habituelle</label>
<select id="temp"><option value="chaud">Chauffée, 19 °C et plus</option><option value="frais">Fraîche, 12 à 18 °C</option><option value="froid">Froide, moins de 12 °C</option></select>
<label for="drain">Drainage possible ?</label>
<select id="drain"><option value="non">Non, réservoir seulement</option><option value="oui">Oui, évacuation accessible</option></select>
<label for="bruit">Sensibilité au bruit</label>
<select id="bruit"><option value="nuit">Je dors dans la pièce</option><option value="jour">Usage de journée surtout</option></select>
<button type="button" id="go">Voir ma fourchette</button>
<div class="out" id="out" role="status"></div>
</div>
<h2>Comment je calcule</h2>
<p>Je pars de la surface et de l'usage, pas d'une formule magique. Un studio de 20 à 30 m² chauffé vise 12 L/jour annoncés ; le linge régulier pousse vers 16 à 20 ; une pièce froide durablement change de technologie. La capacité annoncée étant mesurée dans des conditions chaudes et humides, je recommande une marge plutôt qu'un modèle au plus juste.</p>
<p>Si ton problème ressemble à une fuite, une infiltration ou des moisissures étendues, le calculateur te le dira : ce n'est pas un achat, c'est un diagnostic. Voir ma page <a href="/humidite/moisissures/">moisissures</a>.</p>
<script>
document.getElementById('go').addEventListener('click',function(){{
 var piece=document.getElementById('piece').value,s=+document.getElementById('surface').value||25,
 temp=document.getElementById('temp').value,drain=document.getElementById('drain').value,bruit=document.getElementById('bruit').value;
 var cap,tech='compresseur',lien='/deshumidificateur/',nom='le comparatif complet';
 if(piece==='sdb'){{cap='12 à 14 L/jour annoncés';lien='/deshumidificateur/salle-de-bain-sans-fenetre/';nom='la sélection salle de bain';}}
 else if(piece==='linge'){{cap=s>30?'20 L/jour annoncés':'16 à 20 L/jour annoncés';lien='/deshumidificateur/sechage-linge/';nom='la sélection linge';}}
 else if(piece==='chambre'){{cap='10 à 12 L/jour annoncés';lien='/deshumidificateur/chambre-silencieux/';nom='la sélection chambre silencieuse';}}
 else if(piece==='cave'){{cap='selon le volume, technologie d\\'abord';lien='/guides/compresseur-dessiccant-peltier/';nom='le guide des technologies';}}
 else{{cap=s<=20?'10 à 12 L/jour annoncés':(s<=35?'12 L/jour annoncés':'16 à 20 L/jour annoncés');lien='/deshumidificateur/studio/';nom='la sélection studio';}}
 if(temp==='froid')tech='dessiccant plutôt que compresseur, la pièce est trop froide pour un compresseur efficace';
 else if(temp==='frais')tech='compresseur, en vérifiant sa plage de température publiée';
 var extra=drain==='oui'?'Avec drainage accessible, exige le drainage continu et vérifie si le tuyau est inclus.':'Sans drainage, vise un réservoir d\\'au moins 2,5 L avec arrêt automatique.';
 if(bruit==='nuit')extra+=' Tu dors dans la pièce : bruit annoncé de 38 dB maximum en vitesse basse, mode nuit si possible.';
 var out=document.getElementById('out');out.style.display='block';
 out.innerHTML='<p><b>Ta fourchette : '+cap+'</b>, en '+tech+'.</p><p>'+extra+'</p><p>Hypothèses : pièce chauffée normalement sauf indication contraire, capacité annoncée mesurée en conditions chaudes et humides, marge incluse. Suite logique : <a href="'+lien+'">'+nom+'</a>.</p>';
}});
</script>''',
 [("Le calculateur donne-t-il un modèle précis ?","Non, une fourchette et des critères, puis je te renvoie vers la sélection de ta pièce. Un modèle unique serait de la fausse précision."),
  ("Et si ma pièce est froide ?","En dessous de 12 °C durablement, le dessiccant garde son efficacité là où le compresseur s'essouffle. Le calculateur te le signale."),
  ("Faut-il mesurer l'humidité avant ?","C'est mieux : un relevé durablement au-dessus de 60 % confirme le besoin. Ma page taux d'humidité idéal explique comment mesurer.")],
 [('Capacité litres/jour','Comprendre le chiffre','/guides/capacite-litres-par-jour/'),('Comparatif','Les modèles notés','/deshumidificateur/'),('Taux d\'humidité','Mesurer d\'abord','/humidite/taux-humidite-ideal/')])

guide('/methode/','Méthode','Ma méthode de notation des déshumidificateurs',
 'Grille de score sur 100, 9 critères, sources fabricants, données non publiées pénalisées, aucun faux test.',
 'Comment je note : la méthode, sans faux test',
 f'''<p class="lede">Je ne prétends pas avoir testé ces machines chez moi. Je compare leurs fiches et notices fabricants avec une grille publique, et je te montre les calculs.</p>
<h2>La grille sur 100</h2>
<ul>
<li><b>Capacité réaliste — 25 points</b> : litres par jour annoncés, bonus si les conditions de mesure sont publiées, bonus supérieur si la capacité à 20 °C / 60 % HR est publiée.</li>
<li><b>Bruit — 15 points</b> : décibels minimum annoncés. Non publié = zéro.</li>
<li><b>Consommation — 12 points</b> : watts publiés, du plus sobre au plus gourmand.</li>
<li><b>Réservoir et drainage — 12 points</b> : volume du bac, drainage continu, arrêt automatique.</li>
<li><b>Réglages — 10 points</b> : hygrostat, minuterie, mode linge, mode nuit, redémarrage automatique.</li>
<li><b>Encombrement — 8 points</b> : poids et dimensions, parce qu'en studio chaque centimètre compte.</li>
<li><b>Sécurité salle de bain — 8 points</b> : indice de protection publié. Non publié = note basse et avertissement, jamais une promesse.</li>
<li><b>Garantie et entretien — 5 points</b> : durée publiée par le fabricant.</li>
<li><b>Rapport qualité-prix — 5 points</b> : prix relevé rapporté à la capacité annoncée.</li>
</ul>
<h2>Mes règles</h2>
<ul><li>Une donnée introuvable s'écrit « non publié » et fait perdre des points. Je n'invente ni chiffre, ni avis, ni mesure.</li>
<li>Les avantages et inconvénients viennent des fiches : bruit élevé, petit réservoir, conditions non publiées. Jamais de faux défaut marketing.</li>
<li>Les prix affichés sont ceux relevés chez les marchands ; ils peuvent changer, le lien te montre le prix du moment.</li>
<li>Quand un fabricant publie des valeurs contradictoires, je le signale au lieu de trancher en silence.</li></ul>
<p>Le catalogue complet, modèle par modèle avec ses sources, alimente toutes les pages du site. Si tu repères une erreur, écris-moi via la <a href="/contact/">page contact</a> : je corrige et je le signale.</p>''',
 [("Pourquoi pas de tests maison ?","Parce que je ne vais pas inventer des mesures que je n'ai pas faites. La méthode fiches fabricants, critères affichés, est honnête et vérifiable par toi."),
  ("Un score bas veut-il dire mauvais produit ?","Pas forcément : il peut manquer de données publiées, ou être mal adapté à mon angle petit logement. Les inconvénients affichés te disent pourquoi."),
  ("À quelle fréquence mets-tu à jour ?","Quand un prix, un modèle ou une fiche change vraiment. La date de mise à jour de l'accueil ne bouge que si le contenu bouge.")],
 [('Comparatif','Voir la grille appliquée','/deshumidificateur/'),('À propos','Qui est Mathieu','/a-propos/'),('Contact','Signaler une erreur','/contact/')])

guide('/a-propos/','À propos','À propos de Déshumidificateur Appart',
 'Mathieu compare les déshumidificateurs pour petits logements sur fiches fabricants, sans faux test ni expertise inventée.',
 'À propos : moi, c\'est Mathieu',
 f'''<p class="lede">Je compare les déshumidificateurs adaptés aux petits logements : studios, salles de bain sans fenêtre, chambres où l'on dort à côté de la machine, linge qui sèche dedans.</p>
<p>Je ne suis ni installateur, ni professionnel du bâtiment, et je ne prétends pas l'être. Mon travail, c'est de lire les fiches et notices fabricants en entier, de comparer les chiffres dans leurs conditions de mesure, et de te dire aussi quand tu n'as rien à acheter : ventilation bouchée, fuite, mur malade.</p>
<p>Je n'invente ni test, ni avis, ni mesure. Quand une donnée n'est pas publiée — bruit, indice de protection, garantie — je l'écris et le modèle perd des points. C'est moins vendeur qu'un classement de « tests maison », mais c'est vérifiable, et c'est comme ça que je veux construire ce site.</p>
<p>Ma grille de notation complète est sur la <a href="/methode/">page méthode</a>. Pour une erreur repérée ou une question, la <a href="/contact/">page contact</a> est là.</p>''',
 [("Es-tu un professionnel du bâtiment ?","Non, et je ne le prétends pas. Pour une fuite, une infiltration ou des moisissures étendues, je te renvoie vers un professionnel."),
  ("Comment gagnes-tu ta vie avec ce site ?","Le site participe au programme Amazon Partenaires : une commission possible si tu achètes via un lien, sans surcoût pour toi. C'est écrit en pied de page.")],
 [('Méthode','La grille sur 100','/methode/'),('Comparatif','Les modèles notés','/deshumidificateur/'),('Contact','M\'écrire','/contact/')])

guide('/contact/','Contact','Contact — Déshumidificateur Appart',
 'Contacter Mathieu : erreur repérée, question sur un modèle ou sur la méthode de notation.',
 'Contact',
 f'''<p class="lede">Une erreur dans une fiche, un prix qui a changé, une question sur ma méthode ? Écris-moi, je lis tout et je corrige ce qui doit l'être.</p>
<p>Adresse de contact : <b>à compléter avant mise en ligne</b>. En attendant, note que je ne réponds pas aux demandes de diagnostic de logement : pour une fuite ou des moisissures étendues, un professionnel du bâtiment ou ton bailleur sont les bons interlocuteurs.</p>
<p>Si tu signales une donnée produit, indique le modèle exact et, si tu l'as, le lien de la fiche fabricant : c'est ce qui me permet de corriger vite et proprement.</p>''',
 [("Réponds-tu aux questions d'achat personnalisées ?","Je peux t'orienter vers la page de ta pièce et le calculateur, mais je ne fais pas de conseil individuel garanti : les fiches et la grille sont là pour ça.")],
 [('Méthode','Comment je note','/methode/'),('À propos','Qui je suis','/a-propos/'),('Comparatif','Les modèles','/deshumidificateur/')])

guide('/mentions-legales/','Mentions légales','Mentions légales — Déshumidificateur Appart',
 'Mentions légales, affiliation et données personnelles du site Déshumidificateur Appart.',
 'Mentions légales',
 f'''<h2>Éditeur</h2>
<p>Site édité par Mathieu, auteur des contenus. Coordonnées complètes de l'éditeur : à compléter avant mise en ligne.</p>
<h2>Hébergement</h2>
<p>Site statique hébergé chez Cloudflare, Inc. Domaine : deshumidificateurappart.com.</p>
<h2>Affiliation</h2>
<p>Ce site participe au programme Amazon Partenaires. En tant que Partenaire Amazon, je réalise un bénéfice sur les achats remplissant les conditions requises. Certains liens « Voir le prix » peuvent générer une commission si tu achètes, sans surcoût pour toi. Les prix affichés sont ceux relevés chez les marchands au moment de la rédaction ; ils peuvent changer sans préavis, seul le prix affiché chez le marchand fait foi.</p>
<h2>Contenus</h2>
<p>Les scores sont calculés à partir des fiches et notices fabricants selon la grille publiée sur la page méthode. Ils ne constituent ni un test en laboratoire, ni une garantie de performance dans ton logement. Les illustrations de produits sont des visuels génériques créés pour le site, pas des photos des fabricants.</p>
<h2>Données personnelles</h2>
<p>Aucun compte, aucun formulaire de collecte sur ce site à ce jour. Si un outil de mesure d'audience est ajouté, cette page sera mise à jour avant son activation.</p>''',
 [],
 [('À propos','Qui est Mathieu','/a-propos/'),('Méthode','La grille de notation','/methode/'),('Contact','M\'écrire','/contact/')])

def main():
    assert len(PAGES)==22, len(PAGES)
    for pg in PAGES:
        d=os.path.join(SITE,pg['path'].strip('/')) if pg['path']!='/' else SITE
        os.makedirs(d,exist_ok=True)
        open(os.path.join(d,'index.html'),'w').write(render(pg))
    open(f'{SITE}/assets/favicon.svg','w').write(LOGO.replace('width="30" height="30"','width="48" height="48"'))
    urls='\n'.join(f'  <url><loc>{BASE}{pg["path"]}</loc></url>' for pg in PAGES)
    open(f'{SITE}/sitemap.xml','w').write(f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{urls}\n</urlset>\n')
    bots=['*','GPTBot','OAI-SearchBot','ChatGPT-User','PerplexityBot','ClaudeBot','Google-Extended']
    open(f'{SITE}/robots.txt','w').write('\n\n'.join(f'User-agent: {b}\nAllow: /' for b in bots)+f'\n\nSitemap: {BASE}/sitemap.xml\n')
    open(f'{SITE}/llms.txt','w').write('# Déshumidificateur Appart\n\n> Comparatif de déshumidificateurs pour petits logements (studio, salle de bain sans fenêtre, chambre, séchage du linge), scores calculés sur fiches fabricants, aucun faux test.\n\n## Pages principales\n'+'\n'.join(f'- [{pg["h1"]}]({BASE}{pg["path"]})' for pg in PAGES)+'\n\n## Méthode\nScores sur 100, 9 critères affichés, capacité toujours avec conditions de mesure, donnée non publiée signalée et pénalisée. Aucune promesse santé ni d\'élimination des moisissures.\n')
    open(f'{SITE}/wrangler.jsonc','w').write('{"assets":{"directory":"."},"compatibility_date":"2026-12-21","name":"deshumidificateurappart"}\n')
    open(f'{SITE}/README.md','w').write('# Déshumidificateur Appart\n\nSite statique local, prêt à valider, non publié. Généré par build.py depuis catalogue.json (relevé du 21/12/2026).\n')
    print(len(PAGES),'pages')
if __name__=='__main__': main()
