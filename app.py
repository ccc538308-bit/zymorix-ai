from flask import Flask, request, jsonify, render_template, send_file, session, redirect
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

APP_VERSION = "2.4"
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
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.Pow: operator.pow,
    ast.USub: operator.neg,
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

def narisovat(eng_prompt, ip, user=None):
    if is_unsafe(eng_prompt):
        return {"reply": "Я создаю только безопасные и приличные картинки.", "version": APP_VERSION}
    if not check_limit(ip, "img", user):
        return {"reply": f"Дневной лимит картинок ({MAX_IMG_PER_DAY} шт.) исчерпан.", "version": APP_VERSION}
    safe_prompt = eng_prompt + ", safe for work, family friendly, modest clothing"
    opisanie = urllib.parse.quote(safe_prompt)
    try:
        img_res = http.get(
            url=URL_IMG_BASE + opisanie + "?model=flux&width=512&height=512&safe=true",
            headers={"Authorization": f"Bearer {API_KEY}"},
            timeout=25
        )
        if img_res.status_code == 200:
            mime = img_res.headers.get("Content-Type", "image/jpeg")
            if "image" not in mime:
                mime = "image/jpeg"
            b64 = base64.b64encode(img_res.content).decode('utf-8')
            return {"img": f"data:{mime};base64,{b64}", "version": APP_VERSION}
        return {"reply": f"Ошибка генерации фото ({img_res.status_code})", "version": APP_VERSION}
    except Exception:
        return {"reply": "Сервер рисования долго отвечает, попробуй ещё раз.", "version": APP_VERSION}

@app.route('/version')
def version():
    return jsonify({"version": APP_VERSION})

@app.route('/')
def home():
    user = get_current_user()
    pending = session.get("pending_reg")
    return render_template(
        "index.html",
        user=user,
        is_dev=is_developer(user),
        auth_error=None,
        open_modal="register" if pending else None,
        pending_email=pending["email"] if pending else None,
        app_version=APP_VERSION
    )

@app.route('/register', methods=['POST'])
def register():
    email = request.form.get('email', '').strip().lower()
    password = request.form.get('password', '')
    confirm = request.form.get('confirm_password', '')
    if not email or '@' not in email:
        return render_template("index.html", user=None, is_dev=False, auth_error="Введите корректную почту!", open_modal="register", pending_email=None, app_version=APP_VERSION)
    if len(password) < 4:
        return render_template("index.html", user=None, is_dev=False, auth_error="Пароль не короче 4 символов!", open_modal="register", pending_email=None, app_version=APP_VERSION)
    if password != confirm:
        return render_template("index.html", user=None, is_dev=False, auth_error="Пароли не совпадают!", open_modal="register", pending_email=None, app_version=APP_VERSION)
    users = load_users()
    if email in users:
        return render_template("index.html", user=None, is_dev=False, auth_error="Эта почта уже зарегистрирована!", open_modal="login", pending_email=None, app_version=APP_VERSION)
    code = str(random.randint(100000, 999999))
    ok, err_msg = send_verification_email(email, code)
    if not ok:
        return render_template("index.html", user=None, is_dev=False, auth_error=err_msg, open_modal="register", pending_email=None, app_version=APP_VERSION)
    session["pending_reg"] = {"email": email, "password_hash": generate_password_hash(password), "code": code}
    return render_template("index.html", user=None, is_dev=False, auth_error=None, open_modal="register", pending_email=email, app_version=APP_VERSION)

@app.route('/verify_code', methods=['POST'])
def verify_code():
    pending = session.get("pending_reg")
    if not pending:
        return redirect('/')
    if request.form.get('code', '').strip() != pending["code"]:
        return render_template("index.html", user=None, is_dev=False, auth_error="Неверный код подтверждения!", open_modal="register", pending_email=pending["email"], app_version=APP_VERSION)
    email = pending["email"]
    users = load_users()
    is_dev_acc = (email == DEV_EMAIL.lower())
    users[email] = {
        "email": email,
        "password_hash": pending["password_hash"],
        "last_ip": get_client_ip() if is_dev_acc else "",
        "last_device": get_device_info() if is_dev_acc else "",
        "auto_login": is_dev_acc
    }
    save_users(users)
    session.pop("pending_reg", None)
    session.permanent = is_dev_acc
    session[SESSION_KEY] = email
    return redirect('/')

@app.route('/cancel_reg')
def cancel_reg():
    session.pop("pending_reg", None)
    return redirect('/')

