"""
Explicabilité : quels mots ont poussé le modèle vers « positif » ou « négatif » ?

La régression logistique calcule un score :
    score = somme( poids_appris[morceau] × valeur_tfidf[morceau] ) + constante
Si le score est positif, le commentaire est classé positif.

Chaque morceau de 2 à 5 caractères appartient à un mot. En additionnant
les contributions des morceaux de chaque mot, on obtient la contribution
de chaque mot au score. La somme des contributions des mots est exactement
égale au score (moins la constante) : l'explication est fidèle au modèle.
"""
from collections import Counter

from sklearn.feature_extraction.text import TfidfVectorizer

NOMS_AFFICHES = {"emojipositif": "emoji positif", "emojinegatif": "emoji négatif"}


def expliquer(model, texte_propre, nb_mots=6):
    """
    Renvoie les mots qui ont le plus pesé, du plus influent au moins influent :
    [{"mot": "3ajbni", "poids": 1.83}, {"mot": "msat", "poids": -2.1}, ...]
    poids > 0 : pousse vers « positif » ; poids < 0 : pousse vers « négatif ».
    """
    vectorizer = model.named_steps["tfidf"]
    clf = model.named_steps["clf"]
    if not isinstance(vectorizer, TfidfVectorizer):
        return []  # explication prévue pour un seul TF-IDF

    # Le signe du poids dépend de la classe que la régression appelle « 1 »
    signe = 1.0 if clf.classes_[1] == "positif" else -1.0
    coefs = clf.coef_[0] * signe
    index = vectorizer.vocabulary_

    vecteur = vectorizer.transform([texte_propre])
    contribution = {}  # morceau -> contribution au score
    for j, valeur in zip(vecteur.indices, vecteur.data):
        contribution[j] = valeur * coefs[j]

    # Un même morceau peut apparaître dans plusieurs mots : on partage
    # sa contribution selon le nombre de fois où il apparaît.
    analyseur = vectorizer.build_analyzer()
    occurrences = Counter(analyseur(texte_propre))

    par_mot = {}
    for mot in texte_propre.split():
        total = 0.0
        for morceau in analyseur(mot):
            j = index.get(morceau)
            if j is not None and j in contribution:
                total += contribution[j] / occurrences[morceau]
        par_mot[mot] = par_mot.get(mot, 0.0) + total

    classes = sorted(par_mot.items(), key=lambda kv: -abs(kv[1]))
    return [
        {"mot": NOMS_AFFICHES.get(mot, mot), "poids": round(float(poids), 3)}
        for mot, poids in classes[:nb_mots]
        if abs(poids) >= 0.01
    ]
