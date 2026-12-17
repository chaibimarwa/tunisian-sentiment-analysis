import { useState } from "react";
import { analyserTexte } from "../api.js";
import ResultatSentiment from "./ResultatSentiment.jsx";

const EXEMPLES = [
  "el service behi barcha, merci",
  "3ajbni barcha el makla",
  "msat w ghali",
  "الخدمة ممتازة",
];

export default function AnalyseTexte({ onAnalyse }) {
  const [texte, setTexte] = useState("");
  const [prediction, setPrediction] = useState(null);
  const [erreur, setErreur] = useState("");
  const [chargement, setChargement] = useState(false);

  async function analyser() {
    setErreur("");
    setPrediction(null);
    setChargement(true);
    try {
      setPrediction(await analyserTexte(texte));
      onAnalyse?.();
    } catch (e) {
      setErreur(e.message);
    } finally {
      setChargement(false);
    }
  }

  return (
    <section className="carte">
      <h2>Analyser un commentaire</h2>
      <textarea
        dir="auto"
        rows={3}
        maxLength={2000}
        placeholder="Écris un commentaire en darija, en arabe ou en français…"
        value={texte}
        onChange={(e) => setTexte(e.target.value)}
      />
      <div className="exemples">
        <span>Exemples :</span>
        {EXEMPLES.map((ex) => (
          <button key={ex} className="exemple" dir="auto" onClick={() => setTexte(ex)}>
            {ex}
          </button>
        ))}
      </div>
      <button className="principal" onClick={analyser} disabled={!texte.trim() || chargement}>
        {chargement ? "Analyse…" : "Analyser"}
      </button>

      {erreur && <p className="erreur">{erreur}</p>}
      {prediction && <ResultatSentiment prediction={prediction} onCorrige={onAnalyse} />}
    </section>
  );
}
