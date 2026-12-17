# TF-IDF (caractères) + XGBoost

- Arbres retenus : 600
- Durée d'entraînement : 159 s
- F1 validation : 0.887
- F1 test : **0.902**

```
              precision    recall  f1-score   support

     negatif      0.891     0.913     0.902      1259
     positif      0.914     0.892     0.903      1304

    accuracy                          0.902      2563
   macro avg      0.903     0.903     0.902      2563
weighted avg      0.903     0.902     0.902      2563
```

## F1 par écriture (test)

| Écriture | Nombre | F1 |
| --- | --- | --- |
| arabe | 978 | 0.926 |
| latine | 1547 | 0.884 |
| mixte | 38 | 0.967 |
