"""
Analyse par aspect : de quoi parle un avis, et quel est le sentiment pour chaque thème ?

Exemple : « el makla behya ama soum ghali barcha »
  -> qualité : positif, prix : négatif

Méthode (pas de données annotées par thème en darija, donc pas d'entraînement) :
  1. découper l'avis en morceaux (ponctuation et mots de contraste : mais, ama, لكن…) ;
  2. dans chaque morceau, chercher les mots-clés de chaque thème (lexique ci-dessous) ;
  3. le sentiment de ce morceau : d'abord un petit lexique d'opinion propre
     aux avis clients (« ghali », « retard », « pas cher »…), sinon le modèle
     de sentiment déjà entraîné.
Le lexique est lisible et modifiable : c'est un choix volontaire d'explicabilité.
"""
import re

from preprocessing import preprocess

# ------------------------------------------------------------------
# Lexique. Les mots sont écrits APRÈS normalisation (minuscules, sans
# accents, « sh » -> « ch », ة -> ه, أ/إ/آ -> ا, ى -> ي).
# Un mot terminé par « * » est un début de mot : « livr* » trouve
# livraison, livreur, livre. Sans « * », le mot doit être exact.
# ------------------------------------------------------------------
THEMES = {
    "prix": [
        # français
        "prix", "cher", "chere", "chers", "cheres", "tarif*", "cout", "coute",
        "couteux", "abordable", "promo*", "dinar*", "dt", "argent", "remboursement",
        # arabizi
        "soum", "swem", "s3ar", "as3ar", "ghali", "ghalia", "ghalya", "rkhis*",
        "flous", "fflous",
        # arabe
        "سوم", "اسوام", "سعر", "اسعار", "غالي", "غاليه", "رخيص*", "فلوس", "دينار*", "ثمن",
    ],
    "livraison": [
        "livr*", "colis", "commande*", "expedi*", "recu", "recue", "emballage",
        "tawsil", "coli", "wselni", "wsolt", "wsoltni", "jebouli", "jabouli", "komand*",
        "توصيل", "كوليه", "كولي", "كوموند*", "طلبيه", "وصلني", "الليفرور",
    ],
    "service": [
        "service", "accueil", "accueillant*", "personnel", "serveur*", "serveuse*",
        "vendeu*", "staff", "equipe", "agent*", "poli", "polie", "impoli*", "aimable",
        "sympa*", "gentil*", "desagreable", "conseill*", "reponse", "repondu",
        "khedma", "m3amla", "mo3amla", "ta3amol", "3amla", "jaweb", "jewbouni",
        "خدمه", "معامله", "تعامل", "استقبال", "الموظف*", "العمال", "السرفور",
    ],
    "qualite": [
        "qualite", "produit*", "gout", "nourriture", "plat*", "repas", "frais",
        "fraiche", "delicieu*", "savoureu*", "cuisine", "defectueu*", "casse",
        "cassee", "abime*", "fade", "pizza*", "sandwich*",
        "jawda", "ma9la", "makla", "mekla", "bnin", "bnina", "bnine", "tbikh",
        "jdid", "tay7a",
        "جوده", "ماكله", "بنين", "بنينه", "منتوج", "منتج", "طعم", "ذوق", "طبيخ",
    ],
    "attente": [
        "attente", "attendre", "attendu", "attend", "retard*", "lent", "lente",
        "lenteur", "delai*", "rapide*", "vite", "minutes", "heure*",
        "stana", "stanit", "stanina", "tsanna", "tsanit", "tawwel", "tawel",
        "fisa3", "b3ed",
        "استنيت", "نستنى", "تاخر", "تاخير", "بطء", "بطيء", "فيسع", "ساعه",
    ],
    "proprete": [
        "propre*", "sale", "sales", "salete", "hygiene", "odeur*", "toilette*",
        "ndhif*", "nadhafa", "mwasekh*", "wesekh*", "msa5*", "ri7a",
        "نظيف*", "نظافه", "موسخ", "وسخ", "ريحه",
    ],
}

NOMS = {
    "prix": "Prix",
    "livraison": "Livraison",
    "service": "Service client",
    "qualite": "Qualité du produit",
    "attente": "Attente / délais",
    "proprete": "Propreté",
}

# Petits mots arabes collés au début d'un mot (و = et, ب = avec, ال = le…)
PREFIXES_ARABES = ("وال", "بال", "فال", "لل", "ال", "و", "ف", "ب", "ل")

# Découpage : ponctuation, retours à la ligne et mots de contraste
SEPARATEURS = re.compile(
    r"[.!?;\n،؛؟]+|\b(?:mais|cependant|par contre|pourtant|ama|amma|ema|lakin|lken|lkn)\b|لكن|اما",
    flags=re.IGNORECASE,
)


