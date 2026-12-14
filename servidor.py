# Servidor-ponte do Ravokai Fighters (modo online).
# Ele só junta dois jogadores numa sala (código de 4 números) e repassa as mensagens de um para o outro.
# Não guarda nada e não roda a luta: quem calcula tudo é o celular do anfitrião.
import asyncio
import json
import os
import random

import websockets

salas = {}   # código -> {"host": conexão, "guest": conexão ou None}


async def enviar(ws, msg):
    try:
        await ws.send(json.dumps(msg))
    except Exception:
        pass


def novo_codigo():
    for _ in range(200):
        codigo = f"{random.randint(0, 9999):04d}"
        if codigo not in salas:
            return codigo
    return None


async def tratar(ws):
    sala = None
    papel = None
    try:
        async for texto in ws:
            try:
                m = json.loads(texto)
            except Exception:
                continue
            tipo = m.get("t")
            if tipo == "host" and sala is None:
                codigo = novo_codigo()
                if codigo is None:
                    await enviar(ws, {"t": "error", "msg": "Servidor cheio, tente de novo em instantes"})
                    continue
                salas[codigo] = {"host": ws, "guest": None}
                sala, papel = codigo, "host"
                await enviar(ws, {"t": "hosted", "code": codigo})
            elif tipo == "join" and sala is None:
                codigo = str(m.get("code", ""))
                s = salas.get(codigo)
                if s is None or s["guest"] is not None:
                    await enviar(ws, {"t": "error", "msg": "Sala não encontrada ou já cheia"})
                    continue
                s["guest"] = ws
                sala, papel = codigo, "guest"
                await enviar(ws, {"t": "joined"})
                await enviar(s["host"], {"t": "peer_joined"})
            elif tipo == "data" and sala is not None:
                s = salas.get(sala)
                if s:
                    outro = s["guest"] if papel == "host" else s["host"]
                    if outro is not None:
                        await enviar(outro, {"t": "data", "d": m.get("d")})
    finally:
        if sala is not None and sala in salas:
            s = salas.pop(sala)
            outro = s["guest"] if papel == "host" else s["host"]
            if outro is not None:
                await enviar(outro, {"t": "peer_left"})


async def main():
    porta = int(os.environ.get("PORT", "8765"))
    print("Servidor do Ravokai Fighters rodando na porta", porta)
    async with websockets.serve(tratar, "0.0.0.0", porta, ping_interval=20, ping_timeout=30):
        await asyncio.Future()


if __name__ == "__main__":
    asyncio.run(main())
