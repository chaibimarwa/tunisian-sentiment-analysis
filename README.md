# Analyse de sentiments en darija tunisienne et en français

> Classer automatiquement des avis clients écrits en dialecte tunisien (écriture arabe ou arabizi), en français, ou dans un mélange des deux.

![Statut](https://img.shields.io/badge/statut-en%20cours-orange)
![Python](https://img.shields.io/badge/Python-3.11-blue)
![Licence](https://img.shields.io/badge/licence-MIT-green)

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
├── data/          # échantillons + script de téléchargement
├── notebooks/     # exploration et comparaison des modèles
├── src/           # prétraitement, modèles, API
├── tests/         # tests unitaires
├── frontend/      # tableau de bord
└── requirements.txt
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

## Avancement

- [x] Sprint 0 – Mise en place du dépôt
- [ ] Sprint 1 – Collecte et préparation des données
- [ ] Sprint 2 – Prétraitement et modèle classique
- [ ] Sprint 3 – Fine-tuning des modèles Transformer
- [ ] Sprint 4 – API et tableau de bord
- [ ] Sprint 5 – Déploiement et démo en ligne

## Résultats

À venir : tableau comparatif des modèles (F1-score, précision, rappel) et matrice de confusion.

## Auteure

**Marwa Chaibi**, étudiante ingénieure en génie logiciel à ESPRIT.
[GitHub](https://github.com/chaibimarwa) · chaibimarwa18@gmail.com
