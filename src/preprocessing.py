"""
Prétraitement des commentaires avant l'entraînement des modèles.

But : que deux façons d'écrire la même chose deviennent le même texte.
Exemple : "BEHIIIII barsha !!!" et "behi barcha" -> "behi barcha"
"""
import re

# ---------- Arabe ----------

# Signes diacritiques (voyelles courtes) et tatweel (ـ, trait d'allongement)
ARABIC_DIACRITICS = re.compile(r"[\u064B-\u0652\u0640]")

# Variantes de lettres arabes ramenées à une seule forme
ARABIC_LETTERS = str.maketrans({
    "أ": "ا", "إ": "ا", "آ": "ا",  # formes d'alif
    "ى": "ي",                      # alif maqsura -> ya
    "ة": "ه",                      # ta marbuta -> ha
})

# ---------- Latin ----------

# Accents français retirés : "très" -> "tres", "déçue" -> "decue"
LATIN_ACCENTS = str.maketrans("àâäéèêëîïôöùûüç", "aaaeeeeiioouuuc")

URL = re.compile(r"https?://\S+|www\.\S+")
MENTION = re.compile(r"@\w+")
REPEATED = re.compile(r"(.)\1{2,}")  # un caractère répété 3 fois ou plus
# On garde les lettres (arabes et latines), les chiffres (3, 7, 9... sont
# des lettres en arabizi) et les espaces. Tout le reste devient un espace.
NOT_KEPT = re.compile(r"[^0-9a-z\u0600-\u06FF\s]")
ARABIC_PUNCT = re.compile(r"[\u060C\u061B\u061F]")  # ، ؛ ؟


def normalize_arabic(text):
    """Retire les diacritiques et unifie les variantes de lettres arabes."""
    text = ARABIC_DIACRITICS.sub("", text)
    return text.translate(ARABIC_LETTERS)


def normalize_latin(text):
    """Minuscules, sans accents, et 'sh' -> 'ch' (barsha -> barcha)."""
    text = text.lower().translate(LATIN_ACCENTS)
    return text.replace("sh", "ch")


def preprocess(text):
    """Applique tout le prétraitement, dans l'ordre."""
    text = str(text)
    text = URL.sub(" ", text)          # 1. liens
    text = MENTION.sub(" ", text)      # 2. mentions @nom
    text = normalize_latin(text)       # 3. minuscules, accents, sh -> ch
    text = normalize_arabic(text)      # 4. lettres arabes
    text = REPEATED.sub(r"\1", text)   # 5. "behiiii" -> "behi"
    text = ARABIC_PUNCT.sub(" ", text)
    text = NOT_KEPT.sub(" ", text)     # 6. ponctuation, emojis
    return re.sub(r"\s+", " ", text).strip()  # 7. espaces


if __name__ == "__main__":
    exemples = [
        "BEHIIIII barsha !!!",
        "el service behi barcha, merci 😍",
        "Livraison en retard, très déçue...",
        "3ajbni yesser @salma https://t.co/abc",
        "الخِدْمَة مُمْتَازَة جدااااا",
        "إن شاء الله، برافو؟",
    ]
    for e in exemples:
        print(f"{e!r:45} -> {preprocess(e)!r}")
