"""
API REST de prédiction du sentiment.

Lancer :  uvicorn api:app --reload --app-dir src
Documentation interactive : http://127.0.0.1:8000/docs
"""
import os
from contextlib import asynccontextmanager
from pathlib import Path

import joblib
from fastapi import FastAPI, HTTPException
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