@app.route('/login', methods=['POST'])
def login():
    email = request.form.get('email', '').strip().lower()
    password = request.form.get('password', '')
    users = load_users()
    if email not in users:
        return render_template("index.html", user=None, is_dev=False, auth_error="Аккаунт не найден! Зарегистрируйтесь.", open_modal="register", pending_email=None, app_version=APP_VERSION)
    if not check_password_hash(users[email]["password_hash"], password):
        return render_template("index.html", user=None, is_dev=False, auth_error="Неверный пароль!", open_modal="login", pending_email=None, app_version=APP_VERSION)
    is_dev_acc = (email == DEV_EMAIL.lower())
    if is_dev_acc:
        users[email]["last_ip"] = get_client_ip()
        users[email]["last_device"] = get_device_info()
        users[email]["auto_login"] = True
        save_users(users)
    session.permanent = is_dev_acc
    session[SESSION_KEY] = email
    return redirect('/')

@app.route('/logout')
def logout():
    email = session.pop(SESSION_KEY, None)
    if email and email == DEV_EMAIL.lower():
        users = load_users()
        if email in users:
            users[email]["auto_login"] = False
            save_users(users)
    return redirect('/')

@app.route('/logo.png')
def logo():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    path = os.path.join(base_dir, LOGO_FILE)
    return send_file(path, mimetype='image/png') if os.path.exists(path) else ("", 404)

@app.route('/admin')
def admin():
    user = get_current_user()
    if request.args.get("pass") != ADMIN_PASS and not is_developer(user):
        return "Доступ запрещён", 403
    logs = load_json(LOGS_FILE, [])
    users = load_users()
    html = f"<h2>Версия: {APP_VERSION} | Аккаунтов: {len(users)}</h2><hr>"
    for item in reversed(logs):
        html += f"<p><b>Пользователь:</b> {item.get('ip')}<br><b>Вопрос:</b> {item.get('q')}<br><b>Ответ ИИ:</b> {item.get('a')}</p><hr>"
    return html

@app.route('/ask', methods=['POST'])
def ask():
    ip = get_client_ip()
    user = get_current_user()
    user_label = f"{user['email']} ({ip})" if user else ip
    data = request.get_json(silent=True) or {}
    vopros = str(data.get('prompt', '') or '').strip()
    user_history = data.get('history', [])

    if not vopros:
        return jsonify({"reply": "Пустое сообщение.", "version": APP_VERSION})
    if is_unsafe(vopros):
        save_log(user_label, vopros, "[БЛОК ФИЛЬТРОМ]")
        return jsonify({"reply": "Я отвечаю и рисую только безопасный контент.", "version": APP_VERSION})
    if not check_limit(ip, "msg", user):
        return jsonify({"reply": f"Дневной лимит ({MAX_MSG_PER_DAY} сообщений) исчерпан.", "version": APP_VERSION})

    math_ans = fast_math_eval(vopros)
    if math_ans is not None:
        reply_math = f"Будет {math_ans}."
        save_log(user_label, vopros, reply_math)
        return jsonify({"reply": reply_math, "version": APP_VERSION})

    if vopros.lower().startswith("фото:"):
        vopros = "Нарисуй: " + vopros[5:].strip()

    system_prompt = baza_znaniy
    if is_developer(user):
        system_prompt += f"\nВАЖНАЯ ИНФОРМАЦИЯ: Сейчас с тобой общается твой создатель и главный разработчик сайта Zymorix AI (почта: {DEV_EMAIL}). Относись к нему как к своему автору."

    messages = [{"role": "system", "content": system_prompt}]
    if isinstance(user_history, list):
        for m in user_history[-6:]:
            if isinstance(m, dict) and m.get("role") in ("user", "assistant"):
                messages.append({"role": m["role"], "content": str(m.get("content", ""))[:800]})
    messages.append({"role": "user", "content": vopros})

    for fast_model in ["openai-fast", "mistral"]:
        try:
            otvet = http.post(
                url=URL_TEXT,
                headers={"Authorization": f"Bearer {API_KEY}", "Content-Type": "application/json"},
                json={"model": fast_model, "messages": messages},
                timeout=7
            )
            if otvet.status_code == 200:
                slova_ii = otvet.json()["choices"][0]["message"]["content"].strip()
                if slova_ii.startswith("DRAW:"):
                    result = narisovat(slova_ii[5:].strip(), ip, user)
                    save_log(user_label, vopros, result.get("reply", "[Картинка]"))
                    return jsonify(result)
                if is_unsafe(slova_ii):
                    return jsonify({"reply": "Я не могу отвечать на непристойные темы.", "version": APP_VERSION})
                save_log(user_label, vopros, slova_ii)
                return jsonify({"reply": slova_ii, "version": APP_VERSION})
        except Exception:
            continue

    return jsonify({"reply": "ИИ сейчас перегружен, попробуй ещё раз.", "version": APP_VERSION})

if __name__ == '__main__':
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)
