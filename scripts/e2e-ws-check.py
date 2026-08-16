"""
Live Battle — verificação E2E do WebSocket do overlay (TESTE 7 e 8).

Conecta, recebe snapshot, responde ping, desconecta e RECONECTA —
confirmando que a reconexão entrega novamente o snapshot com o estado atual.
"""
import asyncio
import json
import os
import sys

import websockets

BASE = "ws://localhost:8000"


def load_state() -> str:
    state_path = os.path.join(os.environ.get("TEMP", "/tmp"), "livebattle_e2e.json")
    with open(state_path, encoding="utf-8-sig") as f:
        state = json.load(f)
    return state["public_id"]


async def connect_once(public_id: str, label: str) -> dict:
    async with websockets.connect(f"{BASE}/ws/overlay/{public_id}") as ws:
        snapshot = json.loads(await asyncio.wait_for(ws.recv(), timeout=10))
        assert snapshot["type"] == "snapshot", snapshot
        # Heartbeat: responde ping com pong
        try:
            msg = await asyncio.wait_for(ws.recv(), timeout=1.5)
            if isinstance(msg, str):
                data = json.loads(msg)
                if data.get("type") == "ping":
                    await ws.send("pong")
        except asyncio.TimeoutError:
            pass
        print(f"[{label}] snapshot ok: battle={snapshot['session']['battle_name']} "
              f"total_points={snapshot['total_points']}")
        return snapshot


async def main() -> None:
    public_id = load_state()
    print(f"public_id: {public_id}")

    # TESTE 7 — conectar e desconectar
    first = await connect_once(public_id, "1a conexao")
    await asyncio.sleep(0.3)  # desconexão limpa

    # TESTE 8 — reconectar recebe snapshot com o estado atual
    second = await connect_once(public_id, "reconexao")
    assert second["total_points"] == first["total_points"], (
        f"Divergência no estado após reconexão: {first['total_points']} != {second['total_points']}"
    )
    print("TESTE 7/8 - WS conectou, desconectou e reconectou com o mesmo estado: OK")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except Exception as exc:  # noqa: BLE001
        print(f"FALHOU: {exc}")
        sys.exit(1)
