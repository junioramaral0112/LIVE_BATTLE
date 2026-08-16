import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api, type HistoryEntry } from "../api";

function fmtDate(iso: string) {
  return new Date(iso).toLocaleString("pt-BR", { day: "2-digit", month: "2-digit", hour: "2-digit", minute: "2-digit" });
}

export default function History() {
  const [entries, setEntries] = useState<HistoryEntry[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api<HistoryEntry[]>("/api/history")
      .then(setEntries)
      .catch(() => setEntries([]))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <p className="muted">Carregando…</p>;

  return (
    <div>
      <h1>Minhas Lives</h1>
      {entries.length === 0 ? (
        <div className="card empty">
          <p>Nenhuma live ainda.</p>
          <p className="muted">Inicie uma live em uma battle para começar seu histórico.</p>
        </div>
      ) : (
        <div className="battle-grid">
          {entries.map((e) => {
            const teams = Object.entries(e.team_scores);
            return (
              <Link key={e.public_id} to={`/app/history/${e.public_id}`} style={{ textDecoration: "none", color: "inherit" }}>
                <div className="card battle-card">
                  <div className="space-between">
                    <b>{e.battle_name}</b>
                    <span className={`badge ${e.status === "live" ? "badge-live" : e.status === "paused" ? "badge-paused" : "badge-ended"}`}>
                      {e.status === "live" ? "AO VIVO" : e.status === "paused" ? "PAUSADA" : "ENCERRADA"}
                    </span>
                  </div>
                  <p className="muted" style={{ fontSize: 12 }}>{fmtDate(e.started_at)}</p>
                  <div className="scores-row" style={{ margin: "10px 0 0" }}>
                    {teams.map(([name, pts]) => (
                      <div key={name} className="stat">
                        <b>{pts.toLocaleString("pt-BR")}</b>
                        <span>{name}</span>
                      </div>
                    ))}
                  </div>
                </div>
              </Link>
            );
          })}
        </div>
      )}
    </div>
  );
}
