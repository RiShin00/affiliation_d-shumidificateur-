import json, re, unicodedata, os
BASE=os.path.dirname(os.path.abspath(__file__)); SITE=os.path.dirname(BASE)
def load():
    out=[]
    for lot in 'ab':
        out+=json.load(open(f'{BASE}/lot-{lot}.json'))
    c=json.load(open(f'{BASE}/lot-c.json')); out+=c['modeles']
    return out
def slug(s):
    s=unicodedata.normalize('NFKD',s).encode('ascii','ignore').decode().lower()
    return re.sub(r'[^a-z0-9]+','-',s).strip('-')
def num(v):
    if isinstance(v,(int,float)): return float(v)
    if not v: return None
    m=re.search(r'\d+(?:[.,]\d+)?',str(v)); return float(m.group().replace(',','.')) if m else None
def first_db(v):
    if not v or 'non publié' in str(v)[:12]: return None
    ms=[float(x.replace(',','.')) for x in re.findall(r'(\d+(?:[.,]\d+)?)\s*dB',str(v))]
    return min(ms) if ms else None
def watts(v):
    if isinstance(v,(int,float)): return float(v)
    if not v or str(v).startswith('non publié'): return None
    ms=[float(x) for x in re.findall(r'(\d+)\s*W\b',str(v))]
    if ms: return max(ms)
    m=re.fullmatch(r'\s*(\d+)\s*(?:à|-)\s*(\d+)\s*',str(v))
    return float(m.group(2)) if m else None
def yes(v):
    s=str(v or '').lower()
    return s.startswith('oui') or 'oui,' in s[:30] or s=='oui'
def norm(x):
    prix=x.get('prix_fr_eur'); marchand=x.get('marchand_fr'); urlp=x.get('url_prix') or x.get('url_marchand')
    if isinstance(x.get('prix_fr'),dict):
        prix=x['prix_fr'].get('montant_eur'); marchand=x['prix_fr'].get('marchand'); urlp=x['prix_fr'].get('url')
    name=x['modele_exact']
    marque=x.get('marque','')
    if marque and marque.lower() not in name.lower() and 'non affichée' not in marque:
        display=f"{marque} {name}"
    elif 'non affichée' in marque: display=f"Castorama {name}"
    else: display=name
    display=display.replace(' (PB-18-EU, version standard sans application)','').replace(' (EU) — Aqua Dry 10L',' Aqua Dry').replace(' Tasciugo AriaDry Multi','').replace(' (MD12048)',' MD12048').replace(' (version EU 20 L/j, EAN 4048164108954)','').replace(' MADI0001 12L/j',' 12L').replace(' D003A-12L 12L/J',' 12L').replace(' WDH-316DB 16L/J',' WDH-316DB').replace(' D002A 10L/J',' D002A 10L')
    cond=x.get('conditions_mesure') or x.get('conditions_mesure_capacite') or 'conditions non publiées'
    return dict(
      slug=slug(display), nom=display, marque=marque, modele=name, technologie=x.get('technologie','non publié'),
      capacite=num(x.get('capacite_l_par_jour') or x.get('capacite_l_jour')), conditions=str(cond),
      surface=str(x.get('surface_conseillee_fabricant') or x.get('surface_conseillee') or 'non publié'),
      bruit=str(x.get('bruit_db_par_mode') or x.get('bruit_db') or 'non publié'), bruit_min=first_db(x.get('bruit_db_par_mode') or x.get('bruit_db')),
      conso=str(x.get('consommation_w') or 'non publié'), watts=watts(x.get('consommation_w')),
      reservoir=num(x.get('reservoir_l')), arret=str(x.get('arret_automatique_reservoir_plein') or x.get('arret_auto_reservoir_plein') or 'non publié'),
      drainage=str(x.get('drainage_continu_tuyau') or 'non publié'), pompe=str(x.get('pompe') or x.get('pompe_relevage') or 'non publié'),
      hygrostat=str(x.get('hygrostat_plage') or 'non publié'), minuterie=str(x.get('minuterie') or 'non publié'),
      linge=str(x.get('mode_linge') or 'non publié'), nuit=str(x.get('mode_nuit') or 'non publié'),
      redemarrage=str(x.get('redemarrage_automatique') or x.get('redemarrage_auto_coupure') or 'non publié'),
      temperature=str(x.get('plage_temperature') or x.get('plage_temperature_fonctionnement') or x.get('plage_temperature_c') or 'non publié'),
      ip=str(x.get('indice_ip') or 'non publié'), dimensions=str(x.get('dimensions_mm') or 'non publié'),
      poids=num(x.get('poids_kg')), roulettes=str(x.get('roulettes_poignee') or 'non publié'),
      garantie=str(x.get('garantie') or 'non publié'), prix=prix, marchand=str(marchand or 'non vérifié'), url_prix=urlp,
      sources=(x.get('sources_fabricant') or [])+(x.get('sources') or [])+(x.get('sources_complementaires') or []),
      notes=str(x.get('notes') or x.get('remarques') or ''), date='21/12/2026')
