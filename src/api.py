"""
API REST de prédiction du sentiment.

Lancer :  uvicorn api:app --reload --app-dir src
Documentation interactive : http://127.0.0.1:8000/docs
"""
import io
import os
from contextlib import asynccontextmanager
from pathlib import Path

import joblib
import pandas as pd
from fastapi import FastAPI, File, HTTPException, UploadFile
from pydantic import BaseModel, Field

from prepare_data import detect_script
from preprocessing import preprocess

MODEL_PATH = Path(os.getenv("MODEL_PATH", "models/baseline.joblib"))

# Le modèle est chargé UNE fois au démarrage, puis gardé en mémoire
ml = {}


@asynccontextmanager
async def lifespan(app: FastAPI):
    if not MODEL_PATH.exists():
        raise RuntimeError(
            f"Modèle introuvable : {MODEL_PATH}. Lance d'abord : python src/train_baseline.py"
        )
    ml["model"] = joblib.load(MODEL_PATH)
    yield
    ml.clear()


app = FastAPI(
    title="Analyse de sentiments – darija tunisienne et français",
    description="Classe un commentaire en positif ou négatif (arabe, arabizi ou français).",
    version="0.1.0",
    lifespan=lifespan,
)


# ---------- Formats des requêtes et des réponses ----------

class Commentaire(BaseModel):
    texte: str = Field(..., min_length=1, max_length=2000,
                       examples=["el service behi barcha, merci"])


class Prediction(BaseModel):
    texte: str
    sentiment: str        # "positif" ou "negatif"
    confiance: float      # probabilité de la classe prédite, entre 0.5 et 1
    ecriture: str         # "arabe", "latine", "mixte" ou "autre"


# ---------- Routes ----------

@app.get("/health")
def health():
    """Vérifie que l'API tourne et que le modèle est chargé."""
    return {"statut": "ok", "modele": MODEL_PATH.name}


@app.post("/predict", response_model=Prediction)
def predict(commentaire: Commentaire):
    """Prédit le sentiment d'un commentaire."""
    texte_propre = preprocess(commentaire.texte)
    if not texte_propre:
        raise HTTPException(
            status_code=422,
            detail="Le commentaire ne contient aucun mot exploitable (seulement des emojis ou de la ponctuation).",
        )
    model = ml["model"]
    probas = model.predict_proba([texte_propre])[0]
    best = probas.argmax()
    return Prediction(
        texte=commentaire.texte,
        sentiment=str(model.classes_[best]),
        confiance=round(float(probas[best]), 3),
        ecriture=detect_script(commentaire.texte),
    )


class ResultatFichier(BaseModel):
    nb_commentaires: int      # commentaires analysés
    ignores: int              # lignes vides ou sans mots (emojis seuls...)
    resume: dict[str, int]    # {"positif": ..., "negatif": ...}
    resultats: list[Prediction]


@app.post("/predict/batch", response_model=ResultatFichier)
async def predict_batch(fichier: UploadFile = File(...)):
    """Prédit le sentiment de chaque ligne d'un fichier CSV (colonne 'texte')."""

    # 1. Refuser les fichiers qui ne sont pas des CSV
    if not fichier.filename or not fichier.filename.lower().endswith(".csv"):
        raise HTTPException(status_code=400, detail="Le fichier doit être un CSV.")

    # 2. Lire le fichier (5 Mo maximum)
    contenu = await fichier.read()
    if len(contenu) > 5 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="Fichier trop volumineux (5 Mo maximum).")
    try:
        df = pd.read_csv(io.BytesIO(contenu))
    except Exception:
        raise HTTPException(status_code=400, detail="Impossible de lire le fichier CSV.")

    # 3. Vérifier que la colonne "texte" existe
    if "texte" not in df.columns:
        raise HTTPException(status_code=400, detail="Le fichier doit contenir une colonne 'texte'.")

    # 4. Prétraiter, puis écarter les lignes vides ou sans mots
    textes = df["texte"].dropna().astype(str)
    propres = textes.apply(preprocess)
    garde = propres != ""
    ignores = len(df) - int(garde.sum())
    textes, propres = textes[garde], propres[garde]

    # 5. Prédire toutes les lignes d'un coup (bien plus rapide qu'une boucle)
    model = ml["model"]
    probas = model.predict_proba(propres.tolist()) if len(propres) else []

    # 6. Construire une Prediction par ligne
    resultats = []
    for texte, p in zip(textes, probas):
        best = p.argmax()
        resultats.append(Prediction(
            texte=texte,
            sentiment=str(model.classes_[best]),
            confiance=round(float(p[best]), 3),
            ecriture=detect_script(texte),
        ))

    # 7. Résumer
    resume = {
        "positif": sum(1 for r in resultats if r.sentiment == "positif"),
        "negatif": sum(1 for r in resultats if r.sentiment == "negatif"),
    }
    return ResultatFichier(
        nb_commentaires=len(resultats),
        ignores=ignores,
        resume=resume,
        resultats=resultats,
    )
