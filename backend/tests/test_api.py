"""
Testes da API: autenticação, autorização, battles, gift rules, controle
da live, templates, upload e perfil.
"""
import io

from helpers import add_rule, create_battle, simulate


# ── Auth ──
def test_register_and_login(client):
    res = client.post(
        "/api/auth/register",
        json={"name": "Novo Usuário", "email": "novo@teste.com", "password": "senha1234"},
    )
    assert res.status_code == 201, res.text
    token = res.json()["token"]
    assert token

    # E-mail duplicado
    res2 = client.post(
        "/api/auth/register",
        json={"name": "Outro", "email": "novo@teste.com", "password": "senha1234"},
    )
    assert res2.status_code == 409

    # Login errado
    res3 = client.post(
        "/api/auth/login", json={"email": "novo@teste.com", "password": "errada123"}
    )
    assert res3.status_code == 401

    # Login certo + me
    res4 = client.post(
        "/api/auth/login", json={"email": "novo@teste.com", "password": "senha1234"}
    )
    token = res4.json()["token"]
    me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["name"] == "Novo Usuário"
    assert me.json()["plan"] == "creator"


def test_protected_routes_require_token(client):
    assert client.get("/api/battles").status_code == 401
    assert client.get("/api/history").status_code == 401
    assert client.get("/api/profile").status_code == 401
    assert client.get("/api/templates").status_code == 401
    assert client.get("/api/plans").status_code == 401


# ── Autorização: um usuário não acessa recursos de outro ──
def test_user_isolation(client, demo_headers, demo_battle, live_public_id):
    res = client.post(
        "/api/auth/register",
        json={"name": "Intruso", "email": "intruso@teste.com", "password": "senha1234"},
    )
    intruder = {"Authorization": f"Bearer {res.json()['token']}"}

    assert client.get(f"/api/battles/{demo_battle['id']}", headers=intruder).status_code == 404
    assert client.get(f"/api/lives/{live_public_id}", headers=intruder).status_code == 404
    assert (
        client.post(
            f"/api/lives/{live_public_id}/simulate",
            headers=intruder,
            json={"gift_name": "Rose"},
        ).status_code
        == 404
    )
    assert client.get(f"/api/history/{live_public_id}", headers=intruder).status_code == 404

    # Sem token → 401 (nem revela existência)
    assert client.get(f"/api/lives/{live_public_id}").status_code == 401


# ── Battles + Gift Rules ──
def test_create_battle_and_rules(client, demo_headers):
    battle = create_battle(client, demo_headers)
    assert len(battle["teams"]) == 2

    team_ids = [t["id"] for t in battle["teams"]]
    rule = add_rule(client, demo_headers, battle["id"], team_ids[0], "Rose", 7)
    assert rule["points"] == 7

    # Regra sem gift_id nem gift_name → 400
    res = client.post(
        f"/api/battles/{battle['id']}/gift-rules",
        headers=demo_headers,
        json={"team_id": team_ids[0], "points": 5},
    )
    assert res.status_code == 400

    # Editar regra
    res = client.patch(
        f"/api/gift-rules/{rule['id']}",
        headers=demo_headers,
        json={"team_id": team_ids[1], "gift_name": "Rose", "points": 99, "gift_id": None,
              "enabled": True, "animation": "glow", "sound": "big", "multiplier": 1.0},
    )
    assert res.status_code == 200
    assert res.json()["points"] == 99
    assert res.json()["team_id"] == team_ids[1]

    # Excluir
    assert client.delete(f"/api/gift-rules/{rule['id']}", headers=demo_headers).status_code == 204
    rules = client.get(f"/api/battles/{battle['id']}/gift-rules", headers=demo_headers).json()
    assert rules == []

    # Excluir battle
    assert client.delete(f"/api/battles/{battle['id']}", headers=demo_headers).status_code == 204
    assert client.get(f"/api/battles/{battle['id']}", headers=demo_headers).status_code == 404


# ── Templates ──
def test_templates_and_instantiate(client, demo_headers):
    templates = client.get("/api/templates", headers=demo_headers).json()
    slugs = [t["slug"] for t in templates]
    assert "lula-x-bolsonaro" in slugs

    res = client.post("/api/templates/lula-x-bolsonaro/instantiate", headers=demo_headers)
    assert res.status_code == 201, res.text
    battle = res.json()
    assert battle["name"] == "Lula x Bolsonaro"
    assert len(battle["teams"]) == 2
    assert len(battle["gift_rules"]) == 10

    # Template inexistente → 404
    assert client.post("/api/templates/nao-existe/instantiate", headers=demo_headers).status_code == 404


