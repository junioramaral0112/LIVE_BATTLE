"""Helpers compartilhados entre os módulos de teste."""


def create_battle(client, headers, name="Time Azul x Time Vermelho"):
    res = client.post(
        "/api/battles",
        headers=headers,
        json={
            "name": name,
            "team_a": {"name": "Azul", "color": "#3b82f6"},
            "team_b": {"name": "Vermelho", "color": "#ef4444"},
        },
    )
    assert res.status_code == 201, res.text
    return res.json()


def add_rule(client, headers, battle_id, team_id, gift_name, points):
    res = client.post(
        f"/api/battles/{battle_id}/gift-rules",
        headers=headers,
        json={"team_id": team_id, "gift_name": gift_name, "points": points},
    )
    assert res.status_code == 201, res.text
    return res.json()


def simulate(client, headers, public_id, gift_name, username="viewer1", quantity=1):
    return client.post(
        f"/api/lives/{public_id}/simulate",
        headers=headers,
        json={"gift_name": gift_name, "username": username, "quantity": quantity},
    )
