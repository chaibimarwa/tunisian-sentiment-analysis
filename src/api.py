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
from typing import Literal

from fastapi import Depends, FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from database import Analyse, AspectAnalyse, Correction, creer_tables, get_session
from explication import expliquer
from prepare_data import detect_script
from preprocessing import preprocess
from themes import NOMS, analyser_aspects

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
    creer_tables()
    yield
    ml.clear()


app = FastAPI(
    title="Analyse de sentiments – darija tunisienne et français",
    description="Classe un commentaire en positif ou négatif (arabe, arabizi ou français).",
    version="0.3.0",
    lifespan=lifespan,
)

# Autoriser le tableau de bord (une autre adresse) à appeler l'API depuis le navigateur
CORS_ORIGINS = os.getenv("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173")
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS.split(","),
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)


# ---------- Formats des requêtes et des réponses ----------

class Commentaire(BaseModel):
    texte: str = Field(..., min_length=1, max_length=2000,
                       examples=["el service behi barcha, merci"])


class MotExplication(BaseModel):
    mot: str
    poids: float  # > 0 : pousse vers « positif » ; < 0 : vers « négatif »


class Aspect(BaseModel):
    theme: str            # "prix", "livraison", "service", "qualite", "attente", "proprete"
    nom: str              # nom lisible : "Prix", "Service client"...
    sentiment: str        # sentiment de la partie de l'avis qui parle de ce thème
    confiance: float | None = None
    mots: list[str] = []  # mots qui ont fait reconnaître le thème
    extrait: str | None = None  # la partie de l'avis concernée
    source: str | None = None   # "lexique" ou "modele" : qui a décidé du sentiment


class Prediction(BaseModel):
    id: int | None = None  # numéro de l'analyse dans la base
    texte: str
    sentiment: str        # "positif" ou "negatif"
    confiance: float      # probabilité de la classe prédite, entre 0.5 et 1
    ecriture: str         # "arabe", "latine", "mixte" ou "autre"
    explication: list[MotExplication] | None = None  # mots qui ont le plus pesé
    aspects: list[Aspect] = []  # thèmes abordés (prix, livraison...) et leur sentiment


# ---------- Routes ----------

@app.get("/health")
def health():
    """Vérifie que l'API tourne et que le modèle est chargé."""
    return {"statut": "ok", "modele": MODEL_PATH.name}


@app.post("/predict", response_model=Prediction)
def predict(commentaire: Commentaire, session: Session = Depends(get_session)):
    """Prédit le sentiment d'un commentaire."""
    texte_propre = preprocess(commentaire.texte)
    if not texte_propre:
        raise HTTPException(
            status_code=422,
            detail="Le commentaire ne contient aucun mot exploitable (seulement de la ponctuation ou des symboles).",
        )
    model = ml["model"]
    probas = model.predict_proba([texte_propre])[0]
    best = probas.argmax()
    prediction = Prediction(
        texte=commentaire.texte,
        sentiment=str(model.classes_[best]),
        confiance=round(float(probas[best]), 3),
        ecriture=detect_script(commentaire.texte),
        explication=expliquer(model, texte_propre),
        aspects=analyser_aspects(model, commentaire.texte),
    )
    analyse = enregistrer(session, prediction, source="texte")
    session.commit()
    prediction.id = analyse.id
    return prediction


def enregistrer(session, prediction, source):
    """Ajoute une analyse à la base (le commit est fait par l'appelant)."""
    analyse = Analyse(
        texte=prediction.texte,
        sentiment=prediction.sentiment,
        confiance=prediction.confiance,
        ecriture=prediction.ecriture,
        modele=MODEL_PATH.name,
        source=source,
    )
    session.add(analyse)
    for aspect in prediction.aspects:
        analyse.aspects.append(AspectAnalyse(theme=aspect.theme, sentiment=aspect.sentiment))
    session.flush()  # attribue un id sans terminer la transaction
    return analyse


