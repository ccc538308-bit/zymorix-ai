from flask import Flask, request, jsonify, render_template_string, send_file, session, redirect
from werkzeug.security import generate_password_hash, check_password_hash
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import random
import requests
import urllib.parse
import base64
import json
import os
import ast
import operator
from datetime import date, timedelta

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "zymorix_super_secret_key_2026")
app.permanent_session_lifetime = timedelta(days=30)
http = requests.Session()

APP_VERSION = "2.5"
SESSION_KEY = f"zy_user_{APP_VERSION}"

DEV_EMAIL = "ccc538308@gmail.com"
ADMIN_PASS = "creator2026"
SMTP_EMAIL = "ccc538308@gmail.com"
SMTP_APP_PASSWORD = "ВСТАВЬТЕ_СЮДА_16_БУКВ_ОТ_GOOGLE"

API_KEY = "sk_Z2JHsmBT3nMb0Jkf7EajYqX4GlS0jSmN"
MAX_MSG_PER_DAY = 10
MAX_IMG_PER_DAY = 3

LOGS_FILE = "chat_logs.json"
USERS_FILE = "users.json"
LIMITS_FILE = "limits.json"
LOGO_FILE = "logo.png"

STOP_WORDS = [
    "секс", "порно", "эротик", "голая", "голый", "голые", "обнажен", "обнажён",
    "сиськ", "сиск", "грудь", "соск", "письк", "писк", "член", "пенис", "вагин",
    "попа", "задниц", "трах", "минет", "интим", "раздень", "без одежды", "18+",
    "nsfw", "nude", "naked", "porn", "sex", "boobs", "tits", "penis", "vagina",
    "dick", "pussy", "hentai", "erotic", "explicit", "topless", "underwear"
]

SAFE_OPS = {
    ast.Add: operator.add, ast.Sub: operator.sub,
    ast.Mult: operator.mul, ast.Div: operator.truediv,
    ast.Pow: operator.pow, ast.USub: operator.neg,
}

def fast_math_eval(expr):
    cleaned = expr.replace("=", "").replace("?", "").replace("×", "*").replace("÷", "/").replace(":", "/").replace(",", ".").replace(" ", "")
    if not cleaned or len(cleaned) > 60:
        return None
    if not all(c in "0123456789+-*/()." for c in cleaned) or not any(op in cleaned for op in "+-*/"):
        return None
    def _eval(node):
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            return node.value
        if isinstance(node, ast.BinOp) and type(node.op) in SAFE_OPS:
            return SAFE_OPS[type(node.op)](_eval(node.left), _eval(node.right))
        if isinstance(node, ast.UnaryOp) and type(node.op) in SAFE_OPS:
            return SAFE_OPS[type(node.op)](_eval(node.operand))
        raise ValueError("Unsupported")
    try:
        res = _eval(ast.parse(cleaned, mode="eval").body)
        if isinstance(res, float) and res.is_integer():
            return int(res)
        return round(res, 6) if isinstance(res, float) else res
    except Exception:
        return None

def send_verification_email(to_email, code):
    app_pass = SMTP_APP_PASSWORD.replace(" ", "").strip()
    if not app_pass or "ВСТАВЬТЕ" in app_pass:
        return False, "Не настроен SMTP_APP_PASSWORD в коде сервера!"
    msg = MIMEMultipart("alternative")
    msg["Subject"] = f"Код подтверждения Zymorix AI: {code}"
    msg["From"] = f"Zymorix AI <{SMTP_EMAIL}>"
    msg["To"] = to_email
    html_body = f"<h2>Zymorix AI</h2><p>Ваш код подтверждения: <b style='font-size:24px;'>{code}</b></p>"
    msg.attach(MIMEText(html_body, "html", "utf-8"))
    smtp_host = "smtp." + "gmail.com"
    try:
        with smtplib.SMTP_SSL(smtp_host, 465, timeout=12) as server:
            server.login(SMTP_EMAIL, app_pass)
            server.sendmail(SMTP_EMAIL, to_email, msg.as_string())
        return True, ""
    except Exception as e:
        return False, f"Ошибка отправки письма: {e}"

def load_json(path, default):
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return default
    return default

