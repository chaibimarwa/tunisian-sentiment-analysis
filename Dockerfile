# ============================================================
# Image de l'API. Construite en deux étapes (« multi-stage ») :
#  1. une image temporaire télécharge les données et entraîne le modèle ;
#  2. l'image finale ne garde que l'API et le fichier du modèle.
# ============================================================

# ---------- Étape 1 : entraîner le modèle ----------
FROM python:3.11-slim AS entrainement
WORKDIR /app

COPY requirements-api.txt requirements-train.txt ./
RUN pip install --no-cache-dir -r requirements-train.txt

COPY src/ src/
RUN python src/download_data.py \
 && python src/prepare_data.py \
 && python src/train_baseline.py


# ---------- Étape 2 : l'image finale de l'API ----------
FROM python:3.11-slim
WORKDIR /app

# Sécurité : installer les correctifs Debian publiés depuis la sortie
# de l'image de base (glibc, openssl, zstd, shadow signalés par Trivy).
RUN apt-get update \
 && apt-get upgrade -y --no-install-recommends \
 && rm -rf /var/lib/apt/lists/*

# Les dépendances d'abord : Docker garde cette étape en cache
# tant que requirements-api.txt ne change pas.
# setuptools et wheel servent à installer des paquets, pas à faire
# tourner l'API : on les retire, ils embarquent des versions vulnérables
# de jaraco.context et de wheel.
COPY requirements-api.txt .
RUN pip install --no-cache-dir -r requirements-api.txt \
 && pip uninstall -y setuptools wheel

COPY src/ src/
COPY --from=entrainement /app/models/baseline.joblib models/baseline.joblib

# Ne pas faire tourner l'application en administrateur (root)
RUN useradd --create-home appli
USER appli

EXPOSE 8000
HEALTHCHECK --interval=10s --timeout=3s --retries=5 \
  CMD python -c "import os, urllib.request; urllib.request.urlopen('http://localhost:%s/health' % os.getenv('PORT', '8000'))"

# L'hébergeur en ligne impose son port via la variable PORT ;
# sur ton PC, sans PORT, l'API reste sur 8000.
CMD uvicorn api:app --app-dir src --host 0.0.0.0 --port ${PORT:-8000}