def lire_csv(contenu: bytes) -> pd.DataFrame:
    """
    Lit un CSV envoyé par l'utilisateur, en gérant les cas fréquents :
    - un fichier d'une seule colonne "texte" dont les commentaires contiennent des virgules ;
    - un séparateur point-virgule (Excel en français) ;
    - le caractère invisible (BOM) qu'Excel ajoute au début des fichiers UTF-8.
    """
    try:
        texte = contenu.decode("utf-8-sig")  # "-sig" retire le BOM s'il existe
    except UnicodeDecodeError:
        raise HTTPException(status_code=400, detail="Le fichier doit être encodé en UTF-8.")

    lignes = texte.splitlines()
    # Une seule colonne "texte" : chaque ligne est un commentaire, virgules comprises
    if lignes and lignes[0].strip().strip('"').lower() == "texte":
        return pd.DataFrame({"texte": lignes[1:]})

    # Plusieurs colonnes : on essaie la virgule, puis le point-virgule
    for separateur in [",", ";"]:
        try:
            df = pd.read_csv(io.StringIO(texte), sep=separateur)
        except Exception:
            continue
        if "texte" in df.columns:
            return df
    raise HTTPException(
        status_code=400,
        detail="Le fichier doit être un CSV avec une colonne 'texte'.",
    )


class ResumeTheme(BaseModel):
    theme: str
    nom: str
    positif: int              # avis qui parlent de ce thème en bien
    negatif: int              # avis qui en parlent en mal
    part_des_negatifs: float  # part des avis négatifs qui citent ce thème (0 à 1)


def resumer_themes(predictions):
    """
    Pour chaque thème : combien d'avis en parlent en bien ou en mal, et quelle part
    des avis négatifs le citent (« 62 % des avis négatifs parlent de la livraison »).
    """
    nb_negatifs = sum(1 for p in predictions if p.sentiment == "negatif")
    resume = {}
    for p in predictions:
        for a in p.aspects:
            r = resume.setdefault(a.theme, {"theme": a.theme, "nom": NOMS[a.theme],
                                            "positif": 0, "negatif": 0, "cites_par_negatifs": 0})
            r[a.sentiment] += 1
            if p.sentiment == "negatif":
                r["cites_par_negatifs"] += 1
    themes = [
        ResumeTheme(theme=r["theme"], nom=r["nom"], positif=r["positif"], negatif=r["negatif"],
                    part_des_negatifs=round(r["cites_par_negatifs"] / nb_negatifs, 3) if nb_negatifs else 0.0)
        for r in resume.values()
    ]
    return sorted(themes, key=lambda t: (-t.negatif, -t.positif))


class ResultatFichier(BaseModel):
    nb_commentaires: int      # commentaires analysés
    ignores: int              # lignes vides ou sans mots (ponctuation seule...)
    resume: dict[str, int]    # {"positif": ..., "negatif": ...}
    themes: list[ResumeTheme] = []  # thèmes les plus critiqués en premier
    resultats: list[Prediction]


@app.post("/predict/batch", response_model=ResultatFichier)
async def predict_batch(fichier: UploadFile = File(...), session: Session = Depends(get_session)):
    """Prédit le sentiment de chaque ligne d'un fichier CSV (colonne 'texte')."""

    # 1. Refuser les fichiers qui ne sont pas des CSV
    if not fichier.filename or not fichier.filename.lower().endswith(".csv"):
        raise HTTPException(status_code=400, detail="Le fichier doit être un CSV.")

    # 2. Lire le fichier (5 Mo maximum)
    contenu = await fichier.read()
    if len(contenu) > 5 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="Fichier trop volumineux (5 Mo maximum).")
    df = lire_csv(contenu)

    # 3. Prétraiter, puis écarter les lignes vides ou sans mots
    textes = df["texte"].dropna().astype(str)
    propres = textes.apply(preprocess)
    garde = propres != ""
    ignores = len(df) - int(garde.sum())
    textes, propres = textes[garde], propres[garde]

    # 4. Prédire toutes les lignes d'un coup (bien plus rapide qu'une boucle)
    model = ml["model"]
    probas = model.predict_proba(propres.tolist()) if len(propres) else []

    # 5. Construire une Prediction par ligne
    resultats = []
    for texte, p in zip(textes, probas):
        best = p.argmax()
        prediction = Prediction(
            texte=texte,
            sentiment=str(model.classes_[best]),
            confiance=round(float(p[best]), 3),
            ecriture=detect_script(texte),
            aspects=analyser_aspects(model, texte),
        )
        prediction.id = enregistrer(session, prediction, source="fichier").id
        resultats.append(prediction)
    session.commit()  # une seule transaction pour tout le fichier

    # 6. Résumer
    resume = {
        "positif": sum(1 for r in resultats if r.sentiment == "positif"),
        "negatif": sum(1 for r in resultats if r.sentiment == "negatif"),
    }
    return ResultatFichier(
        nb_commentaires=len(resultats),
        ignores=ignores,
        resume=resume,
        themes=resumer_themes(resultats),
        resultats=resultats,
    )


