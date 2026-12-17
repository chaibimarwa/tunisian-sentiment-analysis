"""
Fusionne TSAC et TUNIZI en un seul jeu de données propre.

Entrée  : data/raw/ (créé par download_data.py)
Sortie  : data/processed/dataset.csv
Colonnes: texte, label, ecriture, source, split
"""
import re
from pathlib import Path

import pandas as pd
from sklearn.model_selection import train_test_split

from preprocessing import preprocess

RAW_DIR = Path("data/raw")
OUT_DIR = Path("data/processed")
SEED = 42  # graine fixe : la séparation est identique à chaque exécution

ARABIC = re.compile(r"[\u0600-\u06FF]")
LATIN = re.compile(r"[A-Za-zÀ-ÿ]")


# ---------- 1. Fonctions de nettoyage ----------

def fix_encoding(text):
    """Répare les accents mal encodés : 'Ã©' -> 'é'."""
    if "Ã" in text or "Â" in text:
        try:
            return text.encode("latin-1").decode("utf-8")
        except (UnicodeEncodeError, UnicodeDecodeError):
            return text
    return text


def clean_text(text):
    """Nettoyage minimal : encodage, guillemets parasites, espaces."""
    text = fix_encoding(str(text))
    text = text.replace("_x000D_", " ")  # retour à la ligne Excel mal converti
    text = text.strip().strip('"')
    text = re.sub(r"\s+", " ", text)  # plusieurs espaces -> un seul
    return text.strip()


def detect_script(text):
    """Écriture du commentaire : arabe, latine, mixte ou autre."""
    has_arabic = bool(ARABIC.search(text))
    has_latin = bool(LATIN.search(text))
    if has_arabic and has_latin:
        return "mixte"
    if has_arabic:
        return "arabe"
    if has_latin:
        return "latine"
    return "autre"


# ---------- 2. Chargement de chaque corpus au format commun ----------

def load_tsac():
    """TSAC : label 1 = positif, 0 = négatif."""
    df = pd.concat(
        [pd.read_csv(RAW_DIR / "tsac_train.csv"), pd.read_csv(RAW_DIR / "tsac_test.csv")],
        ignore_index=True,
    )
    df = df.dropna(subset=["sentence"])
    return pd.DataFrame({
        "texte": df["sentence"],
        "label": df["label"].map({1: "positif", 0: "negatif"}),
        "source": "tsac",
    })


def load_tunizi():
    """TUNIZI : lignes 'label;texte', label 1 = positif, -1 = négatif."""
    rows = []
    with open(RAW_DIR / "tunizi.txt", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            raw_label, text = line.split(";", 1)
            # Corrige les étiquettes mal écrites comme '%1' ou '"1'
            raw_label = re.sub(r"[^0-9-]", "", raw_label)
            rows.append({"texte": text, "label": raw_label})
    df = pd.DataFrame(rows)
    df["label"] = df["label"].map({"1": "positif", "-1": "negatif"})
    df["source"] = "tunizi"
    return df


def load_allocine():
    """Allociné : avis en français, label 1 = positif, 0 = négatif (facultatif)."""
    path = RAW_DIR / "allocine.csv"
    if not path.exists():
        print("  (allocine.csv absent : corpus français ignoré)")
        return pd.DataFrame(columns=["texte", "label", "source"])
    df = pd.read_csv(path)
    return pd.DataFrame({
        "texte": df["review"],
        "label": df["label"].map({1: "positif", 0: "negatif"}),
        "source": "allocine",
    })


def separer(df):
    """Séparation 70 / 15 / 15, avec la même proportion de positifs partout."""
    train, rest = train_test_split(df, test_size=0.30, stratify=df["label"], random_state=SEED)
    val, test = train_test_split(rest, test_size=0.50, stratify=rest["label"], random_state=SEED)
    df = df.copy()
    df.loc[train.index, "split"] = "train"
    df.loc[val.index, "split"] = "val"
    df.loc[test.index, "split"] = "test"
    return df


# ---------- 3. Fusion, nettoyage, séparation ----------

def main():
    df = pd.concat([load_tsac(), load_tunizi(), load_allocine()], ignore_index=True)
    print(f"Après fusion           : {len(df)} lignes")

    df = df.dropna(subset=["label"])  # étiquette inconnue -> ligne retirée
    df["texte"] = df["texte"].apply(clean_text)
    df = df[df["texte"] != ""]
    print(f"Sans textes vides      : {len(df)} lignes")

    # Clé de comparaison : le texte APRÈS prétraitement.
    # "Behi !!!" et "behi" deviennent la même clé : ce sont des doublons.
    # Sinon, l'un pourrait finir dans train et l'autre dans test (fuite de données).
    # emojis=False : la clé de dédoublonnage reste celle des sprints précédents,
    # pour que le jeu de test ne change pas quand le prétraitement évolue.
    df["cle"] = df["texte"].apply(lambda t: preprocess(t, emojis=False))
    df = df[df["cle"] != ""]  # commentaires d'emojis ou de ponctuation seuls
    print(f"Sans textes sans mots  : {len(df)} lignes")

    # Même texte avec deux étiquettes différentes : on ne sait pas laquelle croire
    nb_labels = df.groupby("cle")["label"].transform("nunique")
    conflicts = df[nb_labels > 1]["cle"].nunique()
    df = df[nb_labels == 1]
    print(f"Textes contradictoires : {conflicts} retirés")

    df = df.drop_duplicates(subset=["cle"])
    print(f"Sans doublons          : {len(df)} lignes")

    df["ecriture"] = df["texte"].apply(detect_script)

    # La darija et le français sont séparés CHACUN de leur côté :
    # les commentaires en darija tombent ainsi exactement dans les mêmes
    # parties (train / val / test) qu'avant l'ajout du français, et tous
    # les scores restent comparables avec les sprints précédents.
    francais = df["source"] == "allocine"
    parties = [separer(df[~francais])]
    if francais.any():
        parties.append(separer(df[francais]))
    df = pd.concat(parties)

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    out = OUT_DIR / "dataset.csv"
    df[["texte", "label", "ecriture", "source", "split"]].to_csv(out, index=False, encoding="utf-8")

    print(f"\nFichier écrit : {out}")
    print("\nRépartition par split et label :")
    print(pd.crosstab(df["split"], df["label"], margins=True))
    print("\nRépartition par écriture :")
    print(df["ecriture"].value_counts())
    print("\nRépartition par source :")
    print(df["source"].value_counts())


if __name__ == "__main__":
    main()
