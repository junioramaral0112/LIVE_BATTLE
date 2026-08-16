import { useState, type FormEvent } from "react";
import { useNavigate } from "react-router-dom";
import { api, uploadImage, type Battle } from "../api";
import { useToast } from "../components/Toast";

const COLORS = ["#ef4444", "#22c55e", "#3b82f6", "#f59e0b", "#a855f7", "#ec4899", "#14b8a6"];

export default function CreateBattle() {
  const navigate = useNavigate();
  const { show } = useToast();
  const [name, setName] = useState("");
  const [teamA, setTeamA] = useState({ name: "", color: COLORS[0], image: "" });
  const [teamB, setTeamB] = useState({ name: "", color: COLORS[1], image: "" });
  const [loading, setLoading] = useState(false);

  async function handleUpload(file: File | null, setImage: (url: string) => void) {
    if (!file) return;
    try {
      const { url } = await uploadImage(file);
      setImage(url);
      show("Imagem enviada!");
    } catch (err) {
      show(err instanceof Error ? err.message : "Falha no upload");
    }
  }

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    setLoading(true);
    try {
      const battle = await api<Battle>("/api/battles", {
        method: "POST",
        body: JSON.stringify({
          name,
          team_a: { name: teamA.name, image_url: teamA.image || null, color: teamA.color },
          team_b: { name: teamB.name, image_url: teamB.image || null, color: teamB.color },
        }),
      });
      show(`Battle "${battle.name}" criada!`);
      navigate(`/app/battles/${battle.id}`);
    } catch (err) {
      show(err instanceof Error ? err.message : "Erro ao criar battle");
    } finally {
      setLoading(false);
    }
  }

  function teamFields(
    label: string,
    team: typeof teamA,
    setTeam: React.Dispatch<React.SetStateAction<typeof teamA>>,
  ) {
    return (
      <div className="card">
        <h3 style={{ marginTop: 0 }}>{label}</h3>
        <div className="field">
          <label>Nome</label>
          <input className="input" value={team.name} onChange={(e) => setTeam({ ...team, name: e.target.value })} required placeholder={`Equipe ${label}`} />
        </div>
        <div className="field">
          <label>Imagem (upload ou URL)</label>
          <div className="row">
            <input
              type="file"
              accept="image/*"
              onChange={(e) => handleUpload(e.target.files?.[0] || null, (url) => setTeam({ ...team, image: url }))}
              className="input"
              style={{ maxWidth: 260 }}
            />
            <input className="input" placeholder="https://…/imagem.png" value={team.image} onChange={(e) => setTeam({ ...team, image: e.target.value })} style={{ flex: 1 }} />
          </div>
          {team.image && <img src={team.image} alt={label} style={{ width: 72, height: 72, objectFit: "cover", borderRadius: 14 }} />}
        </div>
        <div className="field">
          <label>Cor</label>
          <div className="row">
            {COLORS.map((c) => (
              <button
                key={c}
                type="button"
                onClick={() => setTeam({ ...team, color: c })}
                style={{
                  width: 28, height: 28, borderRadius: 8, background: c, cursor: "pointer",
                  border: team.color === c ? "2px solid white" : "2px solid transparent",
                }}
              />
            ))}
          </div>
        </div>
      </div>
    );
  }

  return (
    <div>
      <h1>Criar Battle</h1>
      <form onSubmit={onSubmit}>
        <div className="field" style={{ maxWidth: 480 }}>
          <label>Nome da battle</label>
          <input className="input" value={name} onChange={(e) => setName(e.target.value)} required placeholder="Ex.: Time Azul x Time Vermelho" />
        </div>
        <div className="battle-grid" style={{ gridTemplateColumns: "repeat(auto-fit, minmax(320px, 1fr))" }}>
          {teamFields("Equipe A", teamA, setTeamA)}
          {teamFields("Equipe B", teamB, setTeamB)}
        </div>
        <div className="row mt">
          <button className="btn btn-primary" style={{ padding: "12px 28px" }} disabled={loading}>
            {loading ? "Criando…" : "CRIAR BATTLE"}
          </button>
        </div>
      </form>
    </div>
  );
}