# ---------- Historique, statistiques et corrections ----------

class AnalyseHistorique(Prediction):
    source: str
    cree_le: str
    correction: str | None = None  # sentiment corrigé par l'utilisateur, s'il y en a un


class DemandeCorrection(BaseModel):
    sentiment_correct: Literal["positif", "negatif"]


@app.get("/historique", response_model=list[AnalyseHistorique])
def historique(limite: int = 50, session: Session = Depends(get_session)):
    """Les dernières analyses, de la plus récente à la plus ancienne."""
    limite = max(1, min(limite, 500))
    analyses = session.scalars(
        select(Analyse).order_by(Analyse.id.desc()).limit(limite)
    ).all()
    return [
        AnalyseHistorique(
            id=a.id, texte=a.texte, sentiment=a.sentiment, confiance=a.confiance,
            ecriture=a.ecriture, source=a.source, cree_le=a.cree_le.isoformat(),
            correction=a.corrections[-1].sentiment_correct if a.corrections else None,
            aspects=[Aspect(theme=x.theme, nom=NOMS.get(x.theme, x.theme), sentiment=x.sentiment)
                     for x in a.aspects],
        )
        for a in analyses
    ]


@app.get("/statistiques")
def statistiques(session: Session = Depends(get_session)):
    """Analyses positives et négatives par jour, et bilan par thème (prix, livraison...)."""
    jour = func.date(Analyse.cree_le)
    lignes = session.execute(
        select(jour, Analyse.sentiment, func.count())
        .group_by(jour, Analyse.sentiment)
        .order_by(jour)
    ).all()
    par_jour = {}
    for date, sentiment, nombre in lignes:
        cle = str(date)
        par_jour.setdefault(cle, {"date": cle, "positif": 0, "negatif": 0})
        par_jour[cle][sentiment] = nombre
    total = session.scalar(select(func.count()).select_from(Analyse))
    nb_corrections = session.scalar(select(func.count()).select_from(Correction))

    # Thèmes de toutes les analyses enregistrées : combien en bien, combien en mal
    themes = {}
    for theme, sentiment, nombre in session.execute(
        select(AspectAnalyse.theme, AspectAnalyse.sentiment, func.count())
        .group_by(AspectAnalyse.theme, AspectAnalyse.sentiment)
    ).all():
        themes.setdefault(theme, {"theme": theme, "nom": NOMS.get(theme, theme),
                                  "positif": 0, "negatif": 0})
        themes[theme][sentiment] = nombre
    return {
        "total": total,
        "corrections": nb_corrections,
        "par_jour": list(par_jour.values()),
        "themes": sorted(themes.values(), key=lambda t: -t["negatif"]),
    }


@app.post("/analyses/{analyse_id}/correction", status_code=201)
def corriger(analyse_id: int, demande: DemandeCorrection, session: Session = Depends(get_session)):
    """L'utilisateur signale le bon sentiment pour une analyse."""
    analyse = session.get(Analyse, analyse_id)
    if analyse is None:
        raise HTTPException(status_code=404, detail="Analyse introuvable.")
    correction = Correction(analyse_id=analyse_id, sentiment_correct=demande.sentiment_correct)
    session.add(correction)
    session.commit()
    return {"id": correction.id, "analyse_id": analyse_id,
            "sentiment_correct": demande.sentiment_correct}
