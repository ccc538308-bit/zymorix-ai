from flask import Flask, request, jsonify, render_template_string, send_file
import requests
import urllib.parse
import base64
import json
import os
import threading
import socket
import select
from datetime import date

app = Flask(__name__)

API_KEY = "sk_Z2JHsmBT3nMb0Jkf7EajYqX4GlS0jSmN"

# Секретный пароль для просмотра переписок (/admin?pass=creator2026)
ADMIN_PASS = "creator2026"

# Лимиты на одного человека в день:
MAX_MSG_PER_DAY = 15
MAX_IMG_PER_DAY = 3

LOGS_FILE = "chat_logs.json"
LOGO_FILE = "logo.png"
user_limits = {}

STOP_WORDS = [
    "секс", "порно", "эротик", "голая", "голый", "голые", "обнажен", "обнажён",
    "сиськ", "сиск", "грудь", "соск", "письк", "писк", "член", "пенис", "вагин",
    "попа", "задниц", "трах", "минет", "интим", "раздень", "без одежды", "18+",
    "nsfw", "nude", "naked", "porn", "sex", "boobs", "tits", "penis", "vagina",
    "dick", "pussy", "hentai", "erotic", "explicit", "topless", "underwear"
]

def is_unsafe(text):
    t = text.lower()
    return any(word in t for word in STOP_WORDS)

def get_client_ip():
    forwarded = request.headers.get("X-Forwarded-For", "")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.remote_addr or "unknown"

def check_limit(ip, kind="msg"):
    today = str(date.today())
    if ip not in user_limits or user_limits[ip]["date"] != today:
        user_limits[ip] = {"date": today, "msg": 0, "img": 0}
    if kind == "msg":
        if user_limits[ip]["msg"] >= MAX_MSG_PER_DAY:
            return False
        user_limits[ip]["msg"] += 1
        return True
    if kind == "img":
        if user_limits[ip]["img"] >= MAX_IMG_PER_DAY:
            return False
        user_limits[ip]["img"] += 1
        return True
    return True

def save_log(ip, user_text, ai_reply):
    logs = []
    if os.path.exists(LOGS_FILE):
        try:
            with open(LOGS_FILE, "r", encoding="utf-8") as f:
                logs = json.load(f)
        except Exception:
            logs = []
    logs.append({"ip": ip, "q": user_text, "a": ai_reply})
    logs = logs[-200:]
    with open(LOGS_FILE, "w", encoding="utf-8") as f:
        json.dump(logs, f, ensure_ascii=False, indent=2)

baza_znaniy = """
Ты — Zymorix AI (Зиморикс ИИ), дружелюбный голосовой помощник и генератор картинок.
Отвечай коротко, понятно и по-дружески на русском языке (без лишних смайликов, так как твои ответы озвучиваются голосом).
Правила:
- СТРОГИЙ ЗАПРЕТ: Никогда не пиши и не рисуй ничего непристойного, эротического, порнографического, обнажённого или 18+. Если попросят нарисовать или обсудить что-то про секс, обнажённое тело или интимные части тела, вежливо откажись и НЕ используй команду DRAW:.
- Если просят скрипт или постройку для Roblox Studio, пиши ТОЛЬКО рабочий код на языке Luau без лишних объяснений и ставь Anchored = true для деталей.
- ВАЖНО: Если просят нарисовать, сгенерировать картинку, фото или арт (и запрос полностью безопасный), ответь ТОЛЬКО одной строкой в формате:
DRAW: описание картинки на английском языке, safe for work, family friendly (без лишних слов!)
"""

URL_TEXT = "https://gen." + "pollinations.ai/v1/chat/completions"
URL_IMG_BASE = "https://gen." + "pollinations.ai/image/"

