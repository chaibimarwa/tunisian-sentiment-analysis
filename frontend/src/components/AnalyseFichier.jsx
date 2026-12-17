import { useState } from "react";
import { Chart as ChartJS, ArcElement, Tooltip, Legend } from "chart.js";
import { Doughnut } from "react-chartjs-2";
import { analyserFichier } from "../api.js";

ChartJS.register(ArcElement, Tooltip, Legend);

// Crée un fichier CSV à partir des résultats et le télécharge
function exporterCsv(resultats) {
  const echapper = (v) => `"${String(v).replaceAll('"', '""')}"`;
  const lignes = [
    "texte,sentiment,confiance,ecriture",
    ...resultats.map((r) =>
      [echapper(r.texte), r.sentiment, r.confiance, r.ecriture].join(",")
    ),
  ];
  // \uFEFF : indique l'encodage UTF-8 à Excel, pour que l'arabe s'affiche bien
  const blob = new Blob(["\uFEFF" + lignes.join("\n")], { type: "text/csv;charset=utf-8" });
  const lien = document.createElement("a");
  lien.href = URL.createObjectURL(blob);
  lien.download = "resultats_sentiments.csv";
  lien.click();
  URL.revokeObjectURL(lien.href);
}

export default function AnalyseFichier({ onAnalyse }) {
  const [fichier, setFichier] = useState(null);
  const [resultat, setResultat] = useState(null);
  const [filtre, setFiltre] = useState("tous");
  const [erreur, setErreur] = useState("");
  const [chargement, setChargement] = useState(false);

  async function analyser() {
    setErreur("");
    setResultat(null);
    setChargement(true);
    try {
      setResultat(await analyserFichier(fichier));
      onAnalyse?.();
      setFiltre("tous");
    } catch (e) {
      setErreur(e.message);
    } finally {
      setChargement(false);
    }
  }

  const lignesAffichees = resultat
    ? resultat.resultats.filter((r) => filtre === "tous" || r.sentiment === filtre)
    : [];

  return (
    <section className="carte">
      <h2>Analyser un fichier CSV</h2>
      <p className="aide">
        Le fichier doit contenir une colonne <code>texte</code> (5 Mo maximum).
      </p>
      <div className="ligne-fichier">
        <input type="file" accept=".csv" onChange={(e) => setFichier(e.target.files[0] || null)} />
        <button className="principal" onClick={analyser} disabled={!fichier || chargement}>
          {chargement ? "Analyse…" : "Analyser le fichier"}
        </button>
      </div>

      {erreur && <p className="erreur">{erreur}</p>}

      {resultat && (
        <>
          <div className="resume">
            <div className="graphique">
              <Doughnut
                data={{
                  labels: ["Positifs", "Négatifs"],
                  datasets: [{
                    data: [resultat.resume.positif, resultat.resume.negatif],
                    backgroundColor: ["#2e9e6b", "#d1495b"],
                  }],
                }}
                options={{ plugins: { legend: { position: "bottom" } } }}
              />
            </div>
            <div className="chiffres">
              <p><strong>{resultat.nb_commentaires}</strong> commentaires analysés</p>
              <p className="positif-texte"><strong>{resultat.resume.positif}</strong> positifs</p>
              <p className="negatif-texte"><strong>{resultat.resume.negatif}</strong> négatifs</p>
              {resultat.ignores > 0 && (
                <p className="aide">{resultat.ignores} lignes ignorées (vides ou sans mots)</p>
              )}
              <button onClick={() => exporterCsv(resultat.resultats)}>Exporter en CSV</button>
            </div>
          </div>

          <div className="filtres">
            {["tous", "positif", "negatif"].map((f) => (
              <button key={f} className={filtre === f ? "actif" : ""} onClick={() => setFiltre(f)}>
                {f === "tous" ? "Tous" : f === "positif" ? "Positifs" : "Négatifs"}
              </button>
            ))}
          </div>

          <table>
            <thead>
              <tr><th>Commentaire</th><th>Sentiment</th><th>Confiance</th><th>Écriture</th></tr>
            </thead>
            <tbody>
              {lignesAffichees.map((r, i) => (
                <tr key={i}>
                  <td dir="auto">{r.texte}</td>
                  <td className={`${r.sentiment}-texte`}>{r.sentiment}</td>
                  <td>{Math.round(r.confiance * 100)} %</td>
                  <td>{r.ecriture}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </>
      )}
    </section>
  );
}
