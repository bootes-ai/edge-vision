import asyncio, time
from fastapi import FastAPI, WebSocket
from fastapi.responses import HTMLResponse

app = FastAPI()

PAGE = """<html><body style="font-family:sans-serif">
<h3>WebSocket test</h3><pre id="o">connecting...</pre>
<script>
const ws = new WebSocket("ws://" + location.host + "/ws");
ws.onmessage = e => document.getElementById("o").textContent = e.data;
ws.onclose = () => document.getElementById("o").textContent += "\\nclosed";
</script></body></html>"""

@app.get("/")
def index():
    return HTMLResponse(PAGE)

@app.websocket("/ws")
async def ws(sock: WebSocket):
    await sock.accept()
    n = 0
    try:
        while True:
            n += 1
            await sock.send_json({"count": n, "time": round(time.time(), 1)})
            await asyncio.sleep(0.2)
    except Exception:
        pass
