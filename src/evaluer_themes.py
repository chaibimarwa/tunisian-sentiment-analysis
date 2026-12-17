"""
Évalue l'analyse par aspect sur evaluation/avis_themes.csv (60 avis annotés à la main).

Deux mesures :
  1. la détection des thèmes : précision, rappel et F1 pour chaque thème ;
  2. le sentiment par thème : pour les thèmes bien détectés, le sentiment est-il juste ?

Lancer depuis la racine du projet :  python src/evaluer_themes.py
"""
from pathlib import Path

import joblib
import pandas as pd

from themes import NOMS, THEMES, analyser_aspects

RACINE = Path(__file__).resolve().parent.parent
FICHIER = RACINE / "evaluation" / "avis_themes.csv"
RAPPORT = RACINE / "reports" / "themes.md"


def lire_annotations(cellule):
    """« prix:negatif|livraison:positif » -> {"prix": "negatif", "livraison": "positif"}"""
    if not isinstance(cellule, str) or not cellule.strip():
        return {}
    return dict(paire.split(":") for paire in cellule.split("|"))


def main():
    model = joblib.load(RACINE / "models" / "baseline.joblib")
    df = pd.read_csv(FICHIER, sep=";")

    vp = {t: 0 for t in THEMES}   # thème annoté ET détecté
    fp = {t: 0 for t in THEMES}   # détecté mais pas annoté
    fn = {t: 0 for t in THEMES}   # annoté mais pas détecté
    bons_sentiments, nb_sentiments = 0, 0
    erreurs = []

    for texte, cellule in zip(df["texte"], df["aspects"]):
        attendu = lire_annotations(cellule)
        predit = {a["theme"]: a["sentiment"] for a in analyser_aspects(model, texte)}
        for t in THEMES:
            if t in attendu and t in predit:
                vp[t] += 1
                nb_sentiments += 1
                if attendu[t] == predit[t]:
                    bons_sentiments += 1
                else:
                    erreurs.append((texte, f"{t} : attendu {attendu[t]}, prédit {predit[t]}"))
            elif t in predit:
                fp[t] += 1
                erreurs.append((texte, f"{t} détecté à tort"))
            elif t in attendu:
                fn[t] += 1
                erreurs.append((texte, f"{t} non détecté"))

    lignes = ["# Analyse par aspect : évaluation", "",
              f"Jeu d'évaluation : {len(df)} avis écrits et annotés à la main "
              "(darija en arabizi et en arabe, français, mélanges).", "",
              "## 1. Détection des thèmes", "",
              "| Thème | Précision | Rappel | F1 | Annotés |", "|---|---|---|---|---|"]
    total_vp, total_fp, total_fn = sum(vp.values()), sum(fp.values()), sum(fn.values())
    for t in THEMES:
        p = vp[t] / (vp[t] + fp[t]) if vp[t] + fp[t] else 0
        r = vp[t] / (vp[t] + fn[t]) if vp[t] + fn[t] else 0
        f1 = 2 * p * r / (p + r) if p + r else 0
        lignes.append(f"| {NOMS[t]} | {p:.2f} | {r:.2f} | {f1:.2f} | {vp[t] + fn[t]} |")
    p = total_vp / (total_vp + total_fp)
    r = total_vp / (total_vp + total_fn)
    f1 = 2 * p * r / (p + r)
    lignes += [f"| **Tous thèmes** | **{p:.2f}** | **{r:.2f}** | **{f1:.2f}** | {total_vp + total_fn} |", "",
               "## 2. Sentiment par thème", "",
               f"Sur les {nb_sentiments} thèmes bien détectés, le sentiment est juste pour "
               f"**{bons_sentiments}** ({bons_sentiments / nb_sentiments:.0%}).", "",
               "## 3. Erreurs restantes", ""]
    lignes += [f"- « {texte} » : {erreur}" for texte, erreur in erreurs] or ["Aucune."]
    lignes += ["", "## Limites", "",
               "- Les avis ont été écrits par les auteurs du lexique : le score est optimiste. "
               "Il faudrait le vérifier sur de vrais avis (Google Maps, pages Facebook).",
               "- Une méthode par mots-clés ne comprend ni l'ironie ni les mots absents du lexique."]

    RAPPORT.write_text("\n".join(lignes) + "\n", encoding="utf-8")
    print("\n".join(lignes[:14 + len(THEMES)]))
    print(f"\n{len(erreurs)} erreurs, détail dans {RAPPORT.relative_to(RACINE)}")


if __name__ == "__main__":
    main()
