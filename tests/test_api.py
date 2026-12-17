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


def test_ponctuation_seule_refusee(client):
    response = client.post("/predict", json={"texte": "!!! ???"})
    assert response.status_code == 422


def test_emojis_seuls_analyses(client):
    response = client.post("/predict", json={"texte": "😍😍😍"})
    assert response.status_code == 200
    assert response.json()["sentiment"] == "positif"


def test_champ_manquant_refuse(client):
    response = client.post("/predict", json={"message": "behi"})
    assert response.status_code == 422


# ---------- /predict/batch : analyser un fichier CSV ----------

def envoyer_csv(client, contenu, nom="avis.csv"):
    """Envoie un texte CSV à l'API comme si c'était un fichier."""
    fichier = {"fichier": (nom, contenu.encode("utf-8"), "text/csv")}
    return client.post("/predict/batch", files=fichier)


def test_batch_ok(client):
    csv = "texte\nbravo behi barcha\nmsat barcha khayeb\n"
    response = envoyer_csv(client, csv)
    assert response.status_code == 200
    data = response.json()
    assert data["nb_commentaires"] == 2
    assert len(data["resultats"]) == 2
    assert data["resultats"][0]["sentiment"] == "positif"
    assert data["resultats"][1]["sentiment"] == "negatif"


def test_batch_resume(client):
    csv = "texte\nbravo behi barcha\nbravo 3ajbni\nmsat barcha khayeb\n"
    data = envoyer_csv(client, csv).json()
    assert data["resume"] == {"positif": 2, "negatif": 1}


def test_batch_autres_colonnes_acceptees(client):
    csv = "date,texte,auteur\n2026-12-01,bravo behi barcha,salma\n"
    response = envoyer_csv(client, csv)
    assert response.status_code == 200
    assert response.json()["nb_commentaires"] == 1


def test_batch_lignes_sans_mots_ignorees(client):
    csv = "texte\nbravo behi barcha\n!!! ???\n"
    data = envoyer_csv(client, csv).json()
    assert data["nb_commentaires"] == 1
    assert data["ignores"] == 1


def test_batch_colonne_texte_manquante(client):
    response = envoyer_csv(client, "commentaire\nbehi barcha\n")
    assert response.status_code == 400


def test_batch_fichier_pas_csv(client):
    response = envoyer_csv(client, "behi barcha", nom="avis.txt")
    assert response.status_code == 400


def test_batch_virgules_dans_les_commentaires(client):
    csv = "texte\nLivraison en retard, très déçue\nbravo, behi barcha\n"
    data = envoyer_csv(client, csv).json()
    assert data["nb_commentaires"] == 2
    assert data["resultats"][0]["texte"] == "Livraison en retard, très déçue"


def test_batch_point_virgule_excel(client):
    csv = "date;texte\n2026-12-01;bravo behi barcha\n"
    response = envoyer_csv(client, csv)
    assert response.status_code == 200
    assert response.json()["nb_commentaires"] == 1


def test_batch_bom_excel(client):
    csv = "\ufefftexte\nbravo behi barcha\n"
    response = envoyer_csv(client, csv)
    assert response.status_code == 200
    assert response.json()["nb_commentaires"] == 1


# ---------- CORS : le tableau de bord peut appeler l'API ----------

def test_cors_tableau_de_bord_autorise(client):
    response = client.options(
        "/predict",
        headers={"Origin": "http://localhost:5173", "Access-Control-Request-Method": "POST"},
    )
    assert response.headers.get("access-control-allow-origin") == "http://localhost:5173"


def test_cors_autre_site_refuse(client):
    response = client.options(
        "/predict",
        headers={"Origin": "https://site-inconnu.com", "Access-Control-Request-Method": "POST"},
    )
    assert "access-control-allow-origin" not in response.headers


# ---------- Base de données : historique, statistiques, corrections ----------

def test_predict_renvoie_un_id(client):
    data = client.post("/predict", json={"texte": "bravo behi barcha"}).json()
    assert isinstance(data["id"], int)


def test_historique_contient_la_derniere_analyse(client):
    texte = "historique 3ajbni barcha"
    analyse_id = client.post("/predict", json={"texte": texte}).json()["id"]
    historique = client.get("/historique").json()
    assert historique[0]["id"] == analyse_id
    assert historique[0]["texte"] == texte
    assert historique[0]["source"] == "texte"


def test_batch_enregistre_chaque_ligne(client):
    avant = client.get("/statistiques").json()["total"]
    envoyer_csv(client, "texte\nbravo behi barcha\nmsat barcha\n")
    apres = client.get("/statistiques").json()["total"]
    assert apres == avant + 2


def test_statistiques_par_jour(client):
    client.post("/predict", json={"texte": "bravo behi barcha"})
    stats = client.get("/statistiques").json()
    assert stats["total"] >= 1
    jour = stats["par_jour"][-1]
    assert set(jour) == {"date", "positif", "negatif"}


def test_correction(client):
    analyse_id = client.post("/predict", json={"texte": "موش خايب"}).json()["id"]
    response = client.post(f"/analyses/{analyse_id}/correction",
                           json={"sentiment_correct": "positif"})
    assert response.status_code == 201
    historique = client.get("/historique").json()
    ligne = next(a for a in historique if a["id"] == analyse_id)
    assert ligne["correction"] == "positif"


def test_correction_analyse_inconnue(client):
    response = client.post("/analyses/999999/correction", json={"sentiment_correct": "positif"})
    assert response.status_code == 404


def test_correction_sentiment_invalide(client):
    analyse_id = client.post("/predict", json={"texte": "behi"}).json()["id"]
    response = client.post(f"/analyses/{analyse_id}/correction",
                           json={"sentiment_correct": "super"})
    assert response.status_code == 422


def test_predict_renvoie_une_explication(client):
    data = client.post("/predict", json={"texte": "msat w ghali"}).json()
    mots = [m["mot"] for m in data["explication"]]
    assert "msat" in mots
