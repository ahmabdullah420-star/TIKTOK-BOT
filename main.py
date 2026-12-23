import os, threading, time, requests, re
from flask import Flask

TOKEN = os.environ["BOT_TOKEN"]
API = f"https://api.telegram.org/bot{TOKEN}"
app = Flask(__name__)
HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}

@app.route("/")
def home():
    return "Bot is running"

def send(chat_id, text):
    requests.post(f"{API}/sendMessage", json={"chat_id": chat_id, "text": text})

def handle(chat_id, text):
    if text.startswith("/start"):
        send(chat_id, "TikTok ভিডিওর লিংক পাঠান, HD ভিডিও ডাউনলোড করে দিচ্ছি।")
        return
    m = re.search(r"https?://\S*tiktok\.com/\S+", text)
    if not m:
        send(chat_id, "সঠিক TikTok লিংক পাঠান।")
        return
    url = m.group(0)
    send(chat_id, "অপেক্ষা করুন, ডাউনলোড হচ্ছে...")
    try:
        data = {}
        for endpoint in ["https://tikwm.com/api/", "https://www.tikwm.com/api/"]:
            r = requests.post(endpoint, data={"url": url, "hd": 1}, headers=HEADERS, timeout=30)
            print(endpoint, r.status_code, r.text[:500], flush=True)
            try:
                data = r.json().get("data") or {}
            except Exception:
                data = {}
            if data:
                break
        video = data.get("hdplay") or data.get("play")
        if not video:
            send(chat_id, "ভিডিওটা পাওয়া যায়নি, অন্য লিংক দিয়ে চেষ্টা করুন।")
            return
        if video.startswith("/"):
            video = "https://tikwm.com" + video
        resp = requests.post(f"{API}/sendVideo", json={"chat_id": chat_id, "video": video, "caption": data.get("title", "")[:900]}, timeout=60)
        print("sendVideo:", resp.text[:500], flush=True)
        if not resp.json().get("ok"):
            send(chat_id, "ভিডিও পাঠাতে সমস্যা হয়েছে। এই লিংক থেকে নামিয়ে নিন:\n" + video)
    except Exception as e:
        print("ERROR:", repr(e), flush=True)
        send(chat_id, "সমস্যা হয়েছে, আবার চেষ্টা করুন।")

def poll():
    offset = None
    while True:
        try:
            r = requests.get(f"{API}/getUpdates", params={"timeout": 30, "offset": offset}, timeout=40).json()
            for u in r.get("result", []):
                offset = u["update_id"] + 1
                msg = u.get("message") or {}
                if msg.get("text"):
                    threading.Thread(target=handle, args=(msg["chat"]["id"], msg["text"])).start()
        except Exception as e:
            print("POLL ERROR:", repr(e), flush=True)
            time.sleep(3)

threading.Thread(target=poll, daemon=True).start()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 10000)))
