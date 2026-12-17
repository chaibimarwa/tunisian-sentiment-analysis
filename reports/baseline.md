# Baseline : TF-IDF + régression logistique

| Variante | F1 validation |
| --- | --- |
| mots | 0.869 |
| caracteres | 0.920 |

Variante retenue : **caracteres**, F1 test = **0.927**

```
              precision    recall  f1-score   support

     negatif      0.911     0.944     0.927      1261
     positif      0.944     0.911     0.927      1305

    accuracy                          0.927      2566
   macro avg      0.927     0.927     0.927      2566
weighted avg      0.928     0.927     0.927      2566
```

## F1 par écriture (test)

| Écriture | Nombre | F1 |
| --- | --- | --- |
| arabe | 954 | 0.933 |
| latine | 1555 | 0.922 |
| mixte | 57 | 0.944 |
