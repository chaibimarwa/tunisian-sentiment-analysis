"""Tests de l'explicabilité : les explications doivent être fidèles au modèle."""
import joblib
import pytest

from api import MODEL_PATH
from explication import expliquer
from preprocessing import preprocess

pytestmark = pytest.mark.skipif(not MODEL_PATH.exists(), reason="modèle non entraîné")


@pytest.fixture(scope="module")
def model():
    return joblib.load(MODEL_PATH)


def score_sans_constante(model, texte_propre):
    """Le score du modèle, orienté vers « positif », sans la constante."""
    signe = 1 if model.classes_[1] == "positif" else -1
    constante = model.named_steps["clf"].intercept_[0]
    return signe * (model.decision_function([texte_propre])[0] - constante)


@pytest.mark.parametrize("texte", [
    "3ajbni barcha el makla",
    "msat w ghali",
    "موش خايب",
    "el service behi barcha behi",
])
def test_somme_des_poids_egale_au_score(model, texte):
    propre = preprocess(texte)
    explication = expliquer(model, propre, nb_mots=100)
    somme = sum(m["poids"] for m in explication)
    assert somme == pytest.approx(score_sans_constante(model, propre), abs=0.05)


def test_mot_positif(model):
    explication = expliquer(model, preprocess("bravo"))
    assert explication[0]["mot"] == "bravo"
    assert explication[0]["poids"] > 0


def test_mot_negatif(model):
    explication = expliquer(model, preprocess("msat"))
    assert explication[0]["poids"] < 0


def test_trie_par_importance(model):
    poids = [abs(m["poids"]) for m in expliquer(model, preprocess("3ajbni barcha el makla"))]
    assert poids == sorted(poids, reverse=True)


def test_nombre_de_mots_limite(model):
    texte = preprocess("bravo behi barcha 3ajbni yesser merci el service tayara")
    assert len(expliquer(model, texte, nb_mots=3)) <= 3