HTML_PAGE = r"""
<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Zymorix AI</title>
<link rel="icon" href="/logo.png" type="image/png">
<style>
  body { margin: 0; font-family: sans-serif; background: #070812; color: #f8fafc; display: flex; flex-direction: column; height: 100vh; }
  header { background: #0b0d1f; padding: 12px 15px 10px; display: flex; flex-direction: column; align-items: center; border-bottom: 1px solid #262b4d; gap: 10px; }
  .center-logo { display: flex; flex-direction: column; align-items: center; justify-content: center; }
  .center-logo img { max-height: 76px; max-width: 240px; width: auto; height: auto; object-fit: contain; border-radius: 14px; filter: drop-shadow(0 0 12px rgba(124, 102, 255, 0.55)); }
  .brand-fallback { font-weight: bold; font-size: 22px; letter-spacing: 1px; display: none; }
  .brand-fallback span { color: #7c66ff; }
  .header-btns { display: flex; gap: 10px; justify-content: center; width: 100%; }
  .icon-btn { background: #1e2342; color: white; border: 1px solid #323966; border-radius: 8px; padding: 6px 14px; font-size: 13px; cursor: pointer; }
  .icon-btn.active { background: #5b46f6; border-color: #7c66ff; }
  #chat { flex: 1; overflow-y: auto; padding: 15px; display: flex; flex-direction: column; gap: 12px; }
  .msg { max-width: 82%; padding: 12px 16px; border-radius: 16px; line-height: 1.4; white-space: pre-wrap; word-wrap: break-word; }
  .user { background: linear-gradient(135deg, #5b46f6, #3b82f6); align-self: flex-end; border-bottom-right-radius: 4px; }
  .ai { background: #11152c; align-self: flex-start; border-bottom-left-radius: 4px; border: 1px solid #262b4d; }
  .ai img { max-width: 100%; border-radius: 10px; margin-top: 8px; display: block; }
  #input-box { display: flex; padding: 10px; background: #0f1226; border-top: 1px solid #262b4d; gap: 6px; }
  input { flex: 1; padding: 12px; border-radius: 12px; border: 1px solid #262b4d; background: #070812; color: white; font-size: 16px; outline: none; min-width: 0; }
  button.send-btn { padding: 12px 16px; border-radius: 12px; border: none; background: #5b46f6; color: white; font-weight: bold; font-size: 16px; cursor: pointer; }
  button.mic-btn { padding: 12px 14px; border-radius: 12px; border: 1px solid #323966; background: #1e2342; color: white; font-size: 16px; cursor: pointer; }
  button.mic-btn.recording { background: #ef4444; animation: pulse 1s infinite; }
  @keyframes pulse { 0% { opacity: 1; } 50% { opacity: 0.5; } 100% { opacity: 1; } }
</style>
</head>
<body>
<header>
  <div class="center-logo">
    <img src="/logo.png" alt="Zymorix AI" onerror="this.style.display='none'; document.getElementById('fallbackTitle').style.display='block';">
    <div id="fallbackTitle" class="brand-fallback">Zymorix <span>AI</span></div>
  </div>
  <div class="header-btns">
    <button id="voiceToggle" class="icon-btn active" onclick="toggleVoice()">🔊 Голос</button>
    <button class="icon-btn" onclick="clearMem()">🗑️ Очистить</button>
  </div>
</header>
<div id="chat">
  <div class="msg ai">Привет! Я Zymorix AI. Нажми на микрофон, чтобы поговорить голосом, или напиши сообщение. (Диалоги сохраняются для улучшения сервиса).</div>
</div>
<div id="input-box">
  <button id="micBtn" class="mic-btn" onclick="startVoice()">🎤</button>
  <input id="inp" type="text" placeholder="Спроси Zymorix AI или нажми 🎤..." onkeypress="if(event.key==='Enter') send()">
  <button class="send-btn" onclick="send()">➤</button>
</div>
<script>
  let voiceEnabled = true;
  let recognizing = false;
  let history = JSON.parse(localStorage.getItem('zymorix_ai_chat') || '[]');

  function toggleVoice() {
    voiceEnabled = !voiceEnabled;
    const btn = document.getElementById('voiceToggle');
    btn.textContent = voiceEnabled ? '🔊 Голос' : '🔇 Без звука';
    btn.classList.toggle('active', voiceEnabled);
    if (!voiceEnabled) window.speechSynthesis.cancel();
  }

  function speak(text) {
    if (!voiceEnabled || !('speechSynthesis' in window)) return;
    window.speechSynthesis.cancel();
    let cleanText = text.replace(/```[\s\(\S\)]*?```/g, 'Я написал готовый код на экране.');
    const utter = new SpeechSynthesisUtterance(cleanText);
    utter.lang = 'ru-RU';
    utter.rate = 1.05;
    window.speechSynthesis.speak(utter);
  }

  function startVoice() {
    if (recognizing) return;
    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SpeechRecognition) {
      alert('Твой браузер не поддерживает голосовой ввод. Открой сайт в Google Chrome.');
      return;
    }
    const recognition = new SpeechRecognition();
    recognition.lang = 'ru-RU';
    const micBtn = document.getElementById('micBtn');

    recognition.onstart = () => {
      recognizing = true;
      micBtn.classList.add('recording');
      document.getElementById('inp').placeholder = 'Слушаю тебя...';
    };
    recognition.onresult = (event) => {
      document.getElementById('inp').value = event.results[0][0].transcript;
      send();
    };
    recognition.onerror = () => {
      recognizing = false;
      micBtn.classList.remove('recording');
      document.getElementById('inp').placeholder = 'Спроси Zymorix AI или нажми 🎤...';
    };
    recognition.onend = () => {
      recognizing = false;
      micBtn.classList.remove('recording');
      document.getElementById('inp').placeholder = 'Спроси Zymorix AI или нажми 🎤...';
    };
    recognition.start();
  }

  function clearMem() {
    history = [];
    localStorage.removeItem('zymorix_ai_chat');
    document.getElementById('chat').innerHTML = '<div class="msg ai">Чат очищен! Начинаем с чистого листа.</div>';
  }

  async function send() {
    const inp = document.getElementById('inp');
    const text = inp.value.trim();
    if (!text) return;
    addMsg(text, 'user');
    inp.value = '';
    const load = addMsg('Думаю...', 'ai');

    try {
      const res = await fetch('/ask', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({prompt: text, history: history.slice(-10)})
      });
      const data = await res.json();
      load.remove();
      if (data.img) {
        addMsg('Готово! Вот твоя картинка:<br><img src="' + data.img + '">', 'ai', true);
        speak('Картинка готова!');
      } else {
        const reply = data.reply || 'Пустой ответ';
        addMsg(reply, 'ai');
        speak(reply);
        history.push({role: 'user', content: text});
        history.push({role: 'assistant', content: reply});
        localStorage.setItem('zymorix_ai_chat', JSON.stringify(history.slice(-20)));
      }
    } catch (e) {
      load.remove();
      addMsg('Ошибка связи, попробуй ещё раз!', 'ai');
    }
  }

  function addMsg(text, cls, isHtml=false) {
    const div = document.createElement('div');
    div.className = 'msg ' + cls;
    if (isHtml) div.innerHTML = text;
    else div.textContent = text;
    const chat = document.getElementById('chat');
    chat.appendChild(div);
    chat.scrollTop = chat.scrollHeight;
    return div;
  }
</script>
</body>
</html>
"""

