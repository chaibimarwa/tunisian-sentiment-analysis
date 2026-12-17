"""
Tests de l'API.
Ils supposent que le modèle existe : python src/train_baseline.py
"""
import pytest
from fastapi.testclient import TestClient

from api import MODEL_PATH, app

pytestmark = pytest.mark.skipif(
    not MODEL_PATH.exists(), reason="modèle non entraîné (python src/train_baseline.py)"
)


@pytest.fixture(scope="module")
def client():
    # "with" déclenche le démarrage de l'API, donc le chargement du modèle
    with TestClient(app) as c:
        yield c


def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["statut"] == "ok"


def test_predict_positif(client):
    response = client.post("/predict", json={"texte": "bravo behi barcha 3ajbni"})
    assert response.status_code == 200
    data = response.json()
    assert data["sentiment"] == "positif"
    assert 0.5 <= data["confiance"] <= 1


def test_predict_negatif(client):
    response = client.post("/predict", json={"texte": "msat barcha, khayeb"})
    assert response.status_code == 200
    assert response.json()["sentiment"] == "negatif"


def test_predict_detecte_ecriture(client):
    response = client.post("/predict", json={"texte": "برافو عليك"})
    assert response.json()["ecriture"] == "arabe"


def test_texte_vide_refuse(client):
    response = client.post("/predict", json={"texte": ""})
    assert response.status_code == 422


def test_emojis_seuls_refuses(client):
    response = client.post("/predict", json={"texte": "😍😍😍"})
    assert response.status_code == 422


def test_champ_manquant_refuse(client):
    response = client.post("/predict", json={"message": "behi"})
    assert response.status_code == 422
