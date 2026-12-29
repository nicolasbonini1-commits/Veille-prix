#!/usr/bin/env python3
"""Trie les offres des e-mails d'alerte Dealabs selon envies.json (config_min du PC portable).

Ne se connecte à rien : lit seulement les e-mails déjà reçus (fichiers JSON rendus par l'outil Gmail).
  filtre_dealabs.py mails  FICHIER...            e-mails Gmail en FULL_CONTENT -> offres triées (JSON)
  filtre_dealabs.py titre  "TITRE" [PRIX]        juge un seul titre
Verdicts : CONFORME (tout est écrit et suffit), A_VERIFIER (rien d'inférieur, mais il manque une donnée),
           REJETE (une donnée est inférieure), HORS_SUJET (pas un PC portable).
"""
import html, json, re, sys
from pathlib import Path

ICI = Path(__file__).resolve().parent
ENVIES = json.loads((ICI.parent / "envies.json").read_text(encoding="utf-8"))
MIN = next(e for e in ENVIES["envies"] if e["id"] == "pc-portable")["config_min"]
PROC = json.loads((ICI / "processeurs.json").read_text(encoding="utf-8"))


def normaliser(t):
    t = html.unescape(t).lower().replace("\u00a0", " ").replace("\u202f", " ")
    t = re.sub(r"[™®]|\((?:r|tm)\)", "", t)
    t = re.sub(r"(\d)\s*(go|gb|to|tb)\b", lambda m: m[1] + " " + {"gb": "go", "tb": "to"}.get(m[2], m[2]), t)
    t = re.sub(r"\b2\s*[x×]\s*(4|8|16|32) go\b", lambda m: f"{int(m[1]) * 2} go", t)          # 2 x 8 Go = 16 Go
    t = re.sub(r"\b(8|16|24|32)\s*(?:go)?\s*[/+]\s*(256|512|1000|1024) go\b", r"\1 go ram, \2 go ssd", t)  # 16/512 Go
    return re.sub(r"\s+", " ", t)


def processeur(t):
    """Renvoie (nom, score ou None, motif de rejet ou None)."""
    if any(re.search(rf"\b{a}\b", t) for a in PROC["arm"]):
        return "Snapdragon", None, "processeur ARM (incompatibilités, machines virtuelles)"
    m = re.search(r"\b(i[3579])[\s-]*(\d{4,5}[a-z]{1,2}\d?|1\d{3}g\d|\d{4,5})\b", t)
    if m:
        nom = f"{m[1]}-{m[2]}"
        if m[1] == "i3":
            return nom, None, "Core i3, inférieur à la référence"
        score = PROC["scores"].get(nom)
        if score is None:
            n = re.match(r"\d+", m[2])[0]
            gen = int(n[:2]) if len(n) == 5 or n[0] == "1" else int(n[0])
            if gen < 11:
                return nom, None, f"Intel de {gen}e génération, plus ancien que la référence"
        return nom, score, None
    # 0,8 : « Ryzen 5 40 » ne doit pas être lu dans « Ryzen 5 4000 » ni « ryzen 5, 40 wh »
    m = re.search(r"\b(?:ryzen|r)\s*(ai\s*)?([3579])\s*(?:pro\s*)?-?\s*(\d{4}(?:hs|hx|h|u|c)?|\d{2,3})\b(?!\s*(?:wh|go|hz))", t)
    if m:
        nom = f"ryzen {'ai ' if m[1] else ''}{m[2]} {m[3]}"
        score = PROC["scores"].get(nom)
        return nom, score, ("Ryzen 3, inférieur à la référence" if m[2] == "3" else None)
    m = re.search(r"\bcore\s*(ultra\s*)?([3579])[\s-]*(\d{3}[a-z]?)\b", t)
    if m:
        nom = f"core {'ultra ' if m[1] else ''}{m[2]} {m[3]}"
        return nom, PROC["scores"].get(nom), ("Core 3, inférieur à la référence" if m[2] == "3" and not m[1] else None)
    m = re.search(r"\b(i7)[\s-]*(\d{3}u)\b", t)          # « i7 150U » = Core 7 150U mal écrit
    if m:
        return f"core 7 {m[2]}", PROC["scores"].get(f"core 7 {m[2]}"), None
    if any(re.search(rf"\b{a}\b", t) for a in PROC["trop_faibles_par_famille"]):
        return "entrée de gamme", None, "processeur d'entrée de gamme, inférieur à la référence"
    m = re.search(r"\bryzen\s*[3579]\b|\bcore\s*(?:i|ultra\s*)?[3579]\b|\bi[3579]\b", t)
    if m:
        return m[0] + " (modèle non précisé)", None, ("gamme inférieure" if m[0].endswith("3") else None)
    return None, None, None