def score(p):
    s={}; det={}
    cap=p['capacite'] or 0
    base={10:14,12:17,14:19,16:21,20:23}.get(round(cap), 12 if cap<10 else 23)
    cond=p['conditions'].lower()
    bonus=2 if '20 °c / 60' in cond else (1 if '30 °c' in cond else 0)
    s['capacite']=min(25,base+bonus); det['capacite']=f"{cap:g} L/j annoncés ; {p['conditions']}"
    db=p['bruit_min']
    s['bruit']=0 if db is None else (15 if db<=35 else 13 if db<=38 else 11 if db<=40 else 9 if db<=43 else 7 if db<=46 else 5 if db<=48 else 2)
    det['bruit']=p['bruit']
    w=p['watts']
    s['consommation']=2 if w is None else (12 if w<=160 else 10 if w<=210 else 8 if w<=270 else 6 if w<=330 else 4 if w<=430 else 2)
    det['consommation']=p['conso'] if isinstance(p['conso'],str) else f"{p['conso']} W"
    r=p['reservoir'] or 0
    pts=6 if r>=4.5 else 5 if r>=3 else 4 if r>=2.4 else 3 if r>=2 else 2
    if 'oui' in p['drainage'].lower()[:20]: pts+=4
    if yes(p['arret']): pts+=2
    s['reservoir']=min(12,pts); det['reservoir']=f"Réservoir {r:g} L ; drainage : {p['drainage']}"
    pts=0
    if 'non publié' not in p['hygrostat'].lower()[:15]: pts+=4
    if yes(p['minuterie']): pts+=2
    if yes(p['linge']): pts+=2
    if yes(p['nuit']) or 'silence' in p['nuit'].lower() or 'sommeil' in p['nuit'].lower(): pts+=1
    if yes(p['redemarrage']): pts+=1
    s['reglages']=min(10,pts); det['reglages']=f"Hygrostat {p['hygrostat']} ; minuterie {p['minuterie']}"
    kg=p['poids'] or 99
    pts=8 if kg<=9.5 else 7 if kg<=11 else 6 if kg<=12 else 5 if kg<=13.5 else 4 if kg<=15 else 3
    if 'conflit' in str(p['poids']): pts-=1
    s['encombrement']=pts; det['encombrement']=f"{kg:g} kg ; {p['dimensions']}"
    ip=p['ip'].upper()
    s['securite']=7 if 'IPX4' in ip else 5 if 'IPX2' in ip else 4 if 'IPX1' in ip else 2 if 'IPX0' in ip else 3
    det['securite']=f"Indice de protection : {p['ip']}"
    g=p['garantie'].lower()
    s['garantie']=5 if g.startswith('5 ans') else 4 if (g.startswith('3 ans') or 'prolongeable à 3 ans' in g) else 3 if (g.startswith('2 ans') or g.startswith('24 mois')) else 1
    det['garantie']=p['garantie']
    if p['prix'] is None: s['rapport']=1
    else:
        cpp=p['prix']/max(cap,1)
        s['rapport']=5 if cpp<=11 else 4 if cpp<=14 else 3 if cpp<=18 else 2 if cpp<=23 else 1
    det['rapport']=f"{p['prix']:.2f} € chez {p['marchand']}".replace('.',',') if p['prix'] else 'Prix FR non vérifié en direct'
    p['scores']=s; p['details_score']=det; p['total']=sum(s.values())
    p['lettre']='A' if p['total']>=85 else 'B' if p['total']>=75 else 'C' if p['total']>=65 else 'D'
    # avantages / inconvénients réels dérivés des données
    av=[]; inc=[]
    if '20 °c / 60' in cond: av.append('Capacité aussi publiée à 20 °C / 60 % HR, conditions proches d\'un logement')
    if db is not None and db<=38: av.append(f'Bruit annoncé dès {db:g} dB, parmi les plus bas du comparatif')
    if w is not None and w<=210: av.append(f'Consommation contenue : {det["consommation"]}')
    if r>=4: av.append(f'Grand réservoir de {r:g} L, vidages espacés')
    if g.startswith('5 ans'): av.append('Garantie fabricant de 5 ans incluse')
    if yes(p['linge']): av.append('Mode ou fonction séchage du linge')
    if 'oui' in p['drainage'].lower()[:20]: av.append('Drainage continu possible')
    if cap>=20: av.append('Capacité annoncée de 20 L/j pour les pièces les plus humides')
    if db is None: inc.append('Niveau sonore non publié par le fabricant')
    elif db>=46: inc.append(f'Bruit annoncé de {db:g} dB, élevé pour une chambre')
    if w is None: inc.append('Consommation non publiée sur la fiche FR')
    elif w>=330: inc.append(f'Consommation élevée : {det["consommation"]}')
    if 'non publiées' in cond or 'non publiés' in cond: inc.append('Conditions de mesure de la capacité non publiées')
    if r and r<=2: inc.append(f'Petit réservoir de {r:g} L, à vider souvent sans drainage')
    if p['ip'].lower()=='non publié': inc.append('Indice de protection contre l\'eau non publié : prudence en salle de bain')
    if p['prix'] and p['prix']>=290: inc.append('Prix élevé face aux modèles de capacité proche')
    if p['prix'] is None: inc.append('Prix français non vérifié en direct au moment du relevé')
    if 'non publié' in g: inc.append('Garantie non publiée sur la fiche relevée')
    if kg>=14: inc.append(f'Encombrant et lourd : {kg:g} kg')
    p['avantages']=av[:4]; p['inconvenients']=inc[:4]
    return p
