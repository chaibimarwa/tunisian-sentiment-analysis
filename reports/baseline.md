# Baseline : TF-IDF + régression logistique

| Variante | F1 validation |
| --- | --- |
| mots | 0.874 |
| caracteres | 0.913 |

Variante retenue : **caracteres**, F1 test = **0.928**

```
              precision    recall  f1-score   support

     negatif      0.914     0.943     0.928      1259
     positif      0.943     0.914     0.928      1304

    accuracy                          0.928      2563
   macro avg      0.928     0.928     0.928      2563
weighted avg      0.929     0.928     0.928      2563
```

## F1 par écriture (test)

| Écriture | Nombre | F1 |
| --- | --- | --- |
| arabe | 978 | 0.955 |
| latine | 1547 | 0.910 |
| mixte | 38 | 0.936 |
