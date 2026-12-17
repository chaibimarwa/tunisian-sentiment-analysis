# DarijaBERT-arabizi : fine-tuning

Modèle : `SI2M-Lab/DarijaBERT-arabizi` (171 millions de paramètres), un BERT pré-entraîné sur environ 4,6 millions de séquences de darija marocaine en arabizi (commentaires YouTube). Entraîné sur Google Colab (GPU Tesla T4).
Notebook : `notebooks/03_transformers.ipynb`.

Réglages identiques au meilleur essai de XLM-RoBERTa : 5 époques, taux d'apprentissage 3e-5, lots de 32, échauffement 10 %, 128 tokens maximum, fp16. Durée : 8 min 58.

## Tokenisation

| Phrase | XLM-RoBERTa | DarijaBERT-arabizi |
| --- | --- | --- |
| 3ajbni barcha | `3` `aj` `b` `ni` `barcha` | `3ajbni` `barcha` |
| موش خايب | `مو` `ش` `خا` `يب` | `موش` `خايب` |
| el service behi barcha | `el` `service` `be` `hi` `barcha` | `el` `service` `beh` `##i` `barcha` |

DarijaBERT connaît les mots de darija comme des mots entiers, en arabizi comme en écriture arabe. Le modèle est *uncased* : il met tout en minuscules et retire les accents.

## Validation

| Époque | Training Loss | Validation Loss | F1 |
| --- | --- | --- | --- |
| 1 | 0.265 | 0.247 | 0.907 |
| 2 | 0.151 | **0.215** | 0.918 |
| 3 | 0.073 | 0.345 | 0.916 |
| 4 | 0.026 | 0.373 | 0.924 |
| 5 | 0.018 | 0.417 | **0.924** |

Dès la 1re époque, DarijaBERT atteint le niveau de XLM-RoBERTa après 5 époques. Il surapprend nettement : la Training Loss tombe presque à zéro et la Validation Loss remonte après l'époque 2. L'époque 5 est retenue (meilleur F1), mais ses probabilités sont trop confiantes.

## Test

F1 test = **0.932**

```
              precision    recall  f1-score   support

     negatif      0.928     0.935     0.932      1259
     positif      0.937     0.930     0.933      1304

    accuracy                          0.933      2563
   macro avg      0.932     0.933     0.932      2563
weighted avg      0.933     0.933     0.933      2563
```

| Écriture | Nombre | F1 |
| --- | --- | --- |
| arabe | 978 | 0.952 |
| latine | 1547 | 0.919 |
| mixte | 38 | 0.936 |

## Comparaison avec la baseline (test de McNemar)

La baseline TF-IDF + régression logistique a été réentraînée dans le même notebook sur les mêmes données (F1 test 0.928, identique au score obtenu en local).

| | Phrases |
| --- | --- |
| Justes pour les deux modèles | 2 276 |
| Fausses pour les deux modèles | 70 |
| Seule la baseline a raison | 103 |
| Seul DarijaBERT a raison | 114 |

p-value du test de McNemar = **0.497** : l'écart entre les deux modèles n'est pas significatif.

Les deux modèles ne se trompent ensemble que sur 70 phrases : ils sont complémentaires.

## Combinaison des deux modèles

Moyenne simple (50/50, sans réglage) des probabilités de la baseline et de DarijaBERT :

| Écriture | F1 test |
| --- | --- |
| **Total** | **0.934** |
| arabe | 0.952 |
| latine | 0.921 |
| mixte | 0.969 |

La combinaison gagne peu malgré la complémentarité, parce que DarijaBERT, surentraîné, donne des probabilités proches de 0 ou de 1 qui écrasent celles de la baseline à chaque désaccord. Un modèle mieux calibré (époque 2) est une piste d'amélioration.
