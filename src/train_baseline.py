"""
Modèle de référence (baseline) : TF-IDF + régression logistique.

Entrée  : data/processed/dataset.csv
Sorties : models/baseline.joblib   (le modèle entraîné)
          reports/baseline.md      (les scores)
          reports/baseline_confusion.png
"""
from pathlib import Path

import joblib
import matplotlib
matplotlib.use("Agg")  # pas de fenêtre : on enregistre l'image directement
import matplotlib.pyplot as plt
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (ConfusionMatrixDisplay, classification_report,
                             f1_score)
from sklearn.pipeline import FeatureUnion, Pipeline

from preprocessing import preprocess

DATA = Path("data/processed/dataset.csv")
MODELS_DIR = Path("models")
REPORTS_DIR = Path("reports")
SEED = 42
SEUIL = 0.01  # gain minimal (en F1) pour adopter un modèle plus complexe


# ---------- 1. Charger et prétraiter ----------

def load_data():
    df = pd.read_csv(DATA)
    df["texte_propre"] = df["texte"].apply(preprocess)
    df = df[df["texte_propre"] != ""]  # commentaires d'emojis seuls
    return (df[df["split"] == "train"],
            df[df["split"] == "val"],
            df[df["split"] == "test"])


# ---------- 2. Les deux façons de transformer le texte en nombres ----------

def make_pipeline(kind):
    mots = TfidfVectorizer(ngram_range=(1, 2), min_df=2, sublinear_tf=True)
    caracteres = TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 5),
                                 min_df=2, sublinear_tf=True)
    if kind == "mots":
        # Chaque mot (et chaque paire de mots voisins) devient une colonne
        vectorizer = mots
    elif kind == "caracteres":
        # Chaque morceau de 2 à 5 caractères devient une colonne
        vectorizer = caracteres
    else:
        # Les deux à la fois : les mots exacts ET leurs morceaux
        vectorizer = FeatureUnion([("mots", mots), ("caracteres", caracteres)])
    return Pipeline([
        ("tfidf", vectorizer),
        ("clf", LogisticRegression(max_iter=2000, C=2.0, random_state=SEED)),
    ])


def main():
    train, val, test = load_data()
    print(f"train : {len(train)}  |  val : {len(val)}  |  test : {len(test)}\n")

    # ---------- 3. Entraîner les deux variantes, comparer sur VALIDATION ----------
    results = {}
    for kind in ["mots", "caracteres", "mots+caracteres"]:
        model = make_pipeline(kind)
        model.fit(train["texte_propre"], train["label"])
        pred = model.predict(val["texte_propre"])
        f1 = f1_score(val["label"], pred, average="macro")
        n_features = len(model.named_steps["tfidf"].get_feature_names_out())
        results[kind] = (model, f1)
        print(f"{kind:15} -> F1 validation = {f1:.3f}  ({n_features} colonnes)")

    # On ne garde une variante plus complexe que si elle gagne au moins
    # SEUIL point de F1 en validation : un écart plus petit peut venir du hasard
    # (environ ±0,5 point sur 2 563 commentaires).
    best_kind = "caracteres"
    if results["mots+caracteres"][1] - results["caracteres"][1] >= SEUIL:
        best_kind = "mots+caracteres"
    best_model = results[best_kind][0]
    print(f"\nMeilleure variante : {best_kind}")

    # ---------- 4. Note finale sur TEST (une seule fois) ----------
    pred_test = best_model.predict(test["texte_propre"])
    f1_test = f1_score(test["label"], pred_test, average="macro")
    report = classification_report(test["label"], pred_test, digits=3)
    print(f"\nF1 test = {f1_test:.3f}\n")
    print(report)

    # Score par écriture : le modèle marche-t-il aussi bien sur l'arabizi ?
    test = test.assign(pred=pred_test)
    by_script = (test.groupby("ecriture")
                 .apply(lambda g: pd.Series({
                     "nb": len(g),
                     "f1": f1_score(g["label"], g["pred"], average="macro"),
                 }), include_groups=False))
    print("F1 par écriture (test) :")
    print(by_script.round(3))

    # Score par corpus : l'ajout du français ne doit pas dégrader la darija
    test["langue"] = test["source"].map(lambda s: "français" if s == "allocine" else "darija")
    by_lang = (test.groupby("langue")
               .apply(lambda g: pd.Series({
                   "nb": len(g),
                   "f1": f1_score(g["label"], g["pred"], average="macro"),
               }), include_groups=False))
    print("\nF1 par langue (test) :")
    print(by_lang.round(3))

    # ---------- 5. Enregistrer le modèle et les résultats ----------
    MODELS_DIR.mkdir(exist_ok=True)
    REPORTS_DIR.mkdir(exist_ok=True)
    joblib.dump(best_model, MODELS_DIR / "baseline.joblib")

    ConfusionMatrixDisplay.from_predictions(test["label"], pred_test, cmap="Blues")
    plt.title(f"Baseline TF-IDF ({best_kind}) – test")
    plt.savefig(REPORTS_DIR / "baseline_confusion.png", dpi=120, bbox_inches="tight")

    with open(REPORTS_DIR / "baseline.md", "w", encoding="utf-8") as f:
        f.write("# Baseline : TF-IDF + régression logistique\n\n")
        f.write("| Variante | F1 validation |\n| --- | --- |\n")
        for kind, (_, f1) in results.items():
            f.write(f"| {kind} | {f1:.3f} |\n")
        f.write(f"\nVariante retenue : **{best_kind}**, F1 test = **{f1_test:.3f}**\n\n")
        f.write("```\n" + report + "```\n\n")
        f.write("## F1 par écriture (test)\n\n| Écriture | Nombre | F1 |\n| --- | --- | --- |\n")
        for script, row in by_script.iterrows():
            f.write(f"| {script} | {int(row['nb'])} | {row['f1']:.3f} |\n")
        f.write("\n## F1 par langue (test)\n\n| Langue | Nombre | F1 |\n| --- | --- | --- |\n")
        for langue, row in by_lang.iterrows():
            f.write(f"| {langue} | {int(row['nb'])} | {row['f1']:.3f} |\n")
    print(f"\nModèle  -> {MODELS_DIR / 'baseline.joblib'}")
    print(f"Rapport -> {REPORTS_DIR / 'baseline.md'}")


if __name__ == "__main__":
    main()
