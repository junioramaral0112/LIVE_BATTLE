import { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import { api, type HistoryEntry } from "../api";

export default function HistoryDetail() {
  const { publicId } = useParams();
  const [entry, setEntry] = useState<HistoryEntry | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api<HistoryEntry>(`/api/history/${publicId}`)
      .then(setEntry)
      .catch((err) => setError(err instanceof Error ? err.message : "Erro"));
  }, [publicId]);

  if (error) return <p style={{ color: "#fca5a5" }}>{error}</p>;
  if (!entry) return <p className="muted">Carregando…</p>;

  const duration = entry.duration_seconds
    ? `${Math.floor(entry.duration_seconds / 60)}min ${entry.duration_seconds % 60}s`
    : "—";

  return (
    <div>
      <h1>Resumo da Live — {entry.battle_name}</h1>

      <div className="stats">
        <div className="stat"><b>{entry.total_gifts}</b><span>Total de gifts</span></div>
        <div className="stat"><b>{entry.total_points}</b><span>Total de pontos</span></div>
        <div className="stat"><b>{entry.gifts_per_minute}</b><span>Gifts/min</span></div>
        <div className="stat"><b>{entry.points_per_minute}</b><span>Pontos/min</span></div>
        <div className="stat"><b>{duration}</b><span>Duração</span></div>
      </div>

      <div className="card mt">
        <h3 style={{ marginTop: 0 }}>Resultado</h3>
        <div className="scores-row">
          {Object.entries(entry.team_scores).map(([name, pts]) => (
            <div className="card score-card" key={name}>
              <div className="team-name">{name}{entry.winner_team_name === name && " 🏆"}</div>
              <div className="points">{pts.toLocaleString("pt-BR")}</div>
            </div>
          ))}
        </div>
        {entry.winner_team_name && <p><b>{entry.winner_team_name}</b> venceu a live! 🎉</p>}
      </div>

      <div className="card">
        <h3 style={{ marginTop: 0 }}>Top Supporters</h3>
        <table className="table">
          <thead>
            <tr><th>#</th><th>Usuário</th><th>Pontos</th><th>Gifts</th></tr>
          </thead>
          <tbody>
            {entry.top_supporters.map((s, i) => (
              <tr key={s.username}>
                <td>{["🥇", "🥈", "🥉"][i]}</td>
                <td>@{s.username}</td>
                <td>{s.points}</td>
                <td>{s.gifts}</td>
              </tr>
            ))}
            {entry.top_supporters.length === 0 && (
              <tr><td colSpan={4} className="muted center">Sem apoiadores registrados.</td></tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