def capacites(t):
    """Renvoie (ram_go, ssd_go) ; None si absent. La RAM est le nombre <= 128 collé à RAM/DDR, sinon le plus petit."""
    val = [(float(m[1]) * (1000 if m[2] == "to" else 1), m.start(), m.end()) for m in re.finditer(r"\b(\d+(?:\.\d+)?) (go|to)\b", t)]
    ram = ssd = None
    for v, a, b in val:
        av, ap = t[max(0, a - 14):a], t[b:b + 24]
        if v <= 128 and (re.search(r"(ram|ddr\d\w*|mémoire)[\s:/-]*(de )?$", av) or re.match(r"[\s,/-]*(de )?(lp)?(ram|ddr|mémoire|so-?dimm)", ap)):
            ram = ram or v
        elif v >= 120:
            ssd = max(ssd or 0, v)
    if ram is None:
        petits = [v for v, _, _ in val if v in (4, 8, 12, 16, 24, 32, 48, 64)]
        ram = petits[0] if petits else None
    return ram, ssd


def juger(titre, prix=None):
    t = normaliser(titre)
    r = {"titre": titre.strip(), "prix": prix, "rejets": [], "manques": [], "plus": []}
    accessoire = re.search(r"\b(housse|sacoche|chargeur (?:pc|pour)|batterie pc|station d'accueil|support pour|refroidisseur|barrette|sodimm|so-dimm)\b", t)
    if not re.search(r"\b(pc portables?|ordinateurs? portables?|laptop|notebook|latitude|thinkpad|elitebook|probook|ideapad|vivobook|zenbook|macbook)\b", t) or (accessoire and not re.search(r"\b(ryzen|i[3579]|core)\b", t)):
        return {**r, "verdict": "HORS_SUJET"}
    if "macbook" in t:
        r["rejets"].append("Mac : pas Windows 11")

    nom, score, motif = processeur(t)
    r["processeur"], r["passmark"] = nom, score
    ref, seuil = MIN["cpu_passmark_reference"], MIN["cpu_passmark_reference"] * (1 - MIN["cpu_marge"])
    if motif:
        r["rejets"].append(motif)
    elif score is not None and score < seuil:
        r["rejets"].append(f"{nom} : PassMark {score}, sous la référence ({ref})")
    elif score is None:
        r["manques"].append("processeur exact" if nom is None or "non précisé" in nom else f"score PassMark de {nom}")
    elif score > ref * 1.1:
        r["plus"].append(f"processeur + {round((score / ref - 1) * 100)} %")

    ram, ssd = capacites(t)
    r["ram_go"], r["ssd_go"] = ram, ssd
    for v, mini, lib in ((ram, MIN["ram_go"], "RAM"), (ssd, MIN["ssd_go"], "SSD")):
        if v is None:
            r["manques"].append(lib)
        elif v < mini:
            r["rejets"].append(f"{lib} {v:g} Go, il en faut {mini}")
        elif v >= mini * 1.9:
            r["plus"].append(f"{lib} {v:g} Go")

    m = re.search(r"\b(1[0-9](?:[.,]\d)?)\s*(?:\"|''|”|″|pouces|p\b)", t)
    if not m:
        r["manques"].append("taille d'écran")
    elif float(m[1].replace(",", ".")) < MIN["ecran_pouces"]:
        r["rejets"].append(f"écran de {m[1]} pouces, trop petit")
    if re.search(r"\b(?:full hd|fhd\+?|wuxga|wqxga|qhd|2[.,]\dk|3k|4k|uhd|oled|1920\s*x)", t) is None:
        r["rejets" if re.search(r"1366\s*x\s*768|\bhd\b(?!\+)", t) else "manques"].append("définition d'écran")
    if re.search(r"\btn\b", t):
        r["rejets"].append("dalle TN, inférieure à l'IPS")

    if re.search(r"sans (?:os|windows)|freedos|\blinux\b|chromebook|chrome os", t):
        r["rejets"].append("vendu sans Windows")
    elif not re.search(r"windows\s*11|\bwin\s*11|\bw11\b", t):
        r["manques"].append("Windows 11")
    if re.search(r"qwerty|qwertz", t):
        r["rejets"].append("clavier QWERTY ou QWERTZ")
    elif "azerty" not in t:
        r["manques"].append("clavier AZERTY")
    if re.search(r"sans chargeur", t):
        r["manques"].append("chargeur non fourni (à ajouter au prix)")

    pm = MIN["prix_max"]
    plafond = max([pm["base"]] + ([pm["ssd_1to"]] if (ssd or 0) >= 1000 else []) + ([pm["ram_32go"]] if (ram or 0) >= 32 else []))
    if prix is None:
        r["manques"].append("prix")
    elif prix > plafond:
        r["rejets"].append(f"{prix:g} €, au-dessus du plafond de {plafond} €")
    elif prix <= MIN["prix_foncer"]:
        r["plus"].append(f"prix sous {MIN['prix_foncer']} €")
    r["verdict"] = "REJETE" if r["rejets"] else ("A_VERIFIER" if r["manques"] else "CONFORME")
    return r


