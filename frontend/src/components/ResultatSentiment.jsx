import BoutonCorrection from "./BoutonCorrection.jsx";
import Explication from "./Explication.jsx";

// Affiche le sentiment, la confiance et l'écriture d'une prédiction
export default function ResultatSentiment({ prediction, onCorrige }) {
  const { id, sentiment, confiance, ecriture, explication } = prediction;
  const pourcentage = Math.round(confiance * 100);

  return (
    <div className={`resultat resultat-${sentiment}`}>
      <div className="resultat-ligne">
        <span className="badge">{sentiment === "positif" ? "Positif" : "Négatif"}</span>
        <span className="ecriture">Écriture : {ecriture}</span>
      </div>
      <div className="confiance">
        <span>Confiance : {pourcentage} %</span>
        <div className="barre">
          <div className="barre-remplie" style={{ width: `${pourcentage}%` }} />
        </div>
      </div>
      <Explication mots={explication} />
      {confiance < 0.65 && (
        <p className="hesitation">Le modèle hésite : à vérifier par un humain.</p>
      )}
      {id && (
        <div className="correction">
          <BoutonCorrection key={id} id={id} sentiment={sentiment} onCorrige={onCorrige} />
        </div>
      )}
    </div>
  );
}
