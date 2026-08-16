"""
Testes do Vote Engine: acumulação de votos, ranking, snapshot e isolamento.
"""
from helpers import add_rule, create_battle, simulate


# ── TESTE 3: Acumulação de votos ──
def test_vote_accumulation(client, demo_headers, demo_battle, live_public_id):
    team_ids = sorted(t["id"] for t in demo_battle["teams"])
    lula, bolso = team_ids

    assert simulate(client, demo_headers, live_public_id, "Rose", username="a").status_code == 200
    assert simulate(client, demo_headers, live_public_id, "Rose", username="b").status_code == 200
    assert simulate(client, demo_headers, live_public_id, "TikTok", username="c").status_code == 200

    snap = client.get(f"/api/public/lives/{live_public_id}").json()
    # Rose=5 (Lula), TikTok=5 (Bolsonaro)
    assert snap["scores"][str(lula)] == 10
    assert snap["scores"][str(bolso)] == 5
    assert snap["total_points"] == 15
    assert snap["total_gifts"] == 3


def test_unknown_gift_does_not_score(client, demo_headers, demo_battle, live_public_id):
    res = simulate(client, demo_headers, live_public_id, "Presente Inexistente")
    assert res.status_code == 200
    snap = res.json()
    assert snap["total_points"] == 0
    assert snap["total_gifts"] == 0


def test_combo_simulation_multiplies(client, demo_headers, demo_battle, live_public_id):
    team_ids = sorted(t["id"] for t in demo_battle["teams"])
    lula = team_ids[0]
    simulate(client, demo_headers, live_public_id, "Rose", quantity=10)
    snap = client.get(f"/api/public/lives/{live_public_id}").json()
    assert snap["scores"][str(lula)] == 50
    assert snap["total_gifts"] == 10


# ── TESTE 4: Acumulação de ranking ──
def test_ranking_accumulation(client, demo_headers, demo_battle, live_public_id):
    simulate(client, demo_headers, live_public_id, "Rose", username="joao")
    simulate(client, demo_headers, live_public_id, "Galaxy", username="maria")  # 750
    simulate(client, demo_headers, live_public_id, "Rose", username="pedro")

    snap = client.get(f"/api/public/lives/{live_public_id}").json()
    top = snap["top_supporters"]
    assert [t["username"] for t in top] == ["maria", "joao", "pedro"]
    assert top[0]["points"] == 750


def test_ranking_with_less_than_3_users(client, demo_headers, demo_battle, live_public_id):
    """TESTE 8: ranking com menos de 3 usuários retorna exatamente os existentes."""
    simulate(client, demo_headers, live_public_id, "Rose", username="solo")
    snap = client.get(f"/api/public/lives/{live_public_id}").json()
    top = snap["top_supporters"]
    assert len(top) == 1
    assert top[0]["username"] == "solo"


def test_same_user_accumulates_points(client, demo_headers, demo_battle, live_public_id):
    simulate(client, demo_headers, live_public_id, "Rose", username="fiel")
    simulate(client, demo_headers, live_public_id, "Capybara", username="fiel")  # 50
    snap = client.get(f"/api/public/lives/{live_public_id}").json()
    assert snap["top_supporters"][0] == {
        "username": "fiel",
        "points": 55,
        "gifts": 2,
        "avatar": None,
    }


# ── TESTE 5: Snapshot inicial ──
def test_snapshot_contains_full_state(client, demo_headers, demo_battle, live_public_id):
    simulate(client, demo_headers, live_public_id, "Rose", username="a")
    snap = client.get(f"/api/public/lives/{live_public_id}").json()
    assert snap["type"] == "snapshot"
    assert snap["session"]["battle_name"] == "Lula x Bolsonaro"
    assert len(snap["teams"]) == 2
    assert set(snap["scores"].keys()) == {str(t["id"]) for t in demo_battle["teams"]}
    assert "gift_rules" in snap
    assert len(snap["gift_rules"]) == 10


# ── Isolamento entre battles (TESTE 12 do spec final) ──
def test_battles_do_not_interfere(client, demo_headers, demo_battle):
    other = create_battle(client, demo_headers, "Dragão x Fênix")
    other_teams = other["teams"]
    add_rule(client, demo_headers, other["id"], other_teams[0]["id"], "Rose", 5)

    # Live na battle demo
    res = client.post(f"/api/battles/{demo_battle['id']}/live/start", headers=demo_headers)
    demo_live = res.json()["public_id"]
    # Live na outra battle
    res = client.post(f"/api/battles/{other['id']}/live/start", headers=demo_headers)
    other_live = res.json()["public_id"]

    # Voto na outra battle
    simulate(client, demo_headers, other_live, "Rose", username="x")

    # A battle demo não pode ter sido afetada
    snap_demo = client.get(f"/api/public/lives/{demo_live}").json()
    assert snap_demo["total_points"] == 0
    snap_other = client.get(f"/api/public/lives/{other_live}").json()
    assert snap_other["total_points"] == 5