def save_json(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def load_users():
    return load_json(USERS_FILE, {})

def save_users(users):
    save_json(USERS_FILE, users)

def get_client_ip():
    forwarded = request.headers.get("X-Forwarded-For", "")
    return forwarded.split(",")[0].strip() if forwarded else (request.remote_addr or "unknown")

def get_device_info():
    return (request.headers.get("User-Agent") or "unknown")[:160]

def get_current_user():
    users = load_users()
    email = session.get(SESSION_KEY)
    if email and email in users:
        return users[email]
    dev_user = users.get(DEV_EMAIL.lower())
    if dev_user and dev_user.get("auto_login"):
        if dev_user.get("last_ip") == get_client_ip() and dev_user.get("last_device") == get_device_info():
            session.permanent = True
            session[SESSION_KEY] = dev_user["email"]
            return dev_user
    return None

def is_unsafe(text):
    t = text.lower()
    return any(word in t for word in STOP_WORDS)

def is_developer(user=None):
    if user is None:
        user = get_current_user()
    return bool(user and user.get("email", "").lower() == DEV_EMAIL.lower())

def check_limit(ip, kind="msg", user=None):
    if is_developer(user):
        return True
    today = str(date.today())
    limits = load_json(LIMITS_FILE, {})
    keys = [f"ip:{ip}"]
    if user and user.get("email"):
        keys.append(f"user:{user['email']}")
    max_allowed = MAX_MSG_PER_DAY if kind == "msg" else MAX_IMG_PER_DAY
    for k in keys:
        if k not in limits or limits[k].get("date") != today:
            limits[k] = {"date": today, "msg": 0, "img": 0}
        if limits[k].get(kind, 0) >= max_allowed:
            return False
    for k in keys:
        limits[k][kind] = limits[k].get(kind, 0) + 1
    save_json(LIMITS_FILE, limits)
    return True

def save_log(user_label, user_text, ai_reply):
    logs = load_json(LOGS_FILE, [])
    logs.append({"ip": user_label, "q": user_text, "a": ai_reply})
    save_json(LOGS_FILE, logs[-200:])

baza_znaniy = """
Ты — Zymorix AI (Зиморикс ИИ), быстрый дружелюбный голосовой помощник и генератор картинок.
Отвечай очень коротко, чётко и по делу на русском языке (без лишних смайликов).
Правила:
- СТРОГИЙ ЗАПРЕТ: Никогда не пиши и не рисуй ничего непристойного, эротического, порнографического, обнажённого или 18+.
- Если просят скрипт для Roblox Studio, пиши ТОЛЬКО рабочий код на Luau без лишних объяснений и ставь Anchored = true.
- ВАЖНО: Если просят нарисовать, сгенерировать картинку, фото, арт или пишут «фото: ...» (и запрос безопасный), ответь ТОЛЬКО одной строкой:
DRAW: detailed description of the image in English, high quality, safe for work, family friendly
"""

URL_TEXT = "https://gen." + "pollinations.ai/v1/chat/completions"
URL_IMG_BASE = "https://gen." + "pollinations.ai/image/"

HTML_PAGE = '''<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Zymorix AI</title>
<link rel="icon" href="/logo.png" type="image/png">
<style>
  :root { --accent: #7c66ff; --accent-grad: linear-gradient(135deg, #6366f1, #8b5cf6); }
  * { box-sizing: border-box; }
  body { margin: 0; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; background: radial-gradient(circle at 50% 0%, #141938 0%, #060811 60%); color: #f8fafc; display: flex; flex-direction: column; height: 100vh; overflow: hidden; }
  header { background: rgba(10, 13, 28, 0.85); backdrop-filter: blur(14px); padding: 10px 20px; display: flex; justify-content: space-between; align-items: center; border-bottom: 1px solid rgba(124, 102, 255, 0.22); gap: 12px; z-index: 10; }
  .brand { display: flex; align-items: center; gap: 12px; }
  .brand img { width: 42px; height: 42px; border-radius: 50%; object-fit: cover; border: 2px solid var(--accent); box-shadow: 0 0 14px rgba(124, 102, 255, 0.5); }
  .brand-title { font-weight: 800; font-size: 19px; display: flex; align-items: center; gap: 6px; }
  .brand-title span { background: var(--accent-grad); -webkit-background-clip: text; -webkit-text-fill-color: transparent; }
  .online-dot { width: 8px; height: 8px; background: #10b981; border-radius: 50%; box-shadow: 0 0 8px #10b981; }
  .header-btns { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; }
  .icon-btn { background: rgba(30, 35, 66, 0.8); color: #e2e8f0; border: 1px solid rgba(255, 255, 255, 0.08); border-radius: 10px; padding: 7px 13px; font-size: 13px; font-weight: 500; cursor: pointer; text-decoration: none; display: inline-flex; align-items: center; gap: 6px; }
  .icon-btn.active { background: var(--accent-grad); color: white; border-color: transparent; }
  .dev-badge { background: linear-gradient(135deg, #fbbf24, #d97706); color: #090d16; font-weight: 800; padding: 5px 11px; border-radius: 10px; font-size: 12px; }
  .user-pill { background: rgba(21, 25, 51, 0.9); border: 1px solid rgba(124, 102, 255, 0.22); padding: 5px 11px; border-radius: 10px; font-size: 12px; color: #cbd5e1; }
  #chat-wrapper { flex: 1; overflow-y: auto; padding: 20px 14px; display: flex; flex-direction: column; align-items: center; }
  #chat { width: 100%; max-width: 840px; display: flex; flex-direction: column; gap: 18px; }
  .msg-row { display: flex; align-items: flex-end; gap: 10px; width: 100%; }
  .msg-row.user-row { flex-direction: row-reverse; }
  .avatar { width: 38px; height: 38px; border-radius: 50%; flex-shrink: 0; display: flex; align-items: center; justify-content: center; font-weight: 800; font-size: 15px; overflow: hidden; box-shadow: 0 4px 10px rgba(0, 0, 0, 0.35); }
  .ai-avatar { background: #131836; border: 1.5px solid var(--accent); color: #a5b4fc; }
  .ai-avatar img { width: 100%; height: 100%; object-fit: cover; }
  .user-avatar { background: linear-gradient(135deg, #3b82f6, #06b6d4); color: white; border: 1.5px solid rgba(255, 255, 255, 0.2); }
  .dev-avatar { background: linear-gradient(135deg, #fbbf24, #ea580c); color: #090d16; border: 1.5px solid #fef08a; }
  .msg-content { display: flex; flex-direction: column; max-width: 78%; }
  .user-row .msg-content { align-items: flex-end; }
  .sender-name { font-size: 11px; color: #94a3b8; margin-bottom: 4px; padding: 0 4px; }
  .msg { padding: 13px 17px; border-radius: 18px; line-height: 1.5; font-size: 15px; white-space: pre-wrap; word-wrap: break-word; }
  .user { background: var(--accent-grad); color: #ffffff; border-bottom-right-radius: 4px; }
  .ai { background: rgba(17, 22, 43, 0.78); color: #f1f5f9; border-bottom-left-radius: 4px; border: 1px solid rgba(124, 102, 255, 0.22); }
  .ai img { max-width: 100%; max-height: 360px; border-radius: 12px; margin-top: 10px; display: block; }
  .dl-btn { display: inline-flex; align-items: center; gap: 6px; margin-top: 10px; padding: 8px 14px; background: rgba(124, 102, 255, 0.18); color: #c4b5fd; border: 1px solid rgba(124, 102, 255, 0.4); border-radius: 10px; text-decoration: none; font-size: 13px; font-weight: 600; }
  .input-area { padding: 12px 14px 16px; display: flex; justify-content: center; background: linear-gradient(to top, #060811 70%, transparent); }
  #input-box { width: 100%; max-width: 840px; display: flex; align-items: center; padding: 6px 8px; background: rgba(17, 22, 43, 0.92); border: 1px solid rgba(124, 102, 255, 0.35); border-radius: 18px; gap: 8px; box-shadow: 0 8px 30px rgba(0, 0, 0, 0.5); }
  input { flex: 1; padding: 11px 10px; border: none; background: transparent; color: white; font-size: 15px; outline: none; min-width: 0; }
  button.send-btn { width: 42px; height: 42px; border-radius: 13px; border: none; background: var(--accent-grad); color: white; font-weight: bold; font-size: 17px; cursor: pointer; display: flex; align-items: center; justify-content: center; flex-shrink: 0; }
  button.mic-btn { width: 42px; height: 42px; border-radius: 13px; border: 1px solid rgba(255, 255, 255, 0.08); background: rgba(30, 35, 66, 0.85); color: white; font-size: 17px; cursor: pointer; display: flex; align-items: center; justify-content: center; flex-shrink: 0; }
  button.mic-btn.recording { background: #ef4444; animation: pulse 1s infinite; }
  @keyframes pulse { 0% { opacity: 1; } 50% { opacity: 0.5; } 100% { opacity: 1; } }
  .modal-bg { display: none; position: fixed; inset: 0; background: rgba(0,0,0,0.82); justify-content: center; align-items: center; z-index: 100; padding: 15px; }
  .modal-box { background: #11152c; border: 1px solid rgba(124, 102, 255, 0.35); border-radius: 20px; padding: 22px; width: 100%; max-width: 360px; display: flex; flex-direction: column; gap: 12px; }
  .modal-box input { background: #070a17; border: 1px solid #262b4d; border-radius: 12px; padding: 12px; width: 100%; }
  .tabs { display: flex; gap: 8px; }
  .tab-btn { flex: 1; padding: 10px; border-radius: 12px; border: 1px solid #323966; background: #1e2342; color: #94a3b8; font-weight: bold; cursor: pointer; }
  .tab-btn.active { background: var(--accent-grad); color: white; border-color: transparent; }
  .err-box { background: rgba(239, 68, 68, 0.18); border: 1px solid #ef4444; color: #fca5a5; padding: 10px; border-radius: 12px; font-size: 13px; text-align: center; }
  .info-box { background: rgba(16, 185, 129, 0.16); border: 1px solid #10b981; color: #6ee7b7; padding: 10px; border-radius: 12px; font-size: 13px; text-align: center; }
  @media (max-width: 600px) { header { padding: 8px 12px; } .brand-title { font-size: 17px; } .msg-content { max-width: 84%; } .user-pill { display: none; } }
</style>
</head>
<body>
<header>
  <div class="brand">
    <img src="/logo.png" alt="Z" onerror="this.style.display='none';">
    <div class="brand-title">Zymorix <span>AI</span> <div class="online-dot"></div></div>
  </div>
  <div class="header-btns">
    <button id="voiceToggle" class="icon-btn active" onclick="toggleVoice()">🔊 Голос</button>
    <button class="icon-btn" onclick="clearMem()">🗑️ Очистить</button>
    {% if user %}
      {% if is_dev %}
        <span class="dev-badge">👑 Разработчик</span>
        <a href="/admin" class="icon-btn">📋 Логи</a>
      {% endif %}
      <span class="user-pill">{{ user.email }}</span>
      <a href="/logout" class="icon-btn">Выйти</a>
    {% else %}
      <button class="icon-btn" onclick="openAuth('login')">🔐 Войти</button>
    {% endif %}
  </div>
</header>

<div id="authModal" class="modal-bg" onclick="if(event.target===this) closeAuth()">
  <div class="modal-box">
    <div class="tabs">
      <button type="button" id="tabLogin" class="tab-btn active" onclick="switchTab('login')">Вход</button>
      <button type="button" id="tabReg" class="tab-btn" onclick="switchTab('register')">Регистрация</button>
    </div>
    {% if auth_error %}<div class="err-box">{{ auth_error }}</div>{% endif %}
    {% if pending_email %}
      <div class="info-box">Код отправлен на <b>{{ pending_email }}</b> (проверьте «Входящие» или «Спам»).</div>
      <form method="POST" action="/verify_code" style="display: flex; flex-direction: column; gap: 10px;">
        <input type="text" name="code" placeholder="6-значный код" maxlength="6" required style="text-align: center; font-size: 18px; letter-spacing: 4px;">
        <button type="submit" class="send-btn" style="width: 100%; border-radius: 12px; font-size: 15px;">Подтвердить почту</button>
      </form>
      <a href="/cancel_reg" class="icon-btn" style="justify-content: center;">Указать другую почту</a>
    {% else %}
      <form id="formLogin" method="POST" action="/login" style="display: flex; flex-direction: column; gap: 10px;">
        <input type="email" name="email" placeholder="Ваша почта" required>
        <input type="password" name="password" placeholder="Пароль" required>
        <button type="submit" class="send-btn" style="width: 100%; border-radius: 12px; font-size: 15px;">Войти</button>
      </form>
      <form id="formReg" method="POST" action="/register" style="display: none; flex-direction: column; gap: 10px;">
        <input type="email" name="email" placeholder="Ваша почта" required>
        <input type="password" name="password" placeholder="Придумайте пароль (от 4 символов)" required>
        <input type="password" name="confirm_password" placeholder="Подтвердите пароль" required>
        <button type="submit" class="send-btn" style="width: 100%; border-radius: 12px; font-size: 15px;">Получить код на почту</button>
      </form>
    {% endif %}
    <button type="button" class="icon-btn" style="justify-content: center;" onclick="closeAuth()">Закрыть</button>
  </div>
</div>

<div id="chat-wrapper">
  <div id="chat">
    <div class="msg-row">
      <div class="avatar ai-avatar"><img src="/logo.png" alt="Z" onerror="this.remove(); this.parentNode.textContent='Z';"></div>
      <div class="msg-content">
        <div class="sender-name">Zymorix AI</div>
        <div class="msg ai">{% if is_dev %}С возвращением, Создатель! Я узнал твою почту разработчика ({{ user.email }}) и это устройство. Лимиты сняты, готов к работе!{% else %}Привет! Я Zymorix AI. Нажми на микрофон, чтобы поговорить голосом, или напиши сообщение. (Лимит: 10 сообщений и 3 картинки в день).{% endif %}</div>
      </div>
    </div>
  </div>
</div>

<div class="input-area">
  <div id="input-box">
    <button id="micBtn" class="mic-btn" onclick="startVoice()">🎤</button>
    <input id="inp" type="text" placeholder="Спроси Zymorix AI или попроси нарисовать..." onkeypress="if(event.key==='Enter') send()">
    <button class="send-btn" onclick="send()">➤</button>
  </div>
</div>

<script>
  const CURRENT_VERSION = {{ app_version | tojson }};
  const IS_DEV = {{ 'true' if is_dev else 'false' }};
  const USER_NAME = {{ (user.email.split('@')[0] if user else 'Вы') | tojson }};
  const USER_INITIAL = IS_DEV ? '👑' : (USER_NAME[0] || 'В').toUpperCase();
  let voiceEnabled = true;
  let recognizing = false;
  let history = JSON.parse(localStorage.getItem('zymorix_ai_chat') || '[]');

  setInterval(async () => {
    try {
      const r = await fetch('/version', { cache: 'no-store' });
      const d = await r.json();
      if (d.version && d.version !== CURRENT_VERSION) location.reload();
    } catch (e) {}
  }, 30000);

  function openAuth(mode) { document.getElementById('authModal').style.display = 'flex'; switchTab(mode || 'login'); }
  function closeAuth() { document.getElementById('authModal').style.display = 'none'; }
  function switchTab(mode) {
    const fLogin = document.getElementById('formLogin');
    const fReg = document.getElementById('formReg');
    if (!fLogin || !fReg) return;
    const isLogin = (mode === 'login');
    fLogin.style.display = isLogin ? 'flex' : 'none';
    fReg.style.display = isLogin ? 'none' : 'flex';
    document.getElementById('tabLogin').classList.toggle('active', isLogin);
    document.getElementById('tabReg').classList.toggle('active', !isLogin);
  }
  {% if open_modal %}
    window.addEventListener('DOMContentLoaded', () => openAuth('{{ open_modal }}'));
  {% endif %}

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
    const cleanText = text.replace(/```[\s\(\S\)]*?```/g, 'Я написал готовый код на экране.');
    const utter = new SpeechSynthesisUtterance(cleanText);
    utter.lang = 'ru-RU';
    utter.rate = 1.05;
    window.speechSynthesis.speak(utter);
  }
  function startVoice() {
    if (recognizing) return;
    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!SpeechRecognition) { alert('Открой сайт в Google Chrome для голосового ввода.'); return; }
    const recognition = new SpeechRecognition();
    recognition.lang = 'ru-RU';
    const micBtn = document.getElementById('micBtn');
    recognition.onstart = () => { recognizing = true; micBtn.classList.add('recording'); docume
