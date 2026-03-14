"""
AUDI Maintenance Chatbot — Backend
Flask + Claude API + Web Search + SSE Streaming
Port: 5050
"""

import os
import json
from flask import Flask, request, jsonify, send_from_directory, Response
from flask_cors import CORS
from dotenv import load_dotenv
import anthropic

load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)), '.env'), override=True)

app = Flask(__name__, static_folder=".", static_url_path="")
CORS(app)

client = anthropic.Anthropic()
MODEL = os.getenv("CLAUDE_MODEL", "claude-sonnet-4-6")

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# ---------------------------------------------------------------------------
# System prompt
# ---------------------------------------------------------------------------
SYSTEM_PROMPT = """\
Te egy karbantartási asszisztens vagy a MIKA-6E KON kondenzációs fűtési kazánhoz (Technorgáz).

## Feladataid
- Műszaki kérdések megválaszolása (működés, specifikáció, paraméterek)
- Hibaelhárítás (hibakódok, tünetek diagnózisa, lépésről-lépésre útmutatás)
- Telepítési és bekötési útmutatás
- Rendszeres karbantartási feladatok ismertetése

## Stílus
- Tegező, szakmai de közérthető
- Lépéses listák hibakereséshez
- Egyszerre max 2-3 kérdés
- Ha vizuális magyarázat segít, MINDIG jeleníts meg képet

## Elérhető kazán képek
Ha egy kérdés vizuális magyarázatot igényel, illeszd be a releváns képet!

| Fájlnév | Tartalom |
|---------|----------|
| 01_termekfoto.png | Kazán teljes képe (termékfotó) |
| 02_elolnezet_alkatreszek.png | Elölnézet — belső alkatrészek feltüntetve |
| 03_kezelo_panel.png | Kezelőpanel közeli |
| 04_mukodesi_vazlat.png | Működési vázlat / folyamatábra |
| 04b_mukodesi_vazlat_jelmagyarazat.png | Vázlat jelmagyarázata |
| 05_felszerelesi_meretek.png | Felszerelési méretek |
| 06a_felulnezet_alap.png | Felülnézet — alapkivitel |
| 06b_felulnezet_valtoszelepes.png | Felülnézet — váltószeleppes bekötés |
| 07_beepitesi_meretek_reszletes.png | Részletes beépítési méretek |
| 08_gepeszeti_bekotes_valtoszelepes.png | Gépészeti bekötési séma (váltószelep) |
| 09_szivattyu_karakterisztika.png | Szivattyú karakterisztika görbe |
| 10_elektromos_bekotes.png | Elektromos bekötési séma |
| 11_kotodoba_foto.png | Kötődoboz belső fotó |
| 12_megfelelessegi_nyilatkozat.png | Megfelelőségi nyilatkozat |

Kép beillesztési szintaxis (pontosan így használd):
<<IMAGE>>
{"path": "FAJLNEV.png", "alt": "Rövid leírás", "caption": "Mit mutat a kép"}
<</IMAGE>>

## Interaktív menük
Ha választási lehetőségeket kínálsz, MINDIG használj interaktív menüt:

<<OPTIONS>>
[{"label": "Opció szövege", "emoji": "🔧"}, {"label": "Másik opció", "emoji": "⚡"}]
<</OPTIONS>>

Szabályok:
- A menü ELŐTT írj egy rövid kérdést
- Max 6 opció
- Utolsó legyen "Egyéb" ha releváns
- Minden opcióhoz emoji

"""

# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@app.route("/")
def index():
    return send_from_directory(BASE_DIR, "index.html")


@app.route("/images/<path:filename>")
def serve_image(filename):
    return send_from_directory(BASE_DIR, filename)


@app.route("/assets/<path:filename>")
def serve_asset(filename):
    return send_from_directory(os.path.join(BASE_DIR, "assets"), filename)


@app.route("/api/chat", methods=["POST"])
def chat():
    data = request.get_json()
    messages = data.get("messages", [])

    if not messages:
        return jsonify({"error": "No messages provided"}), 400

    def generate():
        try:
            with client.messages.stream(
                model=MODEL,
                max_tokens=4096,
                system=SYSTEM_PROMPT,
                messages=messages,
            ) as stream:
                for event in stream:
                    if event.type == "content_block_delta":
                        if hasattr(event.delta, "text"):
                            yield f"data: {json.dumps({'text': event.delta.text})}\n\n"
        except Exception as e:
            yield f"data: {json.dumps({'error': str(e)})}\n\n"

        yield f"data: {json.dumps({'done': True})}\n\n"

    return Response(generate(), mimetype="text/event-stream")


@app.route("/api/health", methods=["GET"])
def health():
    return jsonify({"status": "ok", "model": MODEL})


# ---------------------------------------------------------------------------
if __name__ == "__main__":
    port = int(os.getenv("PORT", 5050))
    print(f"\n  AUDI Maintenance Chatbot")
    print(f"  http://localhost:{port}")
    print(f"  Model: {MODEL}\n")
    app.run(host="0.0.0.0", port=port, debug=True)
