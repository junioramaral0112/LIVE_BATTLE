import { useEffect, useState, type FormEvent } from "react";
import { api, uploadImage, type User } from "../api";
import { useAuth } from "../auth";
import { useToast } from "../components/Toast";

interface PlansResponse {
  current_plan: string;
  plans: Record<string, { name: string; price_monthly: string; features: string[] }>;
}

export default function Profile() {
  const { user, loading } = useAuth();
  const { show } = useToast();
  const [name, setName] = useState("");
  const [tiktok, setTiktok] = useState("");
  const [avatar, setAvatar] = useState("");
  const [plans, setPlans] = useState<PlansResponse | null>(null);
  const [ready, setReady] = useState(false);

  useEffect(() => {
    if (!user || ready) return;
    setName(user.name);
    setTiktok(user.tiktok_username ?? "");
    setAvatar(user.avatar_url ?? "");
    setReady(true);
  }, [user, ready]);

  useEffect(() => {
    api<PlansResponse>("/api/plans").then(setPlans).catch(() => {});
  }, []);

  async function save(e: FormEvent) {
    e.preventDefault();
    try {
      const updated = await api<User>("/api/profile", {
        method: "PATCH",
        body: JSON.stringify({ name, tiktok_username: tiktok || null, avatar_url: avatar || null }),
      });
      show(`Perfil atualizado! Username TikTok: @${updated.tiktok_username ?? "—"}`);
    } catch (err) {
      show(err instanceof Error ? err.message : "Erro ao salvar");
    }
  }

  async function onAvatar(file: File | null) {
    if (!file) return;
    try {
      const { url } = await uploadImage(file);
      setAvatar(url);
      show("Avatar enviado!");
    } catch (err) {
      show(err instanceof Error ? err.message : "Falha no upload");
    }
  }

  if (loading || !ready) return <p className="muted">Carregando…</p>;

  return (
    <div>
      <h1>Meu Perfil</h1>

      <div className="card">
        <form onSubmit={save}>
          <div className="row" style={{ alignItems: "flex-start" }}>
            {avatar && <img src={avatar} alt="Avatar" style={{ width: 84, height: 84, borderRadius: 20, objectFit: "cover" }} />}
            <div style={{ flex: 1, minWidth: 260 }}>
              <div className="field">
                <label>Nome</label>
                <input className="input" value={name} onChange={(e) => setName(e.target.value)} required minLength={2} />
              </div>
              <div className="field">
                <label>Username TikTok</label>
                <input className="input" value={tiktok} onChange={(e) => setTiktok(e.target.value)} placeholder="seu.username" />
                <p className="muted" style={{ fontSize: 12, margin: "4px 0 0" }}>
                  Usado pela engine para conectar na sua live. Deixe vazio para usar apenas o simulador.
                </p>
              </div>
              <div className="field">
                <label>Avatar</label>
                <div className="row">
                  <input type="file" accept="image/*" onChange={(e) => onAvatar(e.target.files?.[0] || null)} className="input" style={{ maxWidth: 260 }} />
                  <input className="input" placeholder="https://…/avatar.png" value={avatar} onChange={(e) => setAvatar(e.target.value)} style={{ flex: 1 }} />
                </div>
              </div>
              <button className="btn btn-primary">Salvar perfil</button>
            </div>
          </div>
        </form>
      </div>

      <div className="card">
        <h3 style={{ marginTop: 0 }}>Plano atual</h3>
        {plans ? (
          <div className="pricing">
            {Object.entries(plans.plans).map(([key, p]) => (
              <div className={`card price ${plans.current_plan === key ? "highlight" : ""}`} key={key}>
                <h3>{p.name}</h3>
                <div className="amount">{p.price_monthly}<span className="muted" style={{ fontSize: 14 }}>/mês</span></div>
                {plans.current_plan === key && (
                  <span className="badge badge-live">Plano atual</span>
                )}
                <ul>
                  {p.features.map((f) => <li key={f}>✓ {f}</li>)}
                </ul>
              </div>
            ))}
          </div>
        ) : (
          <p className="muted">Carregando planos…</p>
        )}
        <p className="muted" style={{ fontSize: 13 }}>
          A cobrança será habilitada em breve. A arquitetura já suporta planos e limites.
        </p>
      </div>
    </div>
  );
}
