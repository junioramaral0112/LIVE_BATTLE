import { useCallback, useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { api, type Battle, type HistoryEntry, type Snapshot } from "../api";
import { useAuth } from "../auth";
import { useToast } from "../components/Toast";

export default function Dashboard() {
  const { user } = useAuth();
  const { show } = useToast();
  const navigate = useNavigate();
  const [battles, setBattles] = useState<Battle[]>([]);
  const [activeLive, setActiveLive] = useState<HistoryEntry | null>(null);
  const [liveSnapshot, setLiveSnapshot] = useState<Snapshot | null>(null);
  const [loading, setLoading] = useState(true);

  const load = useCallback(async () => {
    try {
      const [battlesData, historyData] = await Promise.all([
        api<Battle[]>("/api/battles"),
        api<HistoryEntry[]>("/api/history"),
      ]);
      setBattles(battlesData);
      const live = historyData.find((h) => h.status === "live" || h.status === "paused") || null;
      setActiveLive(live);
      if (live) {
        const snap = await api<Snapshot>(`/api/lives/${live.public_id}`);
        setLiveSnapshot(snap);
      } else {
        setLiveSnapshot(null);
      }
    } catch (err) {
      show(err instanceof Error ? err.message : "Erro ao carregar");
    } finally {
      setLoading(false);
    }
  }, [show]);

  useEffect(() => {
    load();
    const interval = window.setInterval(load, 4000);
    return () => window.clearInterval(interval);
  }, [load]);

  function copyOverlayUrl(publicId: string) {
    const url = `${window.location.origin}/overlay/${publicId}`;
    navigator.clipboard?.writeText(url).then(
      () => show("Link do overlay copiado!"),
      () => show(url),
    );
  }

  async function useDemoTemplate() {
    try {
      const battle = await api<Battle>("/api/templates/lula-x-bolsonaro/instantiate", { method: "POST" });
      show(`Battle "${battle.name}" criada a partir do template demo!`);
      navigate(`/app/battles/${battle.id}`);
    } catch (err) {
      show(err instanceof Error ? err.message : "Erro ao usar template");
    }
  }

  if (loading) return <p className="muted">Carregando…</p>;

  return (
    <div>
      <h1>Olá, {user?.name} 👋</h1>

      {activeLive && liveSnapshot ? (
        <div className="card">
          <div className="space-between">
            <h2 style={{ margin: 0 }}>LIVE ATUAL</h2>
            <span className={`badge ${activeLive.status === "live" ? "badge-live" : "badge-paused"}`}>
              <span className="dot" /> {activeLive.status === "live" ? "CONECTADA" : "PAUSADA"}
            </span>
          </div>
          <div className="scores-row">
            {liveSnapshot.teams.map((t) => (
              <div className="card score-card" key={t.id}>
                <div className="team-name" style={{ color: t.color || undefined }}>{t.name}</div>
                {t.image_url && <img src={t.image_url} alt={t.name} />}
                <div className="points">{liveSnapshot.scores[String(t.id)] ?? 0}</div>
              </div>
            ))}
          </div>
          <div className="row">
            <button className="btn btn-primary" onClick={() => navigate(`/app/battles/${activeLive ? battles.find((b) => b.name === activeLive.battle_name)?.id : ""}`)}>
              ABRIR CONTROLE
            </button>
            <a className="btn" href={`/overlay/${activeLive.public_id}`} target="_blank" rel="noreferrer">
              ABRIR OVERLAY
            </a>
            <button className="btn" onClick={() => copyOverlayUrl(activeLive.public_id)}>
              COPIAR LINK
            </button>
          </div>
        </div>
      ) : (
        <div className="card empty">
          <p style={{ fontSize: 17, marginBottom: 4 }}>Nenhuma live no ar.</p>
          <p className="muted">Escolha uma battle e clique em <strong>INICIAR LIVE</strong> para começar.</p>
        </div>
      )}

      <div className="space-between mt">
        <h2>Minhas Battles</h2>
        <div className="row">
          <button className="btn" onClick={useDemoTemplate}>🎁 Usar template demo</button>
          <Link to="/app/battles/new" className="btn btn-primary">+ Criar Battle</Link>
        </div>
      </div>

      {battles.length === 0 ? (
        <div className="card empty">
          <p style={{ fontSize: 18, margin: "4px 0" }}>Bem-vindo ao Live Battle 👋</p>
          <p className="muted">Crie sua primeira batalha — ou comece pelo template demo.</p>
          <div className="row mt" style={{ justifyContent: "center" }}>
            <Link to="/app/battles/new" className="btn btn-primary">CRIAR BATALHA</Link>
            <button className="btn" onClick={useDemoTemplate}>USAR TEMPLATE DEMO</button>
          </div>
        </div>
      ) : (

        <div className="battle-grid">
          {battles.map((b) => (
            <div className="card battle-card" key={b.id} onClick={() => navigate(`/app/battles/${b.id}`)}>
              <b>{b.name}</b>
              <div className="vs-row">
                {b.teams.slice(0, 2).map((t, i) => (
                  <div className="vs-team" key={t.id}>
                    {t.image_url && <img src={t.image_url} alt={t.name} />}
                    <div style={{ fontSize: 13, marginTop: 6 }}>{t.name}</div>
                  </div>
                ))}
                {b.teams.length === 2 && b.teams[0] && b.teams[1] ? <span className="vs">VS</span> : null}
              </div>
              <p className="muted" style={{ fontSize: 12, marginTop: 10 }}>
                {b.gift_rules.length} gift rules · {b.teams.length} equipes
              </p>
            </div>
          ))}
        </div>
      )}

      <div className="card mt">
        <h3 style={{ marginTop: 0 }}>🎁 COMO FUNCIONA — cada presente é um voto</h3>
        <div className="stats" style={{ gridTemplateColumns: "repeat(auto-fit, minmax(160px, 1fr))" }}>
          {[
            "1️⃣ Crie sua Battle",
            "2️⃣ Configure as equipes",
            "3️⃣ Defina os Gifts",
            "4️⃣ Inicie sua LIVE",
            "5️⃣ Cada presente enviado vira pontos para uma equipe",
            "6️⃣ O placar aparece em tempo real no overlay",
          ].map((step) => (
            <div className="stat" key={step} style={{ fontSize: 13 }}>
              <span style={{ textTransform: "none", letterSpacing: 0 }}>{step}</span>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
