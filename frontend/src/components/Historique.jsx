import { useEffect, useState } from "react";
import {
  Chart as ChartJS, BarElement, CategoryScale, LinearScale, Tooltip, Legend,
} from "chart.js";
import { Bar } from "react-chartjs-2";
import { chargerHistorique, chargerStatistiques } from "../api.js";
import BoutonCorrection from "./BoutonCorrection.jsx";

ChartJS.register(BarElement, CategoryScale, LinearScale, Tooltip, Legend);

// "rafraichir" change à chaque nouvelle analyse : l'historique se recharge alors.
export default function Historique({ rafraichir }) {
  const [analyses, setAnalyses] = useState([]);
  const [stats, setStats] = useState(null);
  const [erreur, setErreur] = useState("");

  useEffect(() => {
    Promise.all([chargerHistorique(50), chargerStatistiques()])
      .then(([h, s]) => {
        setAnalyses(h);
        setStats(s);
        setErreur("");
      })
      .catch((e) => setErreur(e.message));
  }, [rafraichir]);

  return (
    <section className="carte">
      <h2>Historique</h2>
      {erreur && <p className="erreur">{erreur}</p>}

      {stats && (
        <p className="aide">
          {stats.total} analyse{stats.total > 1 ? "s" : ""} enregistrée{stats.total > 1 ? "s" : ""} ·{" "}
          {stats.corrections} correction{stats.corrections > 1 ? "s" : ""} signalée{stats.corrections > 1 ? "s" : ""}
        </p>
      )}

      {stats && stats.par_jour.length > 0 && (
        <div className="evolution">
          <Bar
            data={{
              labels: stats.par_jour.map((j) => j.date),
              datasets: [
                { label: "Positifs", data: stats.par_jour.map((j) => j.positif), backgroundColor: "#2e9e6b", maxBarThickness: 48 },
                { label: "Négatifs", data: stats.par_jour.map((j) => j.negatif), backgroundColor: "#d1495b", maxBarThickness: 48 },
              ],
            }}
            options={{
              responsive: true,
              maintainAspectRatio: false,
              plugins: { legend: { position: "bottom" } },
              scales: { x: { stacked: true }, y: { stacked: true, beginAtZero: true, ticks: { precision: 0 } } },
            }}
          />
        </div>
      )}

      {analyses.length === 0 && !erreur && (
        <p className="aide">Aucune analyse pour l'instant.</p>
      )}

      {analyses.length > 0 && (
        <table>
          <thead>
            <tr><th>Date</th><th>Commentaire</th><th>Sentiment</th><th>Confiance</th><th></th></tr>
          </thead>
          <tbody>
            {analyses.map((a) => (
              <tr key={a.id}>
                <td className="date">{new Date(a.cree_le).toLocaleString("fr-FR")}</td>
                <td dir="auto">{a.texte}</td>
                <td className={`${a.sentiment}-texte`}>{a.sentiment}</td>
                <td>{Math.round(a.confiance * 100)} %</td>
                <td>
                  {/* la clé change quand la correction change : le bouton est alors recréé */}
                  <BoutonCorrection
                    key={`${a.id}-${a.correction ?? ""}`}
                    id={a.id}
                    sentiment={a.sentiment}
                    dejaCorrige={a.correction}
                  />
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </section>
  );
}