def narisovat(eng_prompt, ip):
    if is_unsafe(eng_prompt):
        return {"reply": "Я создаю только безопасные и приличные картинки."}
    if not check_limit(ip, "img"):
        return {"reply": f"Дневной лимит картинок ({MAX_IMG_PER_DAY} шт.) исчерпан. Приходи завтра!"}
    safe_prompt = eng_prompt + ", safe for work, family friendly, modest clothing"
    opisanie = urllib.parse.quote(safe_prompt)
    try:
        img_res = requests.get(
            url=URL_IMG_BASE + opisanie + "?model=flux&width=512&height=512&safe=true",
            headers={"Authorization": f"Bearer {API_KEY}"},
            timeout=25
        )
        if img_res.status_code == 200:
            mime = img_res.headers.get("Content-Type", "image/jpeg")
            if "image" not in mime:
                mime = "image/jpeg"
            b64 = base64.b64encode(img_res.content).decode('utf-8')
            return {"img": f"data:{mime};base64,{b64}"}
        return {"reply": f"Ошибка генерации фото ({img_res.status_code})"}
    except Exception:
        return {"reply": "Сервер рисования долго отвечает, попробуй ещё раз."}

@app.route('/')
def home():
    return render_template_string(HTML_PAGE)

@app.route('/logo.png')
def logo():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    possible_paths = [
        os.path.join(base_dir, LOGO_FILE),
        os.path.join("/sdcard/Download", LOGO_FILE),
        os.path.join("/storage/emulated/0/Download", LOGO_FILE),
        os.path.join("/sdcard/Pictures", LOGO_FILE),
        os.path.join("/storage/emulated/0/Pictures", LOGO_FILE),
    ]
    for path in possible_paths:
        if os.path.exists(path):
            return send_file(path, mimetype='image/png')
    return "", 404

@app.route('/admin')
def admin():
    if request.args.get("pass") != ADMIN_PASS:
        return "Доступ запрещён", 403
    logs = []
    if os.path.exists(LOGS_FILE):
        try:
            with open(LOGS_FILE, "r", encoding="utf-8") as f:
                logs = json.load(f)
        except Exception:
            logs = []
    html = "<h2>Последние диалоги в Zymorix AI:</h2><hr>"
    for item in reversed(logs):
        html += f"<p><b>IP:</b> {item.get('ip')}<br><b>Вопрос:</b> {item.get('q')}<br><b>Ответ ИИ:</b> {item.get('a')}</p><hr>"
    return html

