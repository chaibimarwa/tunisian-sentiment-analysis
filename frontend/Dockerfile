# ============================================================
# Image du tableau de bord, en deux étapes :
#  1. Node.js construit les fichiers du site (npm run build) ;
#  2. nginx, un serveur web léger, les sert. Node.js n'est plus nécessaire.
# ============================================================

# ---------- Étape 1 : construire le site ----------
FROM node:22-alpine AS build
WORKDIR /app

COPY package.json package-lock.json ./
RUN npm install --no-audit --no-fund

COPY . .
# L'adresse de l'API est inscrite dans le site au moment de la construction
ARG VITE_API_URL=http://localhost:8000
ENV VITE_API_URL=$VITE_API_URL
RUN npm run build


# ---------- Étape 2 : servir le site avec nginx ----------
FROM nginx:1.27-alpine
COPY --from=build /app/dist /usr/share/nginx/html
EXPOSE 80
