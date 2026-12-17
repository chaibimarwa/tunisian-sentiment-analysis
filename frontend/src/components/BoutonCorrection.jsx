import { useState } from "react";
import { corrigerAnalyse } from "../api.js";

// Permet de signaler que le modèle s'est trompé.
// La correction est enregistrée dans la base pour un futur réentraînement.
export default function BoutonCorrection({ id, sentiment, dejaCorrige = null, onCorrige }) {
  const [corrige, setCorrige] = useState(dejaCorrige);
  const [erreur, setErreur] = useState("");
  const inverse = sentiment === "positif" ? "negatif" : "positif";

  async function corriger() {
    setErreur("");
    try {
      await corrigerAnalyse(id, inverse);
      setCorrige(inverse);
      onCorrige?.();
    } catch (e) {
      setErreur(e.message);
    }
  }

  if (corrige) {
    return <span className="corrige">Corrigé : {corrige}</span>;
  }
  return (
    <>
      <button className="lien" onClick={corriger}>
        Le modèle s'est trompé ({inverse === "positif" ? "c'est positif" : "c'est négatif"})
      </button>
      {erreur && <span className="erreur"> {erreur}</span>}
    </>
  );
}