# ── Controle da live ──
def test_live_lifecycle(client, demo_headers, demo_battle, live_public_id):
    # start é idempotente enquanto ativa
    res = client.post(f"/api/battles/{demo_battle['id']}/live/start", headers=demo_headers)
    assert res.json()["public_id"] == live_public_id

    # pause → resume
    assert client.post(f"/api/lives/{live_public_id}/pause", headers=demo_headers).status_code == 200
    assert client.post(f"/api/lives/{live_public_id}/resume", headers=demo_headers).status_code == 200

    # reset zera
    simulate(client, demo_headers, live_public_id, "Rose")
    assert client.post(f"/api/lives/{live_public_id}/reset", headers=demo_headers).status_code == 200
    snap = client.get(f"/api/public/lives/{live_public_id}").json()
    assert snap["total_points"] == 0

    # finish encerra e bloqueia simulação
    assert client.post(f"/api/lives/{live_public_id}/finish", headers=demo_headers).status_code == 200
    res = simulate(client, demo_headers, live_public_id, "Rose")
    assert res.status_code == 400

    # start de novo (após finalizar) cria nova session
    res = client.post(f"/api/battles/{demo_battle['id']}/live/start", headers=demo_headers)
    assert res.json()["public_id"] != live_public_id


def test_history_and_summary(client, demo_headers, demo_battle, live_public_id):
    simulate(client, demo_headers, live_public_id, "Rose", username="joao")
    simulate(client, demo_headers, live_public_id, "Galaxy", username="maria")
    client.post(f"/api/lives/{live_public_id}/finish", headers=demo_headers)

    history = client.get("/api/history", headers=demo_headers).json()
    assert len(history) == 1
    entry = history[0]
    assert entry["total_gifts"] == 2
    assert entry["total_points"] == 755
    assert entry["status"] == "ended"
    assert entry["winner_team_name"] == "Lula"
    assert [t["username"] for t in entry["top_supporters"]] == ["maria", "joao"]
    assert entry["duration_seconds"] >= 1


# ── Upload ──
def test_upload_image(client, demo_headers):
    png_bytes = io.BytesIO(
        b"\x89PNG\r\n\x1a\n" + b"\x00" * 64
    )
    res = client.post(
        "/api/uploads",
        headers=demo_headers,
        files={"file": ("foto.png", png_bytes, "image/png")},
    )
    assert res.status_code == 200, res.text
    url = res.json()["url"]
    assert url.startswith("/uploads/")

    # Formato não permitido
    res = client.post(
        "/api/uploads",
        headers=demo_headers,
        files={"file": ("script.exe", io.BytesIO(b"MZ"), "application/octet-stream")},
    )
    assert res.status_code == 400


# ── Perfil e planos ──
def test_profile_and_plans(client, demo_headers):
    res = client.patch(
        "/api/profile",
        headers=demo_headers,
        json={"name": "Junior Pro", "tiktok_username": "@meu.streamer"},
    )
    assert res.status_code == 200
    assert res.json()["tiktok_username"] == "meu.streamer"

    plans = client.get("/api/plans", headers=demo_headers).json()
    assert set(plans["plans"].keys()) == {"creator", "pro"}  # sem Free, sem Agency
    assert plans["plans"]["creator"]["price_monthly"] == "R$ 19,90"
    assert plans["plans"]["pro"]["price_monthly"] == "R$ 49,90"


# ── Overlay público é somente leitura ──
def test_overlay_public_is_read_only(client, live_public_id):
    # Sem token: lê o estado público
    res = client.get(f"/api/public/lives/{live_public_id}")
    assert res.status_code == 200
    assert res.json()["type"] == "snapshot"

    # Sem token: NÃO consegue resetar/finalizar/simular (operações admin)
    assert client.post(f"/api/lives/{live_public_id}/reset").status_code == 401
    assert client.post(f"/api/lives/{live_public_id}/finish").status_code == 401
    assert client.post(f"/api/lives/{live_public_id}/simulate", json={}).status_code == 401