items=[score(norm(x)) for x in load()]
items.sort(key=lambda p:-p['total'])
json.dump(items,open(f'{SITE}/catalogue.json','w'),ensure_ascii=False,indent=1)
with open(f'{SITE}/catalogue.md','w') as f:
    f.write('# Catalogue déshumidificateurs — relevé du 21/12/2026\n\n')
    f.write('Scores calculés selon la grille du plan (capacité 25, bruit 15, consommation 12, réservoir/drainage 12, réglages 10, encombrement 8, sécurité salle de bain 8, garantie 5, rapport qualité-prix 5). '
            'Barèmes : capacité selon L/j annoncés + bonus transparence si conditions publiées (+1) et capacité à 20 °C/60 % HR publiée (+2) ; bruit selon dB minimum annoncé (≤35 dB = 15 … >48 dB = 2, non publié = 0) ; '
            'consommation selon watts max publiés (≤160 W = 12 … >430 W = 2, non publié = 2) ; réservoir selon volume + drainage + arrêt auto ; réglages = hygrostat 4 + minuterie 2 + linge 2 + nuit 1 + redémarrage 1 ; '
            'encombrement selon poids ; sécurité selon indice IP publié (IPX4 = 7, IPX2 = 5, IPX1 = 4, IPX0 = 2, non publié = 3) ; garantie 5 ans = 5, 3 ans = 4, 2 ans = 3, non publiée = 1 ; rapport = prix par litre/jour annoncé. '
            'Donnée introuvable = « non publié », jamais inventée.\n\n')
    for p in items:
        f.write(f"## {p['nom']} — {p['total']}/100 {p['lettre']}\n\n")
        f.write(f"- Prix : {p['prix']} € chez {p['marchand']} ({p['url_prix']})\n- Capacité : {p['capacite']} L/j — {p['conditions']}\n- Bruit : {p['bruit']}\n- Consommation : {p['conso']}\n- Réservoir : {p['reservoir']} L ; drainage : {p['drainage']} ; pompe : {p['pompe']}\n- Réglages : hygrostat {p['hygrostat']} ; minuterie {p['minuterie']} ; linge {p['linge']} ; nuit {p['nuit']} ; redémarrage {p['redemarrage']}\n- Température : {p['temperature']} ; IP : {p['ip']} ; dimensions : {p['dimensions']} ; poids : {p['poids']} kg ; {p['roulettes']}\n- Garantie : {p['garantie']} ; surface conseillée : {p['surface']}\n- Sous-scores : {p['scores']}\n- Sources : {'; '.join(p['sources'])}\n- Notes : {p['notes']}\n\n")
for p in items: print(p['total'],p['lettre'],p['nom'],p['prix'],p['scores'])
print(len(items),'modeles')
