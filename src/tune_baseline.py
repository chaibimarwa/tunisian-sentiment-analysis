"""
Recherche des meilleurs réglages de la baseline, sur la VALIDATION uniquement.
Le jeu de test n'est jamais utilisé ici.

Sortie : reports/reglages_baseline.md
"""
from pathlib import Path

import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score
from sklearn.pipeline import FeatureUnion, Pipeline

from preprocessing import preprocess

SEED = 42


def evaluer(train, val, ngram, C, avec_mots):
    caracteres = TfidfVectorizer(analyzer="char_wb", ngram_range=ngram,
                                 min_df=2, sublinear_tf=True)
    if avec_mots:
        mots = TfidfVectorizer(ngram_range=(1, 2), min_df=2, sublinear_tf=True)
        vectorizer = FeatureUnion([("mots", mots), ("caracteres", caracteres)])
    else:
        vectorizer = caracteres
    model = Pipeline([
        ("tfidf", vectorizer),
        ("clf", LogisticRegression(max_iter=2000, C=C, random_state=SEED)),
    ])
    model.fit(train["texte_propre"], train["label"])
    return f1_score(val["label"], model.predict(val["texte_propre"]), average="macro")


def main():
    df = pd.read_csv("data/processed/dataset.csv")
    df["texte_propre"] = df["texte"].apply(preprocess)
    train, val = df[df["split"] == "train"], df[df["split"] == "val"]

    lignes = []
    for avec_mots in [False, True]:
        for ngram in [(1, 4), (2, 5), (2, 6)]:
            for C in [1, 2, 4, 8]:
                f1 = evaluer(train, val, ngram, C, avec_mots)
                nom = ("mots + " if avec_mots else "") + f"caractères {ngram[0]}-{ngram[1]}"
                lignes.append((nom, C, f1))
                print(f"{nom:24} C={C:<3} F1 validation = {f1:.4f}")

    lignes.sort(key=lambda l: -l[2])
    Path("reports").mkdir(exist_ok=True)
    with open("reports/reglages_baseline.md", "w", encoding="utf-8") as f:
        f.write("# Réglages de la baseline (validation)\n\n")
        f.write("| Découpage | C | F1 validation |\n| --- | --- | --- |\n")
        for nom, C, f1 in lignes:
            f.write(f"| {nom} | {C} | {f1:.4f} |\n")


if __name__ == "__main__":
    main()
