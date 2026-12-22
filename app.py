<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Zymorix AI</title>
<link rel="icon" href="/logo.png" type="image/png">
<style>
  :root {
    --bg-main: #060811;
    --bg-card: rgba(17, 22, 43, 0.78);
    --border-subtle: rgba(124, 102, 255, 0.22);
    --accent: #7c66ff;
    --accent-grad: linear-gradient(135deg, #6366f1, #8b5cf6);
    --text-main: #f8fafc;
    --text-muted: #94a3b8;
  }
  * { box-sizing: border-box; }
  body {
    margin: 0;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
    background: radial-gradient(circle at 50% 0%, #141938 0%, #060811 60%);
    color: var(--text-main);
    display: flex;
    flex-direction: column;
    height: 100vh;
    overflow: hidden;
  }
  header {
    background: rgba(10, 13, 28, 0.85);
    backdrop-filter: blur(14px);
    padding: 10px 20px;
    display: flex;
    justify-content: space-between;
    align-items: center;
    border-bottom: 1px solid var(--border-subtle);
    gap: 12px;
    z-index: 10;
  }
  .brand { display: flex; align-items: center; gap: 12px; }
  .brand img {
    width: 42px; height: 42px; border-radius: 50%; object-fit: cover;
    border: 2px solid var(--accent); box-shadow: 0 0 14px rgba(124, 102, 255, 0.5);
  }
  .brand-title { font-weight: 800; font-size: 19px; display: flex; align-items: center; gap: 6px; }
  .brand-title span { background: var(--accent-grad); -webkit-background-clip: text; -webkit-text-fill-color: transparent; }
  .online-dot { width: 8px; height: 8px; background: #10b981; border-radius: 50%; box-shadow: 0 0 8px #10b981; }
  .header-btns { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; }
  .icon-btn {
    background: rgba(30, 35, 66, 0.8); color: #e2e8f0; border: 1px solid rgba(255, 255, 255, 0.08);
    border-radius: 10px; padding: 7px 13px; font-size: 13px; font-weight: 500;
    cursor: pointer; text-decoration: none; display: inline-flex; align-items: center; gap: 6px;
  }
  .icon-btn.active { background: var(--accent-grad); color: white; border-color: transparent; }
  .dev-badge { background: linear-gradient(135deg, #fbbf24, #d97706); color: #090d16; font-weight: 800; padding: 5px 11px; border-radius: 10px; font-size: 12px; }
  .user-pill { background: rgba(21, 25, 51, 0.9); border: 1px solid var(--border-subtle); padding: 5px 11px; border-radius: 10px; font-size: 12px; color: #cbd5e1; }
  #chat-wrapper { flex: 1; overflow-y: auto; padding: 20px 14px; display: flex; flex-direction: column; align-items: center; }
  #chat { width: 100%; max-width: 840px; display: flex; flex-direction: column; gap: 18px; }
  .msg-row { display: flex; align-items: flex-end; gap: 10px; width: 100%; }
  .msg-row.user-row { flex-direction: row-reverse; }
  .avatar {
    width: 38px; height: 38px; border-radius: 50%; flex-shrink: 0;
    display: flex; align-items: center; justify-content: center;
    font-weight: 800; font-size: 15px; overflow: hidden; box-shadow: 0 4px 10px rgba(0, 0, 0, 0.35);
  }
  .ai-avatar { background: #131836; border: 1.5px solid var(--accent); color: #a5b4fc; }
  .ai-avatar img { width: 100%; height: 100%; object-fit: cover; }
  .user-avatar { background: linear-gradient(135deg, #3b82f6, #06b6d4); color: white; border: 1.5px solid rgba(255, 255, 255, 0.2); }
  .dev-avatar { background: linear-gradient(135deg, #fbbf24, #ea580c); color: #090d16; border: 1.5px solid #fef08a; }
  .msg-content { display: flex; flex-direction: column; max-width: 78%; }
  .user-row .msg-content { align-items: flex-end; }
  .sender-name { font-size: 11px; color: var(--text-muted); margin-bottom: 4px; padding: 0 4px; }
  .msg { padding: 13px 17px; border-radius: 18px; line-height: 1.5; font-size: 15px; white-space: pre-wrap; word-wrap: break-word; }
  .user { background: var(--accent-grad); color: #ffffff; border-bottom-right-radius: 4px; }
  .ai { background: var(--bg-card); color: #f1f5f9; border-bottom-left-radius: 4px; border: 1px solid var(--border-subtle); }
  .ai img { max-width: 100%; max-height: 360px; border-radius: 12px; margin-top: 10px; display: block; }
  .dl-btn {
    display: inline-flex; align-items: center; gap: 6px; margin-top: 10px; padding: 8px 14px;
    background: rgba(124, 102, 255, 0.18); color: #c4b5fd; border: 1px solid rgba(124, 102, 255, 0.4);
    border-radius: 10px; text-decoration: none; font-size: 13px; font-weight: 600;
  }
  .input-area { padding: 12px 14px 16px; display: flex; justify-content: center; background: linear-gradient(to top, #060811 70%, transparent); }
  #input-box {
    width: 100%; max-width: 840px; display: flex; align-items: center; padding: 6px 8px;
    background: rgba(17, 22, 43, 0.92); border: 1px solid rgba(124, 102, 255, 0.35);
    border-radius: 18px; gap: 8px; box-shadow: 0 8px 30px rgba(0, 0, 0, 0.5);
  }
  input { flex: 1; padding: 11px 10px; border: none; background: transparent; color: white; font-size: 15px; outline: none; min-width: 0; }
  button.send-btn {
    width: 42px; height: 42px; border-radius: 13px; border: none; background: var(--accent-grad);
    color: white; font-weight: bold; font-size: 17px; cursor: pointer; display: flex; align-items: center; justify-content: center; flex-shrink: 0;
  }
  button.mic-btn {
    width: 42px; height: 42px; border-radius: 13px; border: 1px solid rgba(255, 255, 255, 0.08);
    background: rgba(30, 35, 66, 0.85); color: white; font-size: 17px; cursor: pointer; display: flex; align-items: center; justify-content: center; flex-shrink: 0;
  }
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
  @media (max-width: 600px) {
    header { padding: 8px 12px; }
    .brand-title { font-size: 17px; }
    .msg-content { max-width: 84%; }
    .user-pill { display: none; }
  }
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
    {% if auth_error %}
      <div class="err-box">{{ auth_error }}</div>
    {% endif %}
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
    recognition.onstart = () => { recognizing = true; micBtn.classList.add('recording'); document.getElementById('inp').placeholder = 'Слушаю тебя...'; };
    recognition.onresult = (e) => { document.getElementById('inp').value = e.results[0][0].transcript; send(); };
    recognition.onerror = () => { recognizing = false; micBtn.classList.remove('recording'); document.getElementById('inp').placeholder = 'Спроси Zymorix AI...'; };
    recognition.onend = () => { recognizing = false; micBtn.classList.remove('recording'); document.getElementById('inp').placeholder = 'Спроси Zymorix AI...'; };
    recognition.start();
  }
  function clearMem() {
    history = [];
    localStorage.removeItem('zymorix_ai_chat');
    document.getElementById('chat').innerHTML = '';
    addMsg('Чат очищен! Начинаем с чистого листа.', 'ai');
  }
  async function send() {
    const inp = document.getElementById('inp');
    const text = inp.value.trim();
    if (!text) return;
    addMsg(text, 'user');
    inp.value = '';
    const loadRow = addMsg('Думаю...', 'ai');
    try {
      const res = await fetch('/ask', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({prompt: text, history: history.slice(-6)})
      });
      const data = await res.json();
      if (data.version && data.version !== CURRENT_VERSION) { location.reload(); return; }
      loadRow.remove();
      if (data.img) {
        addMsg('Готово! Вот твоя картинка:<br><img src="' + data.img + '"><a class="dl-btn" href="' + data.img + '" download="zymorix_ai.jpg">💾 Скачать картинку</a>', 'ai', true);
        speak('Картинка готова!');
      } else {
        const reply = data.reply || 'Пустой ответ';
        addMsg(reply, 'ai');
        speak(reply);
        history.push({role: 'user', content: text});
        history.push({role: 'assistant', content: reply});
        localStorage.setItem('zymorix_ai_chat', JSON.stringify(history.slice(-16)));
      }
    } catch (e) {
      loadRow.remove();
      addMsg('Ошибка связи, попробуй ещё раз!', 'ai');
    }
  }
  function addMsg(text, cls, isHtml=false) {
    const row = document.createElement('div');
    row.className = 'msg-row ' + (cls === 'user' ? 'user-row' : 'ai-row');
    const avatar = document.createElement('div');
    if (cls === 'user') {
      avatar.className = 'avatar ' + (IS_DEV ? 'dev-avatar' : 'user-avatar');
      avatar.textContent = USER_INITIAL;
    } else {
      avatar.className = 'avatar ai-avatar';
      avatar.innerHTML = '<img src="/logo.png" alt="Z" onerror="this.remove(); this.parentNode.textContent=\'Z\';">';
    }
    const content = document.createElement('div');
    content.className = 'msg-content';
    const nameLabel = document.createElement('div');
    nameLabel.className = 'sender-name';
    nameLabel.textContent = cls === 'user' ? (IS_DEV ? '👑 Создатель' : USER_NAME) : 'Zymorix AI';
    const bubble = document.createElement('div');
    bubble.className = 'msg ' + cls;
    if (isHtml) bubble.innerHTML = text;
    else bubble.textContent = text;
    content.appendChild(nameLabel);
    content.appendChild(bubble);
    row.appendChild(avatar);
    row.appendChild(content);
    const chat = document.getElementById('chat');
    chat.appendChild(row);
    document.getElementById('chat-wrapper').scrollTop = document.getElementById('chat-wrapper').scrollHeight;
    return row;
  }
</script>
</body>
</html>
