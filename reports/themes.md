# Analyse par aspect : évaluation

Jeu d'évaluation : 60 avis écrits et annotés à la main (darija en arabizi et en arabe, français, mélanges).

## 1. Détection des thèmes

| Thème | Précision | Rappel | F1 | Annotés |
|---|---|---|---|---|
| Prix | 1.00 | 1.00 | 1.00 | 13 |
| Livraison | 1.00 | 1.00 | 1.00 | 14 |
| Service client | 0.88 | 1.00 | 0.94 | 15 |
| Qualité du produit | 1.00 | 1.00 | 1.00 | 21 |
| Attente / délais | 1.00 | 0.93 | 0.96 | 14 |
| Propreté | 1.00 | 1.00 | 1.00 | 8 |
| **Tous thèmes** | **0.98** | **0.99** | **0.98** | 85 |

## 2. Sentiment par thème

Sur les 84 thèmes bien détectés, le sentiment est juste pour **80** (95%).

## 3. Erreurs restantes

- « Accueil chaleureux, personnel aux petits soins » : service : attendu positif, prédit negatif
- « Personne ne répond au service client depuis une semaine » : service : attendu negatif, prédit positif
- « Hygiène douteuse, odeur désagréable en cuisine » : service détecté à tort
- « el produit jani mkasser » : qualite : attendu negatif, prédit positif
- « tsanina barcha 9bal ma ja el serveur » : service : attendu negatif, prédit positif
- « tsanina barcha 9bal ma ja el serveur » : attente non détecté
- « Bonne ambiance et musique sympa » : service détecté à tort

## Limites

- Les avis ont été écrits par les auteurs du lexique : le score est optimiste. Il faudrait le vérifier sur de vrais avis (Google Maps, pages Facebook).
- Une méthode par mots-clés ne comprend ni l'ironie ni les mots absents du lexique.
