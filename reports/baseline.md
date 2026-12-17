# Baseline : TF-IDF + régression logistique

| Variante | F1 validation |
| --- | --- |
| mots | 0.886 |
| caracteres | 0.908 |
| mots+caracteres | 0.918 |

Variante retenue : **caracteres**, F1 test = **0.920**

```
              precision    recall  f1-score   support

     negatif      0.909     0.931     0.920      1708
     positif      0.931     0.909     0.920      1754

    accuracy                          0.920      3462
   macro avg      0.920     0.920     0.920      3462
weighted avg      0.920     0.920     0.920      3462
```

## F1 par écriture (test)

| Écriture | Nombre | F1 |
| --- | --- | --- |
| arabe | 978 | 0.956 |
| latine | 2446 | 0.905 |
| mixte | 38 | 0.906 |

## F1 par langue (test)

| Langue | Nombre | F1 |
| --- | --- | --- |
| darija | 2563 | 0.926 |
| français | 899 | 0.902 |
