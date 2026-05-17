import os
import time
import requests
from pathlib import Path
from dotenv import load_dotenv
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

# ===== Config =====
load_dotenv(Path(__file__).parent / ".env")

TOKEN = os.getenv("TELEGRAM_TOKEN")
API_BASE = "http://192.168.1.8:5000/quote"
TELEGRAM_API = f"https://api.telegram.org/bot{TOKEN}"

# ===== Session resiliente =====
session = requests.Session()

retries = Retry(
    total=5,
    backoff_factor=1,
    status_forcelist=[429, 500, 502, 503, 504],
    allowed_methods=["GET", "POST"]
)

adapter = HTTPAdapter(max_retries=retries)
session.mount("https://", adapter)

last_update_id = 0

print("🤖 Bot rodando... aguardando mensagens")

while True:
    try:
        # ===== Long polling =====
        resp = session.get(
            f"{TELEGRAM_API}/getUpdates",
            params={
                "offset": last_update_id + 1,
                "timeout": 30
            },
            timeout=35
        )
        data = resp.json()

        for update in data.get("result", []):
            last_update_id = update["update_id"]

            if "message" not in update:
                continue

            chat_id = update["message"]["chat"]["id"]
            text = update["message"].get("text", "").upper().strip()

            # ignora comandos
            if not text or text.startswith("/"):
                continue

            fii = text

            try:
                api_resp = session.get(
                    f"{API_BASE}/{fii}",
                    timeout=5
                ).json()

                preco = api_resp["data"]["regularMarketPrice"]
                nome = api_resp["data"]["shortName"]

                resposta = (
                    f"📊 *Cotação FII*\n"
                    f"🏷️ *Fundo:* {fii} - *{nome}*\n"
                    f"💰 *Preço: R$ {preco}*"
                )

            except Exception:
                resposta = f"❌ Não consegui obter a cotação de *{fii}*"

            session.post(
                f"{TELEGRAM_API}/sendMessage",
                data={
                    "chat_id": chat_id,
                    "text": resposta,
                    "parse_mode": "Markdown"
                },
                timeout=10
            )

    except requests.exceptions.RequestException as e:
        # não mata o bot
        print("Erro de rede:", e)
        time.sleep(5)
