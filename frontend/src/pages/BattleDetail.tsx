import { useCallback, useEffect, useState, type FormEvent } from "react";
import { useParams } from "react-router-dom";
import { api, type Battle, type GiftRule, type Snapshot } from "../api";
import Modal from "../components/Modal";
import { useToast } from "../components/Toast";

type Tab = "live" | "rules" | "overlay";

export default function BattleDetail() {
  const { id } = useParams();
  const { show } = useToast();
  const [battle, setBattle] = useState<Battle | null>(null);
  const [tab, setTab] = useState<Tab>("live");
  const [liveId, setLiveId] = useState<string | null>(null);
  const [snap, setSnap] = useState<Snapshot | null>(null);
  const [confirmAction, setConfirmAction] = useState<"reset" | "finish" | null>(null);

  // Simulador
  const [simGift, setSimGift] = useState("Rose");
  const [simUser, setSimUser] = useState("demo_viewer");
  const [simQty, setSimQty] = useState(1);

  // Form de rule
  const [ruleForm, setRuleForm] = useState({ team_id: 0, gift_name: "", points: 5, animation: "", sound: "" });
  const [editingRule, setEditingRule] = useState<GiftRule | null>(null);

  const loadBattle = useCallback(async () => {
    try {
      setBattle(await api<Battle>(`/api/battles/${id}`));
    } catch (err) {
      show(err instanceof Error ? err.message : "Erro ao carregar battle");
    }
  }, [id, show]);

  const loadLive = useCallback(async () => {
    if (!liveId) return;
    try {
      setSnap(await api<Snapshot>(`/api/lives/${liveId}`));
    } catch {
      /* live encerrada */
    }
  }, [liveId]);

  useEffect(() => {
    loadBattle();
  }, [loadBattle]);

  useEffect(() => {
    loadLive();
    const t = window.setInterval(loadLive, 2000);
    return () => window.clearInterval(t);
  }, [loadLive]);

  if (!battle) return <p className="muted">Carregando…</p>;

  const teamName = (teamId: number) => battle.teams.find((t) => t.id === teamId)?.name ?? "?";

  async function startLive() {
    try {
      const res = await api<{ public_id: string }>(`/api/battles/${battle!.id}/live/start`, { method: "POST" });
      setLiveId(res.public_id);
      show("Live iniciada! 🟢");
    } catch (err) {
      show(err instanceof Error ? err.message : "Erro ao iniciar live");
    }
  }

  async function liveAction(action: "pause" | "resume" | "reset" | "finish") {
    try {
      await api(`/api/lives/${liveId}/${action}`, { method: "POST" });
      setConfirmAction(null);
      show(action === "pause" ? "Live pausada" : action === "resume" ? "Live retomada" : action === "reset" ? "Placar zerado" : "Live finalizada");
      await loadLive();
      await loadBattle();
    } catch (err) {
      show(err instanceof Error ? err.message : "Erro na operação");
    }
  }

  async function simulate(e: FormEvent) {
    e.preventDefault();
    try {
      const res = await api<Snapshot>(`/api/lives/${liveId}/simulate`, {
        method: "POST",
        body: JSON.stringify({ gift_name: simGift || null, username: simUser, quantity: simQty }),
      });
      setSnap(res);
    } catch (err) {
      show(err instanceof Error ? err.message : "Erro ao simular");
    }
  }

  async function saveRule(e: FormEvent) {
    e.preventDefault();
    try {
      if (editingRule) {
        await api(`/api/gift-rules/${editingRule.id}`, {
          method: "PATCH",
          body: JSON.stringify({ ...ruleForm, gift_id: null, enabled: true, multiplier: 1.0 }),
        });
        show("Regra atualizada!");
      } else {
        await api(`/api/battles/${battle!.id}/gift-rules`, {
          method: "POST",
          body: JSON.stringify({ ...ruleForm, gift_id: null, enabled: true, multiplier: 1.0 }),
        });
        show("Regra criada!");
      }
      setEditingRule(null);
      setRuleForm({ team_id: battle!.teams[0]?.id ?? 0, gift_name: "", points: 5, animation: "", sound: "" });
      await loadBattle();
    } catch (err) {
      show(err instanceof Error ? err.message : "Erro ao salvar regra");
    }
  }

  async function deleteRule(rule: GiftRule) {
    try {
      await api(`/api/gift-rules/${rule.id}`, { method: "DELETE" });
      show("Regra removida");
      await loadBattle();
    } catch (err) {
      show(err instanceof Error ? err.message : "Erro ao remover");
    }
  }

  function copyOverlay() {
    if (!liveId) return;
    const url = `${window.location.origin}/overlay/${liveId}`;
    navigator.clipboard?.writeText(url).then(
      () => show("Link copiado!"),
      () => show(url),
    );
  }

  const overlayUrl = liveId ? `${window.location.origin}/overlay/${liveId}` : null;

  return (
    <div>
      <h1>{battle.name}</h1>
      <div className="tabs">
        <button className={`tab ${tab === "live" ? "active" : ""}`} onClick={() => setTab("live")}>🎛️ Controle da Live</button>
        <button className={`tab ${tab === "rules" ? "active" : ""}`} onClick={() => setTab("rules")}>🎁 Gift Rules</button>
        <button className={`tab ${tab === "overlay" ? "active" : ""}`} onClick={() => setTab("overlay")}>🖥️ Overlay</button>
      </div>

      {tab === "live" && (
        <div>
          {snap ? (
            <div className="card">
              <div className="space-between">
                <h2 style={{ margin: 0 }}>LIVE CONTROL</h2>
                <span className={`badge ${snap.session.status === "live" ? "badge-live" : snap.session.status === "paused" ? "badge-paused" : "badge-ended"}`}>
                  <span className="dot" /> {snap.session.status === "live" ? "ONLINE" : snap.session.status === "paused" ? "PAUSADA" : "ENCERRADA"}
                </span>
              </div>
              <div className="scores-row">
                {snap.teams.map((t) => (
                  <div className="card score-card" key={t.id}>
                    <div className="team-name" style={{ color: t.color || undefined }}>{t.name}</div>
                    {t.image_url && <img src={t.image_url} alt={t.name} />}
                    <div className="points">{snap.scores[String(t.id)] ?? 0}</div>
                    <div className="muted" style={{ fontSize: 12 }}>
                      {snap.votes[String(t.id)] ?? 0} votos · {snap.gift_rules?.filter((r) => r.team_id === t.id).length ?? 0} gifts
                    </div>
                  </div>
                ))}
              </div>

              {snap.last_gift && (
                <p className="muted">
                  Último gift: <b>@{String(snap.last_gift.username)}</b> enviou{" "}
                  <b>{String(snap.last_gift.gift_name)}</b> → +{String(snap.last_gift.points)} pts
                </p>
              )}

              <div className="row">
                {snap.session.status === "live" && (
                  <button className="btn" onClick={() => liveAction("pause")}>⏸ PAUSAR</button>
                )}
                {snap.session.status === "paused" && (
                  <button className="btn btn-primary" onClick={() => liveAction("resume")}>▶ RETOMAR</button>
                )}
                {snap.session.status !== "ended" && (
                  <>
                    <button className="btn btn-danger" onClick={() => setConfirmAction("reset")}>RESETAR</button>
                    <button className="btn btn-danger" onClick={() => setConfirmAction("finish")}>FINALIZAR LIVE</button>
                  </>
                )}
                {overlayUrl && (
                  <>
                    <a className="btn" href={overlayUrl} target="_blank" rel="noreferrer">🖥 ABRIR OVERLAY</a>
                    <button className="btn" onClick={copyOverlay}>COPIAR URL</button>
                  </>
                )}
              </div>
            </div>
          ) : (
            <div className="card empty">
              <p style={{ fontSize: 16 }}>Nenhuma live ativa nesta battle.</p>
              <button className="btn btn-primary" onClick={startLive}>🔴 INICIAR LIVE</button>
            </div>
          )}

          {snap && snap.session.status !== "ended" && (
            <div className="card mt">
              <h3 style={{ marginTop: 0 }}>Simular gift (testes/demo)</h3>
              <p className="muted" style={{ fontSize: 13 }}>
                Passa pelo mesmo pipeline dos eventos reais do TikTok — útil para testar o overlay sem live.
              </p>
              <form onSubmit={simulate} className="row">
                <input className="input" value={simGift} onChange={(e) => setSimGift(e.target.value)} placeholder="Nome do gift (ex.: Rose)" />
                <input className="input" value={simUser} onChange={(e) => setSimUser(e.target.value)} placeholder="Username" />
                <input className="input" type="number" min={1} value={simQty} onChange={(e) => setSimQty(Number(e.target.value))} style={{ width: 90 }} />
                <button className="btn btn-primary">Enviar gift</button>
              </form>
              <div className="row mt" style={{ gap: 6 }}>
                {["Rose", "Capybara", "Galaxy", "TikTok", "Doughnut", "Giraffe"].map((g) => (
                  <button key={g} className="btn btn-sm" type="button" onClick={() => setSimGift(g)}>{g}</button>
                ))}
              </div>
            </div>
          )}
        </div>
      )}

      {tab === "rules" && (
        <div>
          <div className="card">
            <h3 style={{ marginTop: 0 }}>{editingRule ? "Editar regra" : "Adicionar regra"}</h3>
            <form onSubmit={saveRule} className="row">
              <select className="input" value={ruleForm.team_id} onChange={(e) => setRuleForm({ ...ruleForm, team_id: Number(e.target.value) })}>
                {battle.teams.map((t) => (
                  <option key={t.id} value={t.id}>{t.name}</option>
                ))}
              </select>
              <input className="input" placeholder="Nome do gift no TikTok (ex.: Rose)" value={ruleForm.gift_name} onChange={(e) => setRuleForm({ ...ruleForm, gift_name: e.target.value })} required />
              <input className="input" type="number" min={0} placeholder="Pontos" value={ruleForm.points} onChange={(e) => setRuleForm({ ...ruleForm, points: Number(e.target.value) })} style={{ width: 110 }} />
              <select className="input" value={ruleForm.animation} onChange={(e) => setRuleForm({ ...ruleForm, animation: e.target.value })}>
                <option value="">Sem animação</option>
                <option value="explosion">Explosão</option>
                <option value="glow">Glow</option>
              </select>
              <button className="btn btn-primary">{editingRule ? "Salvar" : "Adicionar"}</button>
              {editingRule && <button className="btn" type="button" onClick={() => setEditingRule(null)}>Cancelar</button>}
            </form>
          </div>

          <div className="card">
            <table className="table">
              <thead>
                <tr>
                  <th>Gift</th><th>Lado</th><th>Pontos</th><th>Efeito</th><th style={{ textAlign: "right" }}>Ações</th>
                </tr>
              </thead>
              <tbody>
                {battle.gift_rules.map((r) => (
                  <tr key={r.id}>
                    <td>{r.gift_name ?? `ID ${r.gift_id}`}</td>
                    <td><b style={{ color: battle.teams.find((t) => t.id === r.team_id)?.color || undefined }}>{teamName(r.team_id)}</b></td>
                    <td>{r.points}</td>
                    <td>{r.animation ?? "—"}</td>
                    <td style={{ textAlign: "right" }}>
                      <button
                        className="btn btn-sm"
                        onClick={() => {
                          setEditingRule(r);
                          setRuleForm({ team_id: r.team_id, gift_name: r.gift_name ?? "", points: r.points, animation: r.animation ?? "", sound: r.sound ?? "" });
                        }}
                      >
                        Editar
                      </button>{" "}
                      <button className="btn btn-sm btn-danger" onClick={() => deleteRule(r)}>Remover</button>
                    </td>
                  </tr>
                ))}
                {battle.gift_rules.length === 0 && (
                  <tr><td colSpan={5} className="muted center">Nenhuma regra ainda — adicione acima.</td></tr>
                )}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {tab === "overlay" && (
        <div className="card">
          <h3 style={{ marginTop: 0 }}>URL do Overlay</h3>
          {overlayUrl ? (
            <>
              <div className="row">
                <input className="input" readOnly value={overlayUrl} style={{ flex: 1 }} />
                <button className="btn btn-primary" onClick={copyOverlay}>COPIAR URL</button>
                <a className="btn" href={overlayUrl} target="_blank" rel="noreferrer">ABRIR</a>
              </div>
              <p className="muted mt">
                <b>OBS Studio:</b> Adicionar fonte → Navegador → colar a URL (resolução 1920×1080).
                <br />
                <b>TikTok LIVE Studio:</b> use a fonte de navegador/página web quando o ambiente suportar.
                <br />
                O overlay é <b>somente leitura</b> — ninguém com o link consegue alterar o placar.
              </p>
            </>
          ) : (
            <p className="muted">
              Inicie uma live na aba <b>Controle da Live</b> para gerar a URL do overlay.
            </p>
          )}
        </div>
      )}

      {confirmAction && (
        <Modal title={confirmAction === "reset" ? "Resetar placar" : "Finalizar live"} onClose={() => setConfirmAction(null)}>
          <p>
            {confirmAction === "reset"
              ? "Isso zera o placar e os votos desta live. Tem certeza?"
              : "A live será encerrada e o resultado ficará no histórico. Tem certeza?"}
          </p>
          <div className="row">
            <button className="btn btn-danger" onClick={() => liveAction(confirmAction)}>
              Confirmar
            </button>
            <button className="btn" onClick={() => setConfirmAction(null)}>Cancelar</button>
          </div>
        </Modal>
      )}
    </div>
  );
}
