# XLM-RoBERTa (base) : fine-tuning

Modèle : `FacebookAI/xlm-roberta-base` (278 millions de paramètres), entraîné sur Google Colab (GPU Tesla T4).
Notebook : `notebooks/03_transformers.ipynb`.

Texte d'entrée : colonne `texte` (sans le prétraitement de la baseline : un Transformer exploite la ponctuation, les majuscules et les emojis).

## Réglages

| Réglage | Essai 1 | Essai 2 (retenu) |
| --- | --- | --- |
| Époques | 3 | 5 |
| Taux d'apprentissage | 2e-5 | 3e-5 |
| Taille des lots | 32 | 32 |
| Échauffement | 10 % des étapes | 10 % des étapes |
| Longueur maximale | 128 tokens | 128 tokens |
| Précision | fp16 | fp16 |
| Durée | 6 min 38 | 13 min 42 |

## Validation (essai 2)

| Époque | Training Loss | Validation Loss | F1 |
| --- | --- | --- | --- |
| 1 | 0.487 | 0.368 | 0.839 |
| 2 | 0.302 | 0.308 | 0.889 |
| 3 | 0.217 | 0.258 | 0.892 |
| 4 | 0.175 | 0.323 | 0.899 |
| 5 | 0.119 | 0.327 | **0.908** |

À partir de l'époque 4, la Validation Loss remonte alors que le F1 progresse encore : le modèle répond juste plus souvent, mais ses erreurs deviennent plus confiantes. C'est le début du surapprentissage.

## Test (essai 2)

F1 test = **0.910**

```
              precision    recall  f1-score   support

     negatif      0.907     0.909     0.908      1259
     positif      0.912     0.910     0.911      1304

    accuracy                          0.910      2563
   macro avg      0.910     0.910     0.910      2563
weighted avg      0.910     0.910     0.910      2563
```

## F1 par écriture (test)

| Écriture | Nombre | F1 |
| --- | --- | --- |
| arabe | 978 | 0.949 |
| latine | 1547 | 0.882 |
| mixte | 38 | 0.969 |

## Test des négations (modèle de l'essai 1)

| Phrase | Sens | Prédiction | Juste ? |
| --- | --- | --- | --- |
| موش خايب | pas mauvais | négatif (0.97) | non |
| mouch behi | pas bien | négatif (0.95) | oui |
| behi barcha | très bien | positif (0.99) | oui |
| ma 3jebnich | ça ne m'a pas plu | négatif (0.97) | oui |
| el service mouch khayeb | le service n'est pas mauvais | négatif (0.72) | non |
| Livraison rapide, je recommande | | positif (0.99) | oui |

## Essai 1 (3 époques) pour comparaison

F1 validation 0.889, F1 test 0.890 (arabe 0.927, latine 0.862, mixte 0.969).
Passer de 3 à 5 époques avec un taux de 3e-5 fait gagner 2 points sur le test, dont 2 points sur l'arabizi.
