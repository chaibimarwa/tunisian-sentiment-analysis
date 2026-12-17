"""
Deuxième modèle classique : TF-IDF (caractères) + XGBoost.
On le compare à la baseline (régression logistique) sur les mêmes données.

Entrée  : data/processed/dataset.csv
Sorties : models/xgboost.joblib
          reports/xgboost.md
"""
import time
from pathlib import Path

import joblib
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics import classification_report, f1_score
from sklearn.pipeline import Pipeline
from xgboost import XGBClassifier

from train_baseline import load_data

MODELS_DIR = Path("models")
REPORTS_DIR = Path("reports")
SEED = 42

# XGBoost veut des étiquettes 0 / 1, pas du texte
LABELS = {"negatif": 0, "positif": 1}
NAMES = {v: k for k, v in LABELS.items()}


def make_pipeline():
    return Pipeline([
        # Même découpage en caractères que la baseline, mais on garde
        # seulement les 20 000 morceaux les plus fréquents : XGBoost est
        # plus lent que la régression logistique sur beaucoup de colonnes.
        ("tfidf", TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 5),
                                  min_df=2, sublinear_tf=True,
                                  max_features=20000)),
        ("clf", XGBClassifier(
            n_estimators=600,      # nombre maximum d'arbres
            max_depth=6,           # profondeur de chaque arbre
            learning_rate=0.1,     # taille de chaque correction
            subsample=0.8,         # chaque arbre voit 80 % des commentaires
            colsample_bytree=0.5,  # ... et 50 % des colonnes
            eval_metric="logloss",
            early_stopping_rounds=30,  # s'arrête si la validation ne progresse plus
            n_jobs=-1,             # utilise tous les cœurs du processeur
            random_state=SEED,
        )),
    ])


def main():
    train, val, test = load_data()
    y_train = train["label"].map(LABELS)
    y_val = val["label"].map(LABELS)

    model = make_pipeline()
    # La validation sert à l'arrêt anticipé : il faut la transformer
    # avec le TF-IDF appris sur train avant de la donner à XGBoost.
    tfidf = model.named_steps["tfidf"]
    X_train = tfidf.fit_transform(train["texte_propre"])
    X_val = tfidf.transform(val["texte_propre"])

    start = time.time()
    model.named_steps["clf"].fit(X_train, y_train,
                                 eval_set=[(X_val, y_val)], verbose=False)
    duree = time.time() - start
    best_iter = model.named_steps["clf"].best_iteration
    print(f"Entraînement : {duree:.0f} s, {best_iter + 1} arbres retenus")

    pred_val = pd.Series(model.predict(val["texte_propre"])).map(NAMES)
    f1_val = f1_score(val["label"], pred_val, average="macro")
    print(f"F1 validation = {f1_val:.3f}")

    pred_test = pd.Series(model.predict(test["texte_propre"])).map(NAMES).values
    f1_test = f1_score(test["label"], pred_test, average="macro")
    report = classification_report(test["label"], pred_test, digits=3)
    print(f"F1 test       = {f1_test:.3f}\n")
    print(report)

    test = test.assign(pred=pred_test)
    print("F1 par écriture (test) :")
    rows = []
    for script, g in test.groupby("ecriture"):
        f1 = f1_score(g["label"], g["pred"], average="macro")
        rows.append((script, len(g), f1))
        print(f"  {script:7} {len(g):5}  {f1:.3f}")

    MODELS_DIR.mkdir(exist_ok=True)
    REPORTS_DIR.mkdir(exist_ok=True)
    joblib.dump(model, MODELS_DIR / "xgboost.joblib")
    with open(REPORTS_DIR / "xgboost.md", "w", encoding="utf-8") as f:
        f.write("# TF-IDF (caractères) + XGBoost\n\n")
        f.write(f"- Arbres retenus : {best_iter + 1}\n")
        f.write(f"- Durée d'entraînement : {duree:.0f} s\n")
        f.write(f"- F1 validation : {f1_val:.3f}\n")
        f.write(f"- F1 test : **{f1_test:.3f}**\n\n")
        f.write("```\n" + report + "```\n\n")
        f.write("## F1 par écriture (test)\n\n| Écriture | Nombre | F1 |\n| --- | --- | --- |\n")
        for script, n, f1 in rows:
            f.write(f"| {script} | {n} | {f1:.3f} |\n")
    print(f"\nRapport -> {REPORTS_DIR / 'xgboost.md'}")


if __name__ == "__main__":
    main()
