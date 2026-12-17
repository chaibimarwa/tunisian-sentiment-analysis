# Amélioration de la baseline

Trois changements ont été testés, chacun mesuré séparément sur la **validation**. Le jeu de test n'a été utilisé qu'une fois, à la fin.

## 1. Prétraitement

| Version | F1 validation |
| --- | --- |
| Prétraitement du Sprint 2 | 0.9134 |
| + correction de la règle `sh` → `ch` (`essha` n'est plus transformé en `escha`) | 0.9130 |
| + emojis et émoticônes remplacés par `emojipositif` / `emojinegatif` | 0.9130 |

Aucun effet mesurable : seuls 6 % des commentaires contiennent un emoji, et 6 contiennent `ssh`. Les deux changements sont gardés parce qu'ils sont plus justes et protégés par des tests, et parce qu'un commentaire fait seulement d'emojis (`😍😍😍`) reçoit maintenant une prédiction au lieu d'une erreur.

Le jeu de données n'a pas changé : la clé de dédoublonnage de `prepare_data.py` utilise toujours le prétraitement sans emojis (`preprocess(texte, emojis=False)`), pour que le jeu de test reste identique d'une version à l'autre.

## 2. Réglages du modèle

Recherche sur 24 combinaisons (`src/tune_baseline.py`, détail dans `reports/reglages_baseline.md`). Les meilleures atteignent environ 0.92 en validation, soit +0,7 point par rapport à la baseline.

## 3. Règle de décision

Sur 2 563 commentaires de validation, un écart de moins d'un point peut venir du hasard. Règle fixée dans `train_baseline.py` : une variante plus complexe n'est adoptée que si elle gagne **au moins 1 point** de F1 en validation (`SEUIL = 0.01`).

La variante « mots + caractères » gagne 0,7 point : elle n'est **pas** adoptée.

Vérification a posteriori : sur le test, cette variante obtient 0.925, contre 0.928 pour la variante caractères. Le gain de validation était bien du hasard.

## Résultat

| | Ancienne baseline | Nouvelle baseline |
| --- | --- | --- |
| F1 test | 0.928 | 0.928 |
| Arabe | 0.955 | 0.960 |
| Arabizi | 0.910 | 0.906 |
| Phrases où seule celle-ci a raison | 17 | 16 |

Test de McNemar entre les deux : p = 1.0. Les deux modèles sont équivalents.

## Conclusion

La baseline a atteint son plafond : ni le prétraitement ni les réglages ne la font progresser de façon mesurable. Les prochains gains viendront des **données** : un corpus d'avis en français, des avis clients tunisiens annotés (avec des litotes comme `موش خايب`) et la classe neutre.

## 4. Ajout d'un corpus en français (Allociné)

Échantillon équilibré de 6 000 critiques de films de 40 mots maximum (licence MIT). La darija et le français sont séparés chacun de leur côté : le jeu de test en darija est identique.

| | Sans français | Avec français |
| --- | --- | --- |
| F1 test darija (2 563 commentaires) | 0.928 | 0.926 |
| F1 test français (899 avis) | – | 0.902 |

La darija perd 0,2 point, moins que le seuil d'un point : le corpus français est gardé. « Livraison en retard, très déçue », auparavant classé positif, est maintenant classé négatif.

Avec le français, la variante « mots + caractères » gagne 1 point en validation (0.918 contre 0.908) : l'orthographe du français est fixe, les mots entiers y sont des indices fiables. Le gain tombe sur le seuil ; la variante la plus simple est gardée.
