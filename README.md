# Analyse de sentiments en darija tunisienne et en français

> Classer automatiquement des avis clients écrits en dialecte tunisien (écriture arabe ou arabizi), en français, ou dans un mélange des deux.

[![Tests](https://github.com/chaibimarwa/tunisian-sentiment-analysis/actions/workflows/tests.yml/badge.svg)](https://github.com/chaibimarwa/tunisian-sentiment-analysis/actions/workflows/tests.yml)
![Statut](https://img.shields.io/badge/statut-en%20cours-orange)
![Python](https://img.shields.io/badge/Python-3.11-blue)
![Licence](https://img.shields.io/badge/licence-MIT-green)
[![Sécurité](https://github.com/chaibimarwa/tunisian-sentiment-analysis/actions/workflows/securite.yml/badge.svg)](https://github.com/chaibimarwa/tunisian-sentiment-analysis/actions/workflows/securite.yml)

## Le problème

Les entreprises tunisiennes reçoivent chaque jour des milliers de commentaires sur Facebook, Google Maps et leurs sites. La plupart sont écrits en **darija**, souvent en lettres latines avec des chiffres (`3ajbni`, `7lou`, `barcha`), et mélangés au français.

Les outils d'analyse de sentiments courants sont conçus pour l'anglais ou l'arabe standard : ils comprennent mal ces commentaires.

| Commentaire | Sentiment attendu |
| --- | --- |
| `el service behi barcha, merci` | Positif |
| `3ajba el makla ama el prix ghali` | Neutre (mitigé) |
| `ma3adech nrja3 lel magasin hedha` | Négatif |
| `Livraison en retard, très déçue` | Négatif |

## Objectifs

- Construire un jeu de données darija + français à partir de corpus publics et d'un corpus annoté à la main.
- Comparer trois approches : un modèle classique (TF-IDF + XGBoost), un Transformer multilingue (XLM-RoBERTa) et un modèle spécialisé dans le dialecte tunisien (TunBERT).
- Exposer le meilleur modèle via une API REST et un tableau de bord.
- Publier une démo en ligne.

## Stack technique

| Partie | Outils |
| --- | --- |
| Données | Python, pandas |
| Modèles | scikit-learn, XGBoost, Hugging Face Transformers, PyTorch |
| API | FastAPI |
| Frontend | Angular ou React, Chart.js |
| Base de données | PostgreSQL |
| Déploiement | Docker, Docker Compose, Hugging Face Spaces |
| Qualité | pytest, GitHub Actions |

## Structure du projet

```
tunisian-sentiment-analysis/
├── data/          # créé par les scripts (non versionné)
├── notebooks/     # 01 exploration, 02 analyse des erreurs, 03 Transformers (Colab)
├── reports/       # scores et matrices de confusion
├── src/
│   ├── download_data.py   # téléchargement des corpus
│   ├── prepare_data.py    # fusion, nettoyage, séparation train/val/test
│   ├── preprocessing.py   # normalisation de l'arabe et de l'arabizi
│   ├── train_baseline.py  # TF-IDF + régression logistique
│   ├── train_xgboost.py   # TF-IDF + XGBoost
│   ├── tune_baseline.py   # recherche des réglages sur la validation
│   ├── api.py             # API REST (FastAPI)
│   └── database.py        # historique et corrections (SQLAlchemy)
├── tests/         # 52 tests (pytest), lancés à chaque push par GitHub Actions
├── frontend/      # tableau de bord (React, Vite, Chart.js)
├── Dockerfile, docker-compose.yml   # toute l'application en une commande
├── requirements-api.txt           # dépendances de l'API (image Docker)
└── requirements.txt               # environnement complet (notebooks, Transformers)
```

## Installation

```bash
git clone https://github.com/chaibimarwa/tunisian-sentiment-analysis.git
cd tunisian-sentiment-analysis
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # Linux / macOS
pip install -r requirements.txt
```

Reproduire les résultats :

```bash
python src/download_data.py    # télécharge TSAC et TUNIZI dans data/raw/
python src/prepare_data.py     # crée data/processed/dataset.csv
python src/train_baseline.py   # entraîne et évalue la baseline
python src/train_xgboost.py    # entraîne et évalue XGBoost
pytest -v                      # lance les tests
```

## Lancer l'application

### En une commande, avec Docker (recommandé)

```bash
git clone https://github.com/chaibimarwa/tunisian-sentiment-analysis.git
cd tunisian-sentiment-analysis
docker compose up --build
```

Puis ouvrir le tableau de bord sur http://localhost:8080 (API : http://localhost:8000/docs).

La construction télécharge les corpus et entraîne le modèle à l'intérieur de l'image (build multi-étapes) : aucune donnée ni aucun modèle n'est stocké dans le dépôt. La première fois prend quelques minutes.

### Sans Docker, pour développer

L'application a trois parties : la base de données, l'API et le tableau de bord.

```
Navigateur ── React (localhost:5173) ── FastAPI (localhost:8000) ── modèle baseline
                                               │
                                          PostgreSQL (localhost:5432)
```

**1. La base de données** (Docker) :

```bash
docker run -d --name sentiment-db -e POSTGRES_USER=sentiment -e POSTGRES_PASSWORD=sentiment -e POSTGRES_DB=sentiment -p 5432:5432 -v sentiment-data:/var/lib/postgresql/data postgres:16
```

**2. L'API** (après `python src/train_baseline.py`) :

```bash
uvicorn api:app --reload --app-dir src
```

Documentation interactive : http://127.0.0.1:8000/docs

| Route | Rôle |
| --- | --- |
| `POST /predict` | Sentiment d'un commentaire |
| `POST /predict/batch` | Sentiment de chaque ligne d'un fichier CSV (colonne `texte`) |
| `GET /historique` | Dernières analyses |
| `GET /statistiques` | Positifs et négatifs par jour |
| `POST /analyses/{id}/correction` | Signaler une erreur du modèle |
| `GET /health` | État de l'API |

**3. Le tableau de bord** :

```bash
cd frontend
npm install
npm run dev
```

Puis ouvrir http://localhost:5173.

Les corrections signalées par les utilisateurs sont enregistrées dans la table `corrections`, pour enrichir les données d'un futur réentraînement.

## Avancement

- [x] Sprint 0 – Mise en place du dépôt
- [x] Sprint 1 – Collecte et préparation des données
- [x] Sprint 2 – Prétraitement et modèles classiques
- [x] Sprint 3 – Fine-tuning des modèles Transformer
- [x] Sprint 4 – API, base de données et tableau de bord
- [ ] Sprint 5 – Déploiement et démo en ligne (Docker Compose et intégration continue : faits)

## Données

| Corpus | Contenu | Commentaires |
| --- | --- | --- |
| [TSAC](https://github.com/fbougares/TSAC) | Commentaires Facebook tunisiens, écriture arabe et arabizi | 17 069 |
| [TUNIZI](https://github.com/chaymafourati/TUNIZI-Sentiment-Analysis-Tunisian-Arabizi-Dataset) | Commentaires YouTube en arabizi | 3 000 |
| [Allociné](https://huggingface.co/datasets/tblard/allocine) (licence MIT) | Critiques de films en français : échantillon équilibré de 6 000 avis de 40 mots maximum | 6 000 |

Après fusion, nettoyage et suppression des doublons : **17 084 commentaires en darija** et **5 988 avis en français**, séparés en 70 % entraînement, 15 % validation et 15 % test. La darija et le français sont séparés chacun de leur côté, pour que le jeu de test en darija reste identique d'une version à l'autre. Les corpus ne contiennent que des avis positifs ou négatifs : le modèle est donc binaire.

## Résultats

Scores F1 (macro) sur le jeu de test, jamais utilisé pendant l'entraînement ni pour choisir les modèles.

| Modèle | F1 test | Arabe | Arabizi | Entraînement |
| --- | --- | --- | --- | --- |
| Baseline + DarijaBERT (moyenne des probabilités) | **0,934** | 0,952 | 0,921 | – |
| DarijaBERT-arabizi (fine-tuning) | 0,932 | 0,952 | 0,919 | 9 min, GPU T4 |
| **TF-IDF (caractères) + régression logistique** | 0,928 | 0,955 | 0,910 | 5 s, CPU |
| XLM-RoBERTa base (fine-tuning) | 0,910 | 0,949 | 0,882 | 14 min, GPU T4 |
| TF-IDF (caractères) + XGBoost | 0,902 | 0,926 | 0,884 | 2 min 30, CPU |

**L'écart entre DarijaBERT et la baseline n'est pas significatif** (test de McNemar, p = 0,50). À performance égale, la baseline est retenue pour l'API : elle est cent fois plus légère et explicable.

Détails : [`reports/baseline.md`](reports/baseline.md), [`reports/xgboost.md`](reports/xgboost.md), [`reports/xlmr.md`](reports/xlmr.md), [`reports/darijabert.md`](reports/darijabert.md).

**Avec le corpus français** (modèle en production) : F1 test **0,926 en darija** (contre 0,928 sans le français, écart dans le bruit) et **0,902 en français**. Détails : [`reports/amelioration_baseline.md`](reports/amelioration_baseline.md).

## Explicabilité

Pour chaque commentaire, l'API renvoie les mots qui ont le plus pesé dans la décision, et le tableau de bord les affiche en vert (vers positif) ou en rouge (vers négatif). Le calcul additionne, mot par mot, les contributions des n-grammes de caractères à la régression logistique : la somme des contributions est exactement égale au score du modèle (vérifié par des tests).

Exemple : `موش خايب` (« pas mauvais ») est classé négatif, et l'explication montre pourquoi : `خايب` −1,44 **et** `موش` −1,01. Le modèle a appris que « pas » est un mot négatif, parce qu'il apparaît surtout dans des critiques ; il ne sait pas qu'il inverse le sens du mot suivant.

## Ce que j'ai appris

- **Découper en caractères plutôt qu'en mots** gagne 4 à 5 points. L'arabizi n'a pas d'orthographe fixe (`3ajbni`, `3jebni`, `3ajebni`) : les morceaux de 2 à 5 caractères reconnaissent ces variantes, pas les mots entiers.
- **Un modèle plus complexe n'est pas forcément meilleur.** Sur du texte transformé en TF-IDF (des dizaines de milliers de colonnes presque toutes vides), la régression logistique bat XGBoost de 2,6 points en étant 30 fois plus rapide.
- **Une fuite de données cachée.** Le dédoublonnage sur le texte brut laissait passer des quasi-doublons (`Behi !!!` / `behi`) : 7 % du jeu de test était déjà présent dans l'entraînement après prétraitement. Le dédoublonnage se fait maintenant sur le texte normalisé.
- **Le pré-entraînement sur la bonne langue compte plus que la taille du modèle.** XLM-RoBERTa (278 M de paramètres, 100 langues) découpe `3ajbni` en 4 morceaux sans sens et perd 3 points sur l'arabizi face à la baseline. DarijaBERT-arabizi (171 M de paramètres, pré-entraîné sur de l'arabizi marocain) garde `3ajbni` entier et gagne 3,7 points sur l'arabizi par rapport à XLM-RoBERTa.
- **Un écart de score doit être testé.** DarijaBERT bat la baseline de 0,4 point, soit une dizaine de phrases sur 2 563. Le test de McNemar (p = 0,50) montre que cet écart peut venir du hasard.
- **Le surapprentissage a un coût caché.** Les deux modèles ne se trompent ensemble que sur 70 phrases, mais leur combinaison ne gagne que 0,2 point : DarijaBERT, surentraîné, donne des probabilités trop confiantes qui écrasent celles de la baseline.
- **Un modèle plus puissant ne corrige pas un manque de données.** Même les Transformer classent `موش خايب` (« pas mauvais ») comme négatif : cette tournure est presque absente du corpus.
- **Les données comptent plus que les réglages.** Ni le prétraitement ni 24 combinaisons de réglages n'ont fait progresser la baseline de façon mesurable. Ajouter des avis en français a corrigé un défaut visible sans dégrader la darija.
- **Analyser les erreurs** ([`notebooks/02_analyse_erreurs.ipynb`](notebooks/02_analyse_erreurs.ipynb)) : le modèle a appris seul des indices pertinents (`7lou`, `bravo`, `msat`, la négation `ma…ch`), mais il échoue sur les négations (`موش خايب`, « pas mauvais ») et sur les commentaires longs. Une partie des erreurs vient d'étiquettes discutables dans les corpus.

## Limites

- Pas de classe neutre dans les données.
- Les emojis sont retirés au prétraitement de la baseline, alors qu'ils portent du sentiment.
- DarijaBERT est pré-entraîné sur du darija marocain, pas tunisien.
- Le corpus contient des commentaires offensants (données réelles de réseaux sociaux).
- Les avis en français sont des critiques de films, pas des avis clients : le vocabulaire du commerce (livraison, remboursement) reste peu représenté.

## Auteure

**Marwa Chaibi**, étudiante ingénieure en génie logiciel à ESPRIT.
[GitHub](https://github.com/chaibimarwa) · chaibimarwa18@gmail.com
