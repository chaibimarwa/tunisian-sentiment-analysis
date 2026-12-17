// Affiche les mots qui ont le plus pesé dans la décision du modèle.
// Vert : pousse vers « positif » ; rouge : pousse vers « négatif ».
export default function Explication({ mots }) {
  if (!mots || mots.length === 0) return null;
  const maximum = Math.max(...mots.map((m) => Math.abs(m.poids)));

  return (
    <div className="explication">
      <p className="explication-titre">Ce qui a pesé dans la décision :</p>
      <ul>
        {mots.map((m) => {
          const largeur = Math.round((Math.abs(m.poids) / maximum) * 100);
          const sens = m.poids > 0 ? "positif" : "negatif";
          return (
            <li key={m.mot}>
              <span className="explication-mot" dir="auto">{m.mot}</span>
              <span className="explication-barre">
                <span className={`explication-rempli ${sens}`} style={{ width: `${largeur}%` }} />
              </span>
              <span className={`explication-poids ${sens}-texte`}>
                {m.poids > 0 ? "+" : ""}{m.poids.toFixed(2)}
              </span>
            </li>
          );
        })}
      </ul>
    </div>
  );
}
