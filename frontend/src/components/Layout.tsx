import { NavLink, Outlet, useNavigate } from "react-router-dom";
import { useAuth } from "../auth";

const links = [
  { to: "/app", label: "Dashboard", end: true },
  { to: "/app/history", label: "Histórico" },
  { to: "/app/profile", label: "Perfil" },
];

export default function Layout() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  return (
    <div>
      <header className="navbar">
        <NavLink to="/app" className="brand" style={{ textDecoration: "none" }}>
          ⚡ LIVE <span>BATTLE</span>
        </NavLink>
        <nav className="row" style={{ gap: 4 }}>
          {links.map((l) => (
            <NavLink
              key={l.to}
              to={l.to}
              end={l.end}
              className="btn btn-sm"
              style={({ isActive }) => ({
                borderColor: isActive ? "var(--accent)" : "var(--border)",
              })}
            >
              {l.label}
            </NavLink>
          ))}
          <span className="muted" style={{ fontSize: 13, marginLeft: 8 }}>
            {user?.name}
          </span>
          <button
            className="btn btn-sm"
            onClick={() => {
              logout();
              navigate("/login");
            }}
          >
            Sair
          </button>
        </nav>
      </header>
      <main className="container">
        <Outlet />
      </main>
    </div>
  );
}
