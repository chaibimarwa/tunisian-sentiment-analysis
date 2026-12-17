"""
Tests unitaires du module de prétraitement.

Chaque test vérifie UNE règle sur un exemple dont on connaît la bonne réponse.
Lancer :  pytest -v
"""
import pytest

from preprocessing import normalize_arabic, normalize_latin, preprocess


# ---------- Règles sur l'écriture latine ----------

def test_minuscules():
    assert preprocess("BEHI Barcha") == "behi barcha"


def test_accents_francais_retires():
    assert preprocess("très déçue") == "tres decue"


def test_sh_devient_ch():
    assert normalize_latin("barsha") == "barcha"


def test_lettres_repetees_reduites():
    assert preprocess("behiiiiii") == "behi"


def test_deux_lettres_identiques_conservees():
    # "mella" a deux 'l' : la règle ne touche qu'à 3 répétitions ou plus
    assert preprocess("mella") == "mella"


def test_chiffres_arabizi_conserves():
    # 3, 7, 9 sont des lettres en arabizi : ils ne doivent pas disparaître
    assert preprocess("3ajbni 7lou 9alb") == "3ajbni 7lou 9alb"


# ---------- Règles sur l'écriture arabe ----------

def test_formes_alif_unifiees():
    assert normalize_arabic("أإآ") == "ااا"


def test_ta_marbuta_devient_ha():
    assert normalize_arabic("ممتازة") == "ممتازه"


def test_diacritiques_retires():
    assert normalize_arabic("الخِدْمَة") == "الخدمه"


def test_repetitions_arabes_reduites():
    assert preprocess("جدااااا") == "جدا"


def test_ponctuation_arabe_retiree():
    assert preprocess("برافو؟") == "برافو"


# ---------- Nettoyage général ----------

def test_liens_retires():
    assert preprocess("behi https://t.co/abc") == "behi"


def test_mentions_retirees():
    assert preprocess("merci @salma") == "merci"


def test_ponctuation_et_emojis_retires():
    assert preprocess("merci !!! 😍") == "merci"


def test_espaces_multiples():
    assert preprocess("  behi    barcha  ") == "behi barcha"


# ---------- Cas limites ----------

@pytest.mark.parametrize("valeur", ["", "   ", "😍😍", "!!!"])
def test_textes_sans_contenu_donnent_chaine_vide(valeur):
    assert preprocess(valeur) == ""


def test_valeur_non_texte_ne_plante_pas():
    # Une cellule vide de pandas (NaN) ou un nombre ne doit pas faire planter
    assert preprocess(123) == "123"