# ------------------------------------------------------------------
# Lexique d'opinion propre aux avis clients. Le modèle de sentiment a
# appris sur des commentaires d'émissions TV : il ne sait pas que
# « ghali » (cher) ou « stanit » (j'ai attendu) sont négatifs pour un
# achat. Si un morceau contient l'un de ces mots, on lui fait confiance.
# ------------------------------------------------------------------
OPINIONS = {
    "negatif": [
        "cher", "chere", "chers", "cheres", "couteux", "ghali", "ghalia", "ghalya",
        "غالي", "غاليه",
        "retard*", "lent", "lente", "lenteur", "stana", "stanit", "stanina",
        "tsanna", "tsanit", "tawwel", "tawel", "استنيت", "تاخر", "تاخير", "بطء", "بطيء",
        "sale", "sales", "salete", "mwasekh*", "wesekh*", "msa5*", "موسخ*", "وسخ",
        "casse", "cassee", "abime*", "defectueu*", "fade", "impoli*", "desagreable",
        "khayeb", "khayba", "5ayeb", "5ayba", "خايب", "خايبه", "mauvais*", "nul", "nulle",
        "decu", "decue", "decevant*", "horrible", "catastroph*",
    ],
    "positif": [
        "abordable", "rkhis*", "رخيص*", "rapide*", "vite", "fisa3", "فيسع",
        "propre*", "ndhif*", "نظيف*", "frais", "fraiche", "delicieu*",
        "savoureu*", "aimable", "accueillant*", "poli", "polie", "gentil*", "sympa*",
        "correct", "correcte", "parfait*", "excellent*", "top", "behi", "behia",
        "behya", "bahi", "bnin", "bnina", "بنين", "بنينه", "ممتاز*", "باهي", "mriguel",
    ],
}
# Mots de négation : « pas cher », « mouch ghali » -> l'opinion s'inverse
NEGATIONS = {"pas", "jamais", "mouch", "moch", "mech", "mich", "machi", "mahouch",
             "mahich", "موش", "مش", "ماهوش", "ماهيش", "ما", "ni"}


def _opinion(mots):
    """Sentiment donné par le lexique d'opinion, ou None s'il ne trouve rien."""
    score = 0
    for i, mot in enumerate(mots):
        polarite = None
        for sens, liste in OPINIONS.items():
            if any(mot == m or (m.endswith("*") and mot.startswith(m[:-1])) for m in liste):
                polarite = 1 if sens == "positif" else -1
                break
        if polarite is None:
            continue
        precedents = mots[max(0, i - 2):i]  # « pas trop cher », « mouch ghali »
        if any(p in NEGATIONS for p in precedents):
            polarite = -polarite
        score += polarite
    if score == 0:
        return None
    return "positif" if score > 0 else "negatif"


def _preparer_lexique():
    exacts, debuts = {}, []
    for theme, mots in THEMES.items():
        for mot in mots:
            if mot.endswith("*"):
                debuts.append((mot[:-1], theme))
            else:
                exacts[mot] = theme
    return exacts, debuts


EXACTS, DEBUTS = _preparer_lexique()


def _formes(mot):
    """Le mot tel quel, et sans ses petits préfixes arabes éventuels."""
    formes = [mot]
    for p in PREFIXES_ARABES:
        if mot.startswith(p) and len(mot) - len(p) >= 2:
            formes.append(mot[len(p):])
    return formes


def detecter_themes(texte_propre):
    """Thèmes d'un texte déjà prétraité -> {theme: [mots trouvés]}."""
    trouves = {}
    for mot in texte_propre.split():
        for forme in _formes(mot):
            theme = EXACTS.get(forme)
            if theme is None:
                theme = next((t for debut, t in DEBUTS if forme.startswith(debut)), None)
            if theme:
                trouves.setdefault(theme, [])
                if mot not in trouves[theme]:
                    trouves[theme].append(mot)
                break
    return trouves


def decouper(texte):
    """Découpe un avis brut en morceaux (avant le prétraitement, qui enlève la ponctuation)."""
    return [m.strip() for m in SEPARATEURS.split(texte) if m and m.strip()]


def analyser_aspects(model, texte):
    """
    Pour chaque thème trouvé : le sentiment du morceau d'avis qui en parle.
    Retourne une liste triée par confiance :
      [{"theme", "nom", "sentiment", "confiance", "mots", "extrait", "source"}]
    Si un thème apparaît dans plusieurs morceaux, on garde le plus sûr.
    """
    classes = list(model.classes_)
    resultats = {}
    for morceau in decouper(texte):
        propre = preprocess(morceau)
        if not propre:
            continue
        themes = detecter_themes(propre)
        if not themes:
            continue
        # 1) le lexique d'opinion, s'il a quelque chose à dire ;
        # 2) sinon, le modèle de sentiment entraîné.
        sentiment = _opinion(propre.split())
        if sentiment is not None:
            confiance, source = 0.9, "lexique"
        else:
            probas = model.predict_proba([propre])[0]
            meilleure = probas.argmax()
            sentiment, confiance, source = classes[meilleure], float(probas[meilleure]), "modele"
        for theme, mots in themes.items():
            ancien = resultats.get(theme)
            if ancien is None or confiance > ancien["confiance"]:
                resultats[theme] = {
                    "theme": theme,
                    "nom": NOMS[theme],
                    "sentiment": sentiment,
                    "confiance": round(confiance, 3),
                    "mots": mots,
                    "extrait": morceau,
                    "source": source,
                }
    return sorted(resultats.values(), key=lambda r: -r["confiance"])
