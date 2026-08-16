import { Link } from "react-router-dom";
import { useAuth } from "../auth";

const features = [
  { icon: "🎁", title: "GIFT = VOTO", desc: "Espectadores votam enviando presentes na live. Nada de cliques ou enquetes — a ação real da audiência vira placar." },
  { icon: "⚡", title: "Tempo real", desc: "Overlay com WebSocket: snapshot ao conectar, atualização instantânea e reconexão automática com backoff." },
  { icon: "🏆", title: "Ranking de apoiadores", desc: "Top 3 da live com pontos e gifts acumulados, atualizado a cada voto." },
  { icon: "🧩", title: "Gift Rules", desc: "Você define quais presentes votam em qual equipe e quantos pontos valem. Tudo editável no dashboard." },
  { icon: "📜", title: "Histórico completo", desc: "Cada live vira uma sessão: placar final, duração, top supporters, gifts/min e pontos/min." },
  { icon: "🎨", title: "Overlay premium", desc: "Pronto para OBS e TikTok LIVE Studio via fonte de navegador. Placar, barra, efeitos e último gift." },
];

const plans = [
  {
    name: "Creator",
    price: "R$ 19,90",
    period: "/mês",
    items: ["Battles ilimitadas", "Templates básicos", "Overlay profissional", "Ranking ao vivo", "Gift Rules", "Histórico das lives", "Personalização básica"],
    highlight: false,
  },
  {
    name: "Pro",
    price: "R$ 49,90",
    period: "/mês",
    items: ["Tudo do Creator", "Mais templates", "Personalização avançada", "Múltiplas battles simultâneas", "Analytics por live", "Efeitos avançados", "Recursos premium"],
    highlight: true,
  },
];

export default function Landing() {
  const { user } = useAuth();

  return (
    <div>
      <header className="navbar">
        <span className="brand">⚡ LIVE <span>BATTLE</span></span>
        <nav className="row">
          {user ? (
            <Link to="/app" className="btn btn-primary">Abrir Dashboard</Link>
          ) : (
            <>
              <Link to="/login" className="btn">Entrar</Link>
              <Link to="/register" className="btn btn-primary">Criar conta grátis</Link>
            </>
          )}
        </nav>
      </header>

      <section className="hero">
        <h1>Eventos da live viram jogo.</h1>
        <p>
          O <strong>Live Battle</strong> é uma engine de interação para transmissões ao vivo.
          O primeiro jogo: <strong style={{ color: "#34d399" }}>GIFT = VOTO</strong> — cada presente
          enviado pelo espectador vale pontos para a equipe escolhida, em tempo real.
        </p>
        <div className="row" style={{ justifyContent: "center" }}>
          <Link to="/register" className="btn btn-primary" style={{ padding: "14px 26px", fontSize: 16 }}>
            Começar agora
          </Link>
          <Link to="/login" className="btn" style={{ padding: "14px 26px", fontSize: 16 }}>
            Já tenho conta
          </Link>
        </div>
      </section>

      <div className="container">
        <div className="features">
          {features.map((f) => (
            <div className="card feature" key={f.title}>
              <div style={{ fontSize: 26 }}>{f.icon}</div>
              <h3>{f.title}</h3>
              <p>{f.desc}</p>
            </div>
          ))}
        </div>

        <h2 className="center">Planos</h2>
        <div className="pricing">
          {plans.map((p) => (
            <div className={`card price ${p.highlight ? "highlight" : ""}`} key={p.name}>
              <h3>{p.name}</h3>
              <div className="amount">{p.price}<span className="muted" style={{ fontSize: 14 }}>{p.period}</span></div>
              <ul>
                {p.items.map((i) => <li key={i}>✓ {i}</li>)}
              </ul>
            </div>
          ))}
        </div>
        <p className="center muted" style={{ paddingBottom: 60 }}>
          A cobrança será habilitada em breve — a arquitetura já está preparada para assinaturas.
        </p>
      </div>
    </div>
  );
}
