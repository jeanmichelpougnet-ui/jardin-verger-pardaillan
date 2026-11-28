#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Génère les pages statiques de chaque espèce (espece/<taxon_id>.html), sitemap.xml et robots.txt.

Pourquoi : le site principal est dessiné par JavaScript, donc invisible pour beaucoup d'outils
(moteurs de recherche, aperçus de liens). Ces pages contiennent le nom, la photo et la description
de chaque espèce directement dans le HTML.

À relancer après chaque mise à jour des données :   python3 outils/generer-pages-especes.py
(mettre-a-jour.sh / mettre-a-jour.bat le font automatiquement).

Les pages sont GÉNÉRÉES : ne pas les modifier à la main (elles seraient écrasées).
"""
import html
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SITE = "https://jardin-verger-de-pardaillan.eu"
NOM_SITE = "Jardin-Verger de Pardaillan"

GROUPES_FR = {
    "Insecta": "Insectes", "Plantae": "Plantes", "Fungi": "Champignons", "Arachnida": "Araignées",
    "Aves": "Oiseaux", "Amphibia": "Amphibiens", "Mammalia": "Mammifères", "Reptilia": "Reptiles",
    "Mollusca": "Mollusques",
}


def esc(s):
    return html.escape(str(s or ""), quote=True)


def propre(s):
    return re.sub(r"\s+", " ", str(s or "")).strip()


def coupe(texte, n=155):
    """Coupe proprement à la fin d'un mot (pour la meta description)."""
    t = propre(texte)
    if len(t) <= n:
        return t
    fin = t[:n].rfind(". ")          # de préférence, on s'arrête à la fin d'une phrase
    if fin >= 70:
        return t[:fin + 1]
    return t[:n].rsplit(" ", 1)[0].rstrip(" ,;:(.-") + "…"


def charger():
    data = json.loads((ROOT / "js" / "data-slim.json").read_text(encoding="utf-8"))
    perso_path = ROOT / "js" / "fiches-personnelles.json"
    perso = json.loads(perso_path.read_text(encoding="utf-8")) if perso_path.exists() else {}
    fiches = data.get("fiches", {})
    # Même fusion que le site (applyFichesPersonnelles dans app.js) : les textes saisis à la main l'emportent.
    for row in perso.get("fiches", []) or []:
        if not row or row.get("taxon_id") is None:
            continue
        f = fiches.setdefault(str(row["taxon_id"]), {"name": row.get("nom_latin"), "common": row.get("nom_francais")})
        if row.get("nom_francais"):
            f["common"] = row["nom_francais"]
        for src, dst in (("intro", "intro"), ("description", "description"), ("milieu_de_vie", "biotope"),
                         ("habitat_court", "habitat_court"), ("taille", "taille")):
            if row.get(src) not in (None, ""):
                f[dst] = row[src]
    return data, fiches


def version_assets():
    m = re.search(r"css/style\.css\?v=(\d+)", (ROOT / "index.html").read_text(encoding="utf-8"))
    return m.group(1) if m else "1"