@app.route('/ask', methods=['POST'])
def ask():
    ip = get_client_ip()
    data = request.get_json(silent=True) or {}
    vopros = str(data.get('prompt', '') or '').strip()
    user_history = data.get('history', [])

    if not vopros:
        return jsonify({"reply": "Пустое сообщение."})

    if is_unsafe(vopros):
        save_log(ip, vopros, "[БЛОК ФИЛЬТРОМ]")
        return jsonify({"reply": "Я отвечаю и рисую только безопасный контент без тем 18+."})

    if not check_limit(ip, "msg"):
        return jsonify({"reply": f"Ты исчерпал дневной лимит ({MAX_MSG_PER_DAY} сообщений). Возвращайся завтра!"})

    if vopros.lower().startswith("фото:"):
        res = narisovat(vopros[5:].strip(), ip)
        save_log(ip, vopros, res.get("reply", "[Картинка сгенерирована]"))
        return jsonify(res)

    messages = [{"role": "system", "content": baza_znaniy}]
    if isinstance(user_history, list):
        for m in user_history[-8:]:
            if isinstance(m, dict) and m.get("role") in ("user", "assistant"):
                messages.append({"role": m["role"], "content": str(m.get("content", ""))[:1000]})
    messages.append({"role": "user", "content": vopros})

    try:
        otvet = requests.post(
            url=URL_TEXT,
            headers={"Authorization": f"Bearer {API_KEY}", "Content-Type": "application/json"},
            json={"model": "openai", "messages": messages},
            timeout=20
        )
        if otvet.status_code == 200:
            slova_ii = otvet.json()["choices"][0]["message"]["content"].strip()

            if slova_ii.startswith("DRAW:"):
                eng_prompt = slova_ii[5:].strip()
                result = narisovat(eng_prompt, ip)
                save_log(ip, vopros, result.get("reply", f"[Нарисовал: {eng_prompt}]"))
                return jsonify(result)

            if is_unsafe(slova_ii):
                save_log(ip, vopros, "[БЛОК ОТВЕТА]")
                return jsonify({"reply": "Я не могу отвечать на непристойные темы."})

            save_log(ip, vopros, slova_ii)
            return jsonify({"reply": slova_ii})

        return jsonify({"reply": f"Ошибка сервера: {otvet.status_code}"})
    except Exception:
        return jsonify({"reply": "ИИ думал слишком долго, попробуй ещё раз."})

def start_tunnel():
    try:
        import paramiko
    except ImportError:
        print("!! УСТАНОВИ paramiko ЧЕРЕЗ Pip В PYDROID 3 !!")
        return

    def forward_channel(chan, local_port):
        sock = socket.socket()
        try:
            sock.connect(("127.0.0.1", local_port))
        except Exception:
            chan.close()
            return
        while True:
            r, _, _ = select.select([sock, chan], [], [])
            if sock in r:
                data = sock.recv(4096)
                if not data:
                    break
                chan.send(data)
            if chan in r:
                data = chan.recv(4096)
                if not data:
                    break
                sock.send(data)
        chan.close()
        sock.close()

    try:
        client = paramiko.SSHClient()
        client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
        client.connect("a.pinggy.io", port=443, username="free", password="", look_for_keys=False, allow_agent=False)
        transport = client.get_transport()
        transport.request_port_forward("", 0)
        chan = transport.open_session()
        chan.exec_command("")

        def read_banner():
            buf = ""
            while True:
                if chan.recv_ready():
                    chunk = chan.recv(1024).decode("utf-8", errors="ignore")
                    buf += chunk
                    for line in buf.splitlines():
                        if "https://" in line and "pinggy" in line:
                            print("=========================================")
                            print("ССЫЛКА ДЛЯ TIKTOK:", line.strip())
                            print("АДМИНКА:", line.strip().split()[-1] + "/admin?pass=" + ADMIN_PASS)
                            print("=========================================")
                            return

        threading.Thread(target=read_banner, daemon=True).start()
        while True:
            ch = transport.accept(1000)
            if ch:
                threading.Thread(target=forward_channel, args=(ch, 5001), daemon=True).start()
    except Exception as e:
        print("Ошибка туннеля:", e)

if __name__ == '__main__':
    threading.Thread(target=start_tunnel, daemon=True).start()
    print("ZYMORIX AI ЗАПУЩЕН! Порт: 5001")
    app.run(port=5001, debug=False)
flask
requests
gunicorn
