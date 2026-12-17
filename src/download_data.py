"""
Télécharge les corpus TSAC, TUNIZI et Allociné dans data/raw/.
Ce script permet à n'importe qui de récupérer les données
sans qu'on les mette sur GitHub.
"""
from pathlib import Path

import pandas as pd
import requests
from datasets import load_dataset

# Dossier où on range les données brutes (ignoré par Git)
RAW_DIR = Path("data/raw")
RAW_DIR.mkdir(parents=True, exist_ok=True)


def download_tsac():
    """TSAC : commentaires en darija, écriture arabe (Hugging Face)."""
    print("Téléchargement de TSAC...")
    dataset = load_dataset("tunis-ai/tsac")
    for split_name, split in dataset.items():
        df = split.to_pandas()
        path = RAW_DIR / f"tsac_{split_name}.csv"
        df.to_csv(path, index=False, encoding="utf-8")
        print(f"  {split_name} : {len(df)} lignes -> {path}")
        print(f"  colonnes : {list(df.columns)}")


def download_tunizi():
    """TUNIZI : commentaires en arabizi (fichier texte sur GitHub)."""
    print("Téléchargement de TUNIZI...")
    url = (
        "https://raw.githubusercontent.com/chaymafourati/"
        "TUNIZI-Sentiment-Analysis-Tunisian-Arabizi-Dataset/master/TUNIZI-Dataset.txt"
    )
    response = requests.get(url, timeout=60)
    response.raise_for_status()  # arrête le script si le téléchargement échoue
    path = RAW_DIR / "tunizi.txt"
    path.write_text(response.text, encoding="utf-8")
    lines = response.text.splitlines()
    print(f"  {len(lines)} lignes -> {path}")
    print("  aperçu des 3 premières lignes :")
    for line in lines[:3]:
        print("   ", line)


def download_allocine(nb_par_classe=3000, max_mots=40):
    """
    Allociné : avis en français (licence MIT), positif ou négatif.
    Le corpus complet compte 200 000 critiques de films, souvent longues.
    On garde un échantillon équilibré d'avis COURTS, plus proches des
    commentaires clients, pour ne pas noyer les 17 000 commentaires en darija.
    """
    print("Téléchargement d'Allociné...")
    df = load_dataset("tblard/allocine", split="train").to_pandas()
    df = df[df["review"].str.split().str.len() <= max_mots]
    echantillon = pd.concat([
        groupe.sample(n=min(nb_par_classe, len(groupe)), random_state=42)
        for _, groupe in df.groupby("label")
    ])
    path = RAW_DIR / "allocine.csv"
    echantillon[["review", "label"]].to_csv(path, index=False, encoding="utf-8")
    print(f"  {len(echantillon)} avis courts (sur {len(df)} de {max_mots} mots ou moins) -> {path}")


if __name__ == "__main__":
    download_tsac()
    download_tunizi()
    download_allocine()
    print("Terminé.")