def offres_du_mail(m):
    """Extrait les offres d'un e-mail Dealabs. Le format des alertes par mot-clé n'a pas encore été vu : si rien n'est trouvé, le dire."""
    corps = html.unescape(m.get("htmlBody") or "")
    corps = re.sub(r"(?is)<(style|head|script).*?</\1>|<!--.*?-->", " ", corps)
    lignes = [x.strip() for x in re.sub(r"<[^>]+>", "\n", corps).splitlines() if x.strip()]
    texte = html.unescape(m.get("plaintextBody") or "")
    raison = next((lignes[i + 1] for i, x in enumerate(lignes[:-1]) if x.startswith("Pourquoi ce message")), "")
    liens = list(dict.fromkeys(re.findall(r"https://www\.dealabs\.com/(?:bons-plans|codes-promo)/[^\s\"'<>?]*-(\d{6,})", texte + " " + corps)))
    titres = [t.strip() for t in re.findall(r"pour vous : (.+)", texte)]
    if not titres:
        titres = [x for x in lignes if re.search(r"pc portable|ordinateur portable|latitude|thinkpad", x, re.I) and len(x) > 25]
    res = []
    for i, titre in enumerate(dict.fromkeys(titres)):
        pos = next((k for k, x in enumerate(lignes) if x == titre), None)
        prix = None
        if pos is not None:
            for x in lignes[pos + 1:pos + 5]:
                p = re.fullmatch(r"(\d[\d\s.\u202f]*(?:,\d{1,2})?)\s*€", x)
                if p:
                    prix = float(re.sub(r"[\s.\u202f]", "", p[1]).replace(",", "."))
                    break
        res.append({"titre": titre, "prix": prix, "deal": liens[i] if i < len(liens) else None})
    return raison, res


def main(a):
    if len(a) >= 2 and a[0] == "titre":
        print(json.dumps(juger(a[1], float(a[2].replace(",", ".")) if len(a) > 2 else None), ensure_ascii=False, indent=1))
    elif len(a) >= 2 and a[0] == "mails":
        vus, sortie, illisibles = {}, [], []
        for f in a[1:]:
            d = json.loads(Path(f).read_text(encoding="utf-8"))
            for m in d.get("messages", [d]):
                raison, offres = offres_du_mail(m)
                if not offres:
                    illisibles.append({"id": m.get("id"), "sujet": m.get("subject"), "raison": raison})
                for o in offres:
                    cle = o["deal"] or o["titre"].lower()
                    if cle in vus:
                        vus[cle]["alertes"].append(raison)
                        continue
                    j = {**juger(o["titre"], o["prix"]), "deal": o["deal"], "mail": m.get("viewUrl"), "date": m.get("date"), "alertes": [raison]}
                    vus[cle] = j
                    sortie.append(j)
        sortie.sort(key=lambda x: ["CONFORME", "A_VERIFIER", "REJETE", "HORS_SUJET"].index(x["verdict"]))
        print(json.dumps({"offres": sortie, "mails_illisibles": illisibles}, ensure_ascii=False, indent=1))
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
