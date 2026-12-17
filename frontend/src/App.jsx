import { useEffect, useState } from "react";
import { verifierApi } from "./api.js";
import AnalyseTexte from "./components/AnalyseTexte.jsx";
import AnalyseFichier from "./components/AnalyseFichier.jsx";
import Historique from "./components/Historique.jsx";

export default function App() {
  // "verification", "ok" ou "erreur"
  const [statutApi, setStatutApi] = useState("verification");
  // Augmente à chaque analyse ou correction, pour recharger l'historique
  const [version, setVersion] = useState(0);
  const actualiser = () => setVersion((v) => v + 1);

  useEffect(() => {
    verifierApi()
      .then(() => setStatutApi("ok"))
      .catch(() => setStatutApi("erreur"));
  }, []);

  return (
    <div className="page">
      <header className="entete">
        <div>
          <h1>Analyse de sentiments</h1>
          <p className="sous-titre">
            Avis clients en darija tunisienne (écriture arabe ou arabizi) et en français
          </p>
        </div>
        <span className={`statut statut-${statutApi}`}>
          {statutApi === "ok" && "API connectée"}
          {statutApi === "verification" && "Connexion…"}
          {statutApi === "erreur" && "API injoignable"}
        </span>
      </header>

      {statutApi === "erreur" && (
        <p className="alerte">
          L'API ne répond pas. Lance-la avec :{" "}
          <code>uvicorn api:app --reload --app-dir src</code>
        </p>
      )}

      <main>
        <AnalyseTexte onAnalyse={actualiser} />
        <AnalyseFichier onAnalyse={actualiser} />
        {statutApi === "ok" && <Historique rafraichir={version} />}
      </main>

      <footer>
        Modèle : TF-IDF (n-grammes de caractères) + régression logistique · F1 test 0,928
      </footer>
    </div>
  );
}
