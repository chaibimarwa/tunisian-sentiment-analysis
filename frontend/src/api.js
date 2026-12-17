// Toutes les requêtes vers l'API FastAPI passent par ce fichier.
const API_URL = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";

// Transforme une réponse d'erreur de l'API en message lisible
async function lireErreur(response) {
  try {
    const data = await response.json();
    if (typeof data.detail === "string") return data.detail;
    if (Array.isArray(data.detail)) return data.detail.map((d) => d.msg).join(", ");
  } catch {
    // la réponse n'était pas du JSON
  }
  return `Erreur ${response.status}`;
}

export async function verifierApi() {
  const response = await fetch(`${API_URL}/health`);
  if (!response.ok) throw new Error(await lireErreur(response));
  return response.json();
}

export async function analyserTexte(texte) {
  const response = await fetch(`${API_URL}/predict`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ texte }),
  });
  if (!response.ok) throw new Error(await lireErreur(response));
  return response.json();
}

export async function analyserFichier(fichier) {
  const formData = new FormData();
  formData.append("fichier", fichier);
  const response = await fetch(`${API_URL}/predict/batch`, {
    method: "POST",
    body: formData,
  });
  if (!response.ok) throw new Error(await lireErreur(response));
  return response.json();
}

export async function chargerHistorique(limite = 50) {
  const response = await fetch(`${API_URL}/historique?limite=${limite}`);
  if (!response.ok) throw new Error(await lireErreur(response));
  return response.json();
}

export async function chargerStatistiques() {
  const response = await fetch(`${API_URL}/statistiques`);
  if (!response.ok) throw new Error(await lireErreur(response));
  return response.json();
}

export async function corrigerAnalyse(id, sentimentCorrect) {
  const response = await fetch(`${API_URL}/analyses/${id}/correction`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ sentiment_correct: sentimentCorrect }),
  });
  if (!response.ok) throw new Error(await lireErreur(response));
  return response.json();
}