def page(sp, f, v):
    tid = str(sp["taxon_id"])
    latin = propre(f.get("name") or sp.get("name"))
    commun = propre(f.get("common") or sp.get("common"))
    nom = commun or latin
    titre_long = f"{commun} ({latin})" if commun and latin and commun.lower() != latin.lower() else nom
    titre = f"{titre_long} — {NOM_SITE}"

    # Une « description » de moins de 40 caractères est un fragment inutilisable (ex. « nez ») : on l'ignore.
    brut = str(f.get("description") or f.get("intro") or "")
    description = propre(brut) if len(propre(brut)) >= 40 else ""
    meta = coupe(description) if description else \
        f"{titre_long} : espèce observée au {NOM_SITE}, au Touvet (Isère). Photo, milieu de vie et informations sur l'espèce."
    url = f"{SITE}/espece/{tid}.html"

    photo = (sp.get("photo") or f.get("photo") or {})
    img = photo.get("m") or photo.get("l") or photo.get("s") or ""
    og_img = img or f"{SITE}/og.jpg"

    groupe = GROUPES_FR.get(f.get("iconic") or sp.get("iconic"), "")
    statut = (f.get("statut_local") or {}).get("label", "")
    ligne = " · ".join(x for x in (latin if commun else "", groupe, statut) if x)

    # paragraphes de description
    paras = [propre(p) for p in re.split(r"\n\s*\n", brut) if propre(p)] if description else []
    corps = "\n  ".join(f"<p>{esc(p)}</p>" for p in paras)

    infos = []
    hab = propre(f.get("biotope") or f.get("habitat_court"))
    if hab:
        infos.append(f"<li><strong>Milieu de vie :</strong> {esc(coupe(hab, 220))}</li>")
    if f.get("taille"):
        infos.append(f"<li><strong>Taille :</strong> {esc(propre(f['taille']))}</li>")
    if f.get("premiere_obs"):
        a, m_, j = f["premiere_obs"][:10].split("-")
        infos.append(f"<li><strong>Première observation au jardin :</strong> {j}/{m_}/{a}</li>")
    liste = ("<ul>\n    " + "\n    ".join(infos) + "\n  </ul>") if infos else ""

    image = (f'<img src="{esc(img)}" alt="{esc(titre_long + " au " + NOM_SITE)}" '
             f'loading="lazy" style="max-width:100%;border-radius:12px;margin:1rem 0"/>') if img else ""
    credit = ""
    if sp.get("obs_id"):
        credit = (f'<p style="font-size:.85rem;color:#6b7280">Photo : <a href="https://www.inaturalist.org/observations/{esc(sp["obs_id"])}" '
                  f'rel="noopener">observation iNaturalist n° {esc(sp["obs_id"])}</a></p>')

    return f"""<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="UTF-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1"/>
<title>{esc(titre)}</title>
<meta name="description" content="{esc(meta)}"/>
<link rel="canonical" href="{url}"/>
<meta property="og:site_name" content="{esc(NOM_SITE)}"/>
<meta property="og:title" content="{esc(titre)}"/>
<meta property="og:description" content="{esc(meta)}"/>
<meta property="og:type" content="article"/>
<meta property="og:url" content="{url}"/>
<meta property="og:image" content="{esc(og_img)}"/>
<meta property="og:locale" content="fr_FR"/>
<meta name="twitter:card" content="summary_large_image"/>
<link rel="icon" href="data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 100 100'><text y='.9em' font-size='90'>🌿</text></svg>"/>
<link rel="stylesheet" href="../css/style.css?v={v}"/>
<style>.sp-page p,.sp-page ul{{margin:.8rem 0;line-height:1.6}}.sp-page ul{{padding-left:1.2rem}}.sp-page h1{{margin:.4rem 0}}</style>
</head>
<body>
<div class="container sp-page" style="padding:2rem 1rem;max-width:800px;margin:0 auto">
  <p><a href="/">← Retour au site</a></p>
  <h1>{esc(nom)}</h1>
  {f'<p><em>{esc(ligne)}</em></p>' if ligne else ''}
  {image}
  {credit}
  {corps}
  {liste}
  <p><a href="/#espece/{tid}">Voir la fiche complète</a> · <a href="https://www.inaturalist.org/taxa/{tid}" rel="noopener">Voir sur iNaturalist</a></p>
</div>
</body>
</html>
"""


def main():
    data, fiches = charger()
    v = version_assets()
    dossier = ROOT / "espece"
    dossier.mkdir(exist_ok=True)
    ids = []
    for sp in data["species"]:
        tid = str(sp["taxon_id"])
        f = fiches.get(tid, {})
        (dossier / f"{tid}.html").write_text(page(sp, f, v), encoding="utf-8")
        ids.append(tid)
    # supprime les pages d'espèces qui ne sont plus dans les données
    orphelines = [p for p in dossier.glob("*.html") if re.fullmatch(r"\d+", p.stem) and p.stem not in set(ids)]
    for p in orphelines:
        p.unlink()

    date = (data.get("stats", {}).get("updated_at") or "")[:10]
    lm = f"<lastmod>{date}</lastmod>" if date else ""
    urls = [f"  <url><loc>{SITE}/</loc>{lm}<priority>1.0</priority></url>"] + \
           [f"  <url><loc>{SITE}/espece/{t}.html</loc>{lm}</url>" for t in sorted(ids, key=int)]
    (ROOT / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "\n".join(urls) + "\n</urlset>\n", encoding="utf-8")
    robots = ROOT / "robots.txt"
    if not robots.exists():
        robots.write_text(f"User-agent: *\nAllow: /\n\nSitemap: {SITE}/sitemap.xml\n", encoding="utf-8")
    print(f"✓ {len(ids)} pages espece/, sitemap.xml ({len(ids) + 1} adresses)"
          + (f", {len(orphelines)} page(s) obsolète(s) supprimée(s)" if orphelines else ""))


if __name__ == "__main__":
    main()
