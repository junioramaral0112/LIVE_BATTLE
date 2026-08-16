"""
Testes de persistência: o estado sobrevive a restart (rebuild) e o
histórico fica preservado.
"""
from app.database import SessionLocal
from app.services.live_service import manager
from helpers import simulate


def test_state_rebuild_after_restart(client, demo_headers, demo_battle, live_public_id):
    # Votos registrados
    simulate(client, demo_headers, live_public_id, "Rose", username="a")
    simulate(client, demo_headers, live_public_id, "Capybara", username="b")

    # "Restart": limpa o estado quente e reconstrói a partir do banco
    manager._states.clear()
    with SessionLocal() as db:
        manager.rebuild_all(db)

    snap = client.get(f"/api/public/lives/{live_public_id}").json()
    assert snap["total_points"] == 55
    assert snap["total_gifts"] == 2
    assert [t["username"] for t in snap["top_supporters"]] == ["b", "a"]


def test_scores_survive_full_restart_cycle(client, demo_headers, demo_battle, live_public_id):
    simulate(client, demo_headers, live_public_id, "Galaxy", username="maria")

    # Simula queda + religamento do processo: estado some da memória,
    # mas as sessions ativas são reconstruídas do banco.
    manager._states.clear()
    with SessionLocal() as db:
        manager.rebuild_all(db)

    snap = client.get(f"/api/public/lives/{live_public_id}").json()
    assert snap["total_points"] == 750
    assert snap["top_supporters"][0]["username"] == "maria"


def test_reset_deletes_votes_but_keeps_session(client, demo_headers, demo_battle, live_public_id):
    simulate(client, demo_headers, live_public_id, "Rose", username="a")
    client.post(f"/api/lives/{live_public_id}/reset", headers=demo_headers)

    snap = client.get(f"/api/public/lives/{live_public_id}").json()
    assert snap["total_points"] == 0

    # A session continua ativa e a mesma
    assert snap["session"]["status"] == "live"
    assert snap["session"]["public_id"] == live_public_id


def test_finish_preserves_history(client, demo_headers, demo_battle, live_public_id):
    simulate(client, demo_headers, live_public_id, "Rose", username="a")
    simulate(client, demo_headers, live_public_id, "TikTok", username="b")
    client.post(f"/api/lives/{live_public_id}/finish", headers=demo_headers)

    # Histórico continua acessível depois de finalizar
    entry = client.get(f"/api/history/{live_public_id}", headers=demo_headers).json()
    assert entry["status"] == "ended"
    assert entry["total_points"] == 10
    assert entry["team_scores"] == {"Lula": 5, "Bolsonaro": 5}

    # E o estado final fica gravado na session
    status = client.get(f"/api/lives/{live_public_id}", headers=demo_headers).json()
    assert status["session"]["status"] == "ended"
