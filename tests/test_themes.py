"""
Tests de l'analyse par aspect (thèmes : prix, livraison, service...).
"""
import io

import joblib
import pytest
from fastapi.testclient import TestClient

from api import MODEL_PATH, app
from preprocessing import preprocess
from themes import analyser_aspects, decouper, detecter_themes


def themes_de(texte):
    return set(detecter_themes(preprocess(texte)))


# ---------- Détection des thèmes (sans modèle) ----------

def test_theme_francais():
    assert themes_de("La livraison était en retard") == {"livraison", "attente"}


def test_theme_arabizi():
    assert themes_de("soum ghali w el makla bnina") == {"prix", "qualite"}


def test_theme_arabe_avec_prefixe():
    # « والتوصيل » = « et la livraison » : le préfixe « وال » est retiré
    assert themes_de("الماكلة باهية والتوصيل فيسع") == {"qualite", "livraison", "attente"}


def test_aucun_theme():
    assert themes_de("merci beaucoup, à la prochaine") == set()


def test_mots_trouves_sont_rendus():
    assert detecter_themes(preprocess("le serveur est gentil"))["service"] == ["serveur", "gentil"]


def test_feminin_darija():
    # en darija, l'adjectif prend un « a » au féminin : mwasekh -> mwasekha
    assert themes_de("el blasa mwasekha") == {"proprete"}


def test_debut_de_mot_ne_trouve_pas_le_milieu():
    # « recommande » contient « commande » mais ne parle pas de livraison
    assert "livraison" not in themes_de("je recommande")


def test_decoupage_sur_contraste():
    assert decouper("el makla behya ama soum ghali") == ["el makla behya", "soum ghali"]


def test_decoupage_ponctuation():
    assert decouper("Bon goût. Trop cher !") == ["Bon goût", "Trop cher"]


# ---------- Sentiment par thème (avec le modèle) ----------

modele_requis = pytest.mark.skipif(
    not MODEL_PATH.exists(), reason="modèle non entraîné (python src/train_baseline.py)"
)


@pytest.fixture(scope="module")
def model():
    return joblib.load(MODEL_PATH)


def sentiments(model, texte):
    return {a["theme"]: a["sentiment"] for a in analyser_aspects(model, texte)}


@modele_requis
def test_avis_mixte(model):
    assert sentiments(model, "el makla behya ama soum ghali barcha") == {
        "qualite": "positif", "prix": "negatif"}


@modele_requis
def test_negation_inverse_opinion(model):
    assert sentiments(model, "soum mouch ghali")["prix"] == "positif"
    assert sentiments(model, "Pas cher du tout")["prix"] == "positif"


@modele_requis
def test_avis_sans_theme(model):
    assert analyser_aspects(model, "ya3tikom essa7a") == []


@modele_requis
def test_champs_rendus(model):
    aspect = analyser_aspects(model, "livraison en retard")[0]
    assert set(aspect) == {"theme", "nom", "sentiment", "confiance", "mots", "extrait", "source"}


# ---------- API ----------

@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


@modele_requis
def test_predict_rend_les_aspects(client):
    data = client.post("/predict", json={"texte": "الخدمة ممتازة لكن التوصيل تاخر"}).json()
    aspects = {a["theme"]: a["sentiment"] for a in data["aspects"]}
    assert aspects["service"] == "positif"
    assert aspects["livraison"] == "negatif"


@modele_requis
def test_batch_resume_par_theme(client):
    csv = "texte\nlivraison en retard, très déçue\nle livreur est en retard\nprix abordable\n"
    data = client.post("/predict/batch",
                       files={"fichier": ("avis.csv", io.BytesIO(csv.encode()), "text/csv")}).json()
    themes = {t["theme"]: t for t in data["themes"]}
    assert themes["livraison"]["negatif"] == 2
    assert themes["prix"]["positif"] == 1
    # le thème le plus critiqué est en premier
    assert data["themes"][0]["negatif"] >= data["themes"][-1]["negatif"]
    assert 0 <= themes["livraison"]["part_des_negatifs"] <= 1


@modele_requis
def test_statistiques_par_theme(client):
    client.post("/predict", json={"texte": "el blasa mwasekha"})
    themes = {t["theme"]: t for t in client.get("/statistiques").json()["themes"]}
    assert themes["proprete"]["negatif"] >= 1


@modele_requis
def test_historique_contient_les_aspects(client):
    id_ = client.post("/predict", json={"texte": "soum ghali barcha"}).json()["id"]
    analyse = next(a for a in client.get("/historique").json() if a["id"] == id_)
    assert analyse["aspects"][0]["theme"] == "prix"
