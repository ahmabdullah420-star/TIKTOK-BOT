import os, threading, time, requests
from flask import Flask

TOKEN = os.environ["BOT_TOKEN"]
API = f"https://api.telegram.org/bot{TOKEN}"
app = Flask(__name__)

@app.route("/")
def home():
    return "Bot is running"

def send(chat_id, text):
    requests.post(f"{API}/sendMessage", json={"chat_id": chat_id, "text": text})

def handle(chat_id, text):
    if text.startswith("/start"):
        send(chat_id, "TikTok ভিডিওর লিংক পাঠান, HD ভিডিও ডাউনলোড করে দিচ্ছি।")
        return
    if "tiktok.com" not in text:
        send(chat_id, "সঠিক TikTok লিংক পাঠান।")
        return
    send(chat_id, "অপেক্ষা করুন, ডাউনলোড হচ্ছে...")
    try:
        r = requests.post("https://www.tikwm.com/api/", data={"url": text.strip(), "hd": 1}, timeout=30).json()
        data = r.get("data") or {}
        video = data.get("hdplay") or data.get("play")
        if not video:
            send(chat_id, "ভিডিওটা পাওয়া যায়নি, অন্য লিংক দিয়ে চেষ্টা করুন।")
            return
        if video.startswith("/"):
            video = "https://www.tikwm.com" + video
        resp = requests.post(f"{API}/sendVideo", json={"chat_id": chat_id, "video": video, "caption": data.get("title", "")[:900]}, timeout=60)
        if not resp.json().get("ok"):
            send(chat_id, "ভিডিও পাঠাতে সমস্যা হয়েছে। এই লিংক থেকে নামিয়ে নিন:\n" + video)
    except Exception:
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
        except Exception:
            time.sleep(3)

threading.Thread(target=poll, daemon=True).start()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 10000)))
