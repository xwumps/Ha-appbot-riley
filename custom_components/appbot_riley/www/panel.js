// Seitenleiste "Rover" fuer Home Assistant – Steuerung wie in der Riley-App.
// Linker Joystick: Fahren (wie App: Totzone 10 %, staerkere Achse zaehlt, Tempo 200..999).
// Rechter Joystick: Kamera hoch/runter (wie App: nur solange gehalten, Totzone 10 %).

const API = "/api/appbot_riley";
const TOK_KEY = "appbot_riley_token";   // Freischaltung gilt fuer diesen Browser-Tab

const CSS = `
:host{display:block;height:100%;background:#0e1116;color:#e6e9ef;
  --panel:#171b22;--line:#2a313c;--mut:#8b94a3;--acc:#3fb6ff;--on:#2ecc71;--warn:#f5a623;--bad:#ff5c5c;
  font:15px/1.4 system-ui,Segoe UI,Roboto,sans-serif;user-select:none;-webkit-user-select:none}
*{box-sizing:border-box;-webkit-tap-highlight-color:transparent}
.top{display:flex;align-items:center;gap:8px;height:56px;padding:0 8px;border-bottom:1px solid var(--line);background:#11151c}
.top h1{font-size:20px;font-weight:500;margin:0 0 0 4px;flex:1}
.wrap{max-width:1100px;margin:0 auto;padding:12px;display:flex;flex-direction:column;gap:12px}
.video{position:relative;background:#000;border-radius:12px;overflow:hidden;aspect-ratio:16/9;max-height:52vh;margin:0 auto;width:auto;max-width:100%}
.video img{width:100%;height:100%;object-fit:contain;display:block}
.hud{position:absolute;left:0;right:0;top:0;display:flex;gap:6px;padding:8px;font-size:13px;flex-wrap:wrap;pointer-events:none}
.chip{background:rgba(0,0,0,.6);padding:3px 9px;border-radius:999px;display:flex;align-items:center;gap:6px}
.dot{width:8px;height:8px;border-radius:50%;background:var(--bad)} .dot.ok{background:var(--on)}
.bat{width:26px;height:12px;border:1.5px solid #e6e9ef;border-radius:3px;position:relative}
.bat i{position:absolute;left:1px;top:1px;bottom:1px;background:var(--on);border-radius:1px}
.pad{display:grid;grid-template-columns:auto 1fr auto;gap:12px;align-items:center}
@media(max-width:620px){.pad{grid-template-columns:1fr 1fr}.mid{grid-column:1/3;order:3}}
.card{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:12px}
.lbl{font-size:11px;letter-spacing:.08em;text-transform:uppercase;color:var(--mut);font-weight:600;text-align:center;margin-bottom:8px}
.joy{width:170px;height:170px;border-radius:50%;background:radial-gradient(#1d232d,#11151c);border:1px solid var(--line);position:relative;touch-action:none;cursor:grab;margin:0 auto}
.joy:before,.joy:after{content:"";position:absolute;background:#232a35}
.joy:before{left:50%;top:14px;bottom:14px;width:2px;margin-left:-1px}
.joy:after{top:50%;left:14px;right:14px;height:2px;margin-top:-1px}
.cam{width:74px;height:170px;border-radius:37px;background:linear-gradient(#1d232d,#11151c);border:1px solid var(--line);position:relative;touch-action:none;cursor:grab;margin:0 auto}
.cam:before{content:"";position:absolute;left:50%;top:16px;bottom:16px;width:2px;margin-left:-1px;background:#232a35}
.knob{position:absolute;left:50%;top:50%;width:62px;height:62px;margin:-31px 0 0 -31px;border-radius:50%;background:#2b3340;border:2px solid var(--acc);pointer-events:none;z-index:1;box-shadow:0 4px 14px rgba(0,0,0,.5)}
.held .knob{background:var(--acc)}
.cam .knob{width:58px;height:58px;margin:-29px 0 0 -29px}
.arr{position:absolute;left:0;right:0;text-align:center;color:var(--mut);font-size:12px}
.mid{display:flex;flex-direction:column;gap:8px}
.grid{display:grid;grid-template-columns:repeat(3,1fr);gap:8px}
button{background:#222833;color:#e6e9ef;border:1px solid var(--line);border-radius:10px;font:inherit;font-size:14px;cursor:pointer;padding:10px 6px;touch-action:manipulation;line-height:1.2}
button:active,button.held{background:var(--acc);color:#001523;border-color:var(--acc)}
button.on{background:rgba(46,204,113,.18);border-color:var(--on);color:var(--on)}
button small{display:block;color:var(--mut);font-size:11px}
button.on small{color:inherit}
.talk{width:100%;padding:14px;font-size:16px;touch-action:none}
.talk.held{background:var(--bad);border-color:var(--bad);color:#fff}
.hint{color:var(--mut);font-size:12px;text-align:center}
.dockhint{display:none;color:var(--warn);font-size:12px;text-align:center}
.ctl{position:relative}
.lock{position:absolute;inset:-4px;display:flex;align-items:center;justify-content:center;background:rgba(14,17,22,.72);
  backdrop-filter:blur(7px);-webkit-backdrop-filter:blur(7px);border-radius:14px;z-index:5}
.lock[hidden]{display:none}
.lockbox{background:var(--panel);border:1px solid var(--line);border-radius:14px;padding:20px;width:min(330px,92%);
  display:flex;flex-direction:column;gap:10px;text-align:center;box-shadow:0 10px 30px rgba(0,0,0,.5)}
.lockico{font-size:34px;line-height:1}
.locktitle{font-size:17px;font-weight:600}
.lockbox input{background:#0e1116;color:#e6e9ef;border:1px solid var(--line);border-radius:10px;padding:11px 12px;font:inherit;
  text-align:center;user-select:text;-webkit-user-select:text}
.lockbox input:focus{outline:none;border-color:var(--acc)}
.lockbox button{background:var(--acc);color:#001523;border-color:var(--acc);font-weight:600}
.lockbox button:disabled{opacity:.6}
.lockerr{color:var(--bad);font-size:13px;min-height:18px}
.relock{padding:6px 10px;font-size:13px}
.relock[hidden]{display:none}
/* Leisten fuer das Querformat (sonst ausgeblendet) */
.rail{display:none}
.rb{width:42px;height:42px;border-radius:50%;padding:0;font-size:19px;display:flex;align-items:center;justify-content:center;
  background:rgba(255,255,255,.08);border-color:rgba(255,255,255,.2);flex:none}
#rq{font-size:12px;font-weight:700;letter-spacing:.02em}
.rb[hidden]{display:none}

/* ---------- Querformat auf Handy/Tablet: Vollbild-Video, Steuerung darueber (wie in der App) ---------- */
@media (orientation:landscape) and (max-height:500px), (orientation:landscape) and (pointer:coarse) and (max-height:900px){
  :host{height:100vh;height:100dvh;overflow:hidden}
  .top{position:absolute;z-index:6;top:4px;left:58px;right:64px;height:auto;padding:0;border:0;background:none;color:#fff;pointer-events:none}
  .top>*{pointer-events:auto}
  .top h1{display:none}
  .relock{background:rgba(0,0,0,.55);margin-left:auto}
  .wrap{position:relative;max-width:none;height:100%;padding:0;gap:0}
  .video{position:absolute;inset:0;max-height:none;aspect-ratio:auto;width:100%;height:100%;border-radius:0;margin:0}
  .hud{padding:8px 64px 8px 112px}
  .ctl{position:absolute;inset:0;pointer-events:none}
  .pad{display:contents}
  .mid{display:none}
  .pad .card{position:absolute;bottom:12px;background:none;border:0;padding:0;pointer-events:auto}
  .pad .card:first-child{left:76px}
  .pad .card:last-child{right:76px}
  .lbl,.dockhint{display:none!important}
  .joy{width:min(150px,42vh);height:min(150px,42vh);background:rgba(255,255,255,.10);border-color:rgba(255,255,255,.4);
    backdrop-filter:blur(2px);-webkit-backdrop-filter:blur(2px)}
  .cam{width:62px;height:min(150px,42vh);background:rgba(255,255,255,.10);border-color:rgba(255,255,255,.4)}
  .joy:before,.joy:after,.cam:before{background:rgba(255,255,255,.2)}
  .arr{color:rgba(255,255,255,.7)}
  .knob{background:rgba(255,255,255,.55);border-color:rgba(255,255,255,.9)}
  .held .knob{background:var(--acc);border-color:var(--acc)}
  .rail{display:flex;flex-direction:column;justify-content:space-evenly;align-items:center;position:absolute;top:0;bottom:0;
    width:58px;background:rgba(8,11,16,.55);backdrop-filter:blur(6px);-webkit-backdrop-filter:blur(6px);pointer-events:auto;z-index:2}
  .rail.l{left:0;border-right:1px solid rgba(255,255,255,.08)}
  .rail.r{right:0;border-left:1px solid rgba(255,255,255,.08)}
  .lock{inset:0;border-radius:0;pointer-events:auto;z-index:7}
}
`;

const HTML = `
<div class="top"><ha-menu-button id="menu"></ha-menu-button><h1>Rover</h1><button class="relock" id="relock" hidden title="Steuerung wieder sperren">🔒 Sperren</button></div>
<div class="wrap">
  <div class="video"><img id="v" alt="">
    <div class="hud">
      <span class="chip"><span class="dot" id="cdot"></span><span id="ctxt">verbinde…</span></span>
      <span class="chip"><span class="bat"><i id="bfill" style="width:0"></i></span><span id="btxt">–</span></span>
      <span class="chip" id="dock">–</span>
      <span class="chip" id="fps">– fps</span>
    </div>
  </div>
  <div class="ctl">
  <div class="rail l">
    <button class="rb" data-proxy="light" title="Licht">💡</button>
    <button class="rb" data-proxy="listen" title="Ton hören">🔊</button>
    <button class="rb" id="rtalk" title="Halten zum Sprechen">🎤</button>
    <button class="rb" data-proxy="alert" title="Alarm">🔔</button>
    <button class="rb" data-proxy="standup" title="Aufstehen">↥</button>
  </div>
  <div class="rail r">
    <button class="rb" id="rfull" title="Vollbild">⛶</button>
    <button class="rb" data-proxy="snap" title="Foto">📷</button>
    <button class="rb" id="rq" title="Bildqualität">SD</button>
    <button class="rb" data-proxy="dockb" title="Zur Station">⚡</button>
    <button class="rb" data-proxy="undock" title="Abfahren">⇤</button>
    <button class="rb" data-proxy="cancel" title="Abbrechen">✕</button>
    <button class="rb" data-proxy="stop" title="Stopp">■</button>
  </div>
  <div class="pad">
    <div class="card"><div class="lbl">Fahren</div><div class="joy" id="joy"><div class="knob" id="jk"></div></div>
      <div class="dockhint" id="dockhint">Auf der Station: links/rechts dreht die Station</div></div>
    <div class="mid card">
      <div class="grid">
        <button id="light">💡<small>Licht</small></button>
        <button id="listen">🔊<small>Ton hören</small></button>
        <button id="alert">🔔<small>Alarm</small></button>
        <button id="dockb">⚡<small>Zur Station</small></button>
        <button id="undock">⇤<small>Abfahren</small></button>
        <button id="cancel">✕<small>Abbrechen</small></button>
        <button id="standup">↥<small>Aufstehen</small></button>
        <button id="stop">■<small>Stopp</small></button>
        <button id="snap">📷<small>Foto</small></button>
      </div>
      <div class="grid">
        <button data-q="0">SD<small>640×360</small></button>
        <button data-q="1">HQ<small>960×540</small></button>
        <button data-q="2">HD<small>1280×720</small></button>
      </div>
      <button class="talk" id="talk">🎤 Halten zum Sprechen</button>
      <div class="hint" id="talkhint">Tastatur: WASD/Pfeile fahren · Q/E Kamera · L Licht · Leertaste sprechen</div>
    </div>
    <div class="card"><div class="lbl">Kamera</div><div class="cam" id="cam"><span class="arr" style="top:4px">▲</span><div class="knob" id="ck"></div><span class="arr" style="bottom:4px">▼</span></div></div>
  </div>
  <div class="lock" id="lock" hidden>
    <form class="lockbox" id="lockf" autocomplete="off">
      <div class="lockico">🔒</div>
      <div class="locktitle">Steuerung gesperrt</div>
      <div class="hint">Rover-Passwort eingeben, um zu fahren und zu steuern.<br>Bild und Sensoren bleiben sichtbar.</div>
      <input type="password" id="lockpw" placeholder="Rover-Passwort" autocomplete="current-password">
      <button type="submit" id="lockbtn">Entsperren</button>
      <div class="lockerr" id="lockerr"></div>
    </form>
  </div>
  </div>
</div>`;

class AppbotRileyPanel extends HTMLElement {
  constructor() {
    super();
    this._st = {};
    this._jv = null; this._jt = null;      // Fahr-Joystick
    this._hw = null; this._ht = null;      // Kamera-Joystick
    this._kdir = null; this._kt = null; this._down = new Set();   // Tastatur
    this._tok = sessionStorage.getItem(TOK_KEY) || "";            // Freischaltung der Steuerung
    this._locked = false;
  }

  set hass(h) { this._hass = h; if (this._menu) this._menu.hass = h; if (!this._built && this.isConnected) this._build(); }
  set narrow(n) { this._narrow = n; if (this._menu) this._menu.narrow = n; }
  set panel(p) { this._panel = p; }

  connectedCallback() { if (this._hass && !this._built) this._build(); else if (this._built) this._start(); }
  disconnectedCallback() { this._stopAll(); }

  // ---------- Hilfen ----------
  $(id) { return this.shadowRoot.getElementById(id); }
  _fetch(path, init = {}) {
    if (this._tok) init.headers = Object.assign({}, init.headers, { "X-Rover-Token": this._tok });
    if (this._hass.fetchWithAuth) return this._hass.fetchWithAuth(path, init);
    init.headers = Object.assign({}, init.headers, { Authorization: "Bearer " + this._hass.auth.data.access_token });
    return fetch(path, init);
  }
  cmd(c, o = {}) {
    return this._fetch(API + "/cmd", { method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify(Object.assign({ c }, o)) })
      .then(r => { if (r.status === 403) { this._setLocked(true); return {}; } return r.json(); }).catch(() => ({}));
  }
  async _signed(path) {
    const r = await this._hass.callWS({ type: "auth/sign_path", path, expires: 6 * 3600 });
    return r.path;
  }

  // ---------- Aufbau ----------
  _build() {
    this._built = true;
    const root = this.attachShadow({ mode: "open" });
    root.innerHTML = `<style>${CSS}</style>${HTML}`;
    this._menu = this.$("menu"); this._menu.hass = this._hass; this._menu.narrow = this._narrow;
    this._wireJoystick(); this._wireCamera(); this._wireButtons(); this._wireTalk(); this._wireLock();
    this._onKeyDown = e => this._key(e, true); this._onKeyUp = e => this._key(e, false);
    this._onBlur = () => this._releaseAll();
    this._start();
  }

  _start() {
    this._poll(); clearInterval(this._pt); this._pt = setInterval(() => this._poll(), 1000);
    this._video();
    window.addEventListener("keydown", this._onKeyDown); window.addEventListener("keyup", this._onKeyUp);
    window.addEventListener("blur", this._onBlur);
  }

  _stopAll() {
    clearInterval(this._pt); this._pt = null;
    this._releaseAll();
    this._stopAudio(); this._talkStop();
    const v = this.$ && this.shadowRoot && this.$("v"); if (v) v.src = "";
    window.removeEventListener("keydown", this._onKeyDown); window.removeEventListener("keyup", this._onKeyUp);
    window.removeEventListener("blur", this._onBlur);
  }

  _releaseAll() {
    if (this._jt) this._joyEnd(); if (this._ht) this._camEnd();
    this._down.clear(); if (this._kdir) this._keyDrive(null);
  }

  async _video() {
    const v = this.$("v");
    try { v.src = await this._signed(API + "/stream.mjpg"); } catch (e) { /* Status zeigt Fehler */ }
    v.onerror = () => setTimeout(() => { if (this._pt) this._video(); }, 2000);
  }

  _poll() {
    this._fetch(API + "/status").then(r => r.json()).then(s => {
      this._st = s;
      this._setLocked(!!s.locked && !s.unlocked);
      this.$("relock").hidden = !(s.locked && s.unlocked);
      this.$("cdot").classList.toggle("ok", !!s.connected);
      this.$("ctxt").textContent = s.connected ? "verbunden" : "keine Verbindung";
      if (s.battery_pct != null) {
        const b = this.$("bfill"); b.style.width = (s.battery_pct * 0.9) + "%";
        b.style.background = s.battery_pct < 20 ? "var(--bad)" : s.battery_pct < 45 ? "var(--warn)" : "var(--on)";
        this.$("btxt").textContent = s.battery_pct + "% · " + (s.battery_mv / 1000).toFixed(2) + " V" + (s.charging ? " ⚡" : "");
      }
      this.$("dock").textContent = s.dock_text || "–";
      this.$("fps").textContent = (s.fps || 0) + " fps";
      this.$("dockhint").style.display = (s.dock === "D" || s.charging) ? "block" : "none";
      this.$("light").classList.toggle("on", !!s.light);
      this.$("listen").classList.toggle("on", !!s.listen);
      this.$("alert").classList.toggle("on", !!s.alert);
      this.shadowRoot.querySelectorAll("[data-q]").forEach(b => b.classList.toggle("on", +b.dataset.q === s.quality));
      for (const k of ["light", "listen", "alert"])
        this.shadowRoot.querySelector(`[data-proxy="${k}"]`).classList.toggle("on", !!s[k]);
      this.$("rq").textContent = ["SD", "HQ", "HD"][s.quality || 0];
    }).catch(() => { this.$("cdot").classList.remove("ok"); this.$("ctxt").textContent = "Home Assistant nicht erreichbar"; });
  }

  // ---------- Sperre (Rover-Passwort) ----------
  _setLocked(v) {
    if (v === this._locked) return;
    this._locked = v;
    this.$("lock").hidden = !v;
    if (v) {
      if (this._tok) { this._tok = ""; sessionStorage.removeItem(TOK_KEY); }
      this._releaseAll(); this._talkStop();
      if (this._st.listen) this._stopAudio();
    }
  }
  _wireLock() {
    const f = this.$("lockf"), pw = this.$("lockpw"), btn = this.$("lockbtn"), err = this.$("lockerr");
    f.addEventListener("submit", async e => {
      e.preventDefault();
      if (!pw.value) { pw.focus(); return; }
      btn.disabled = true; err.textContent = "";
      try {
        const r = await this._fetch(API + "/unlock", { method: "POST", headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ password: pw.value }) }).then(x => x.json());
        if (r.ok) {
          this._tok = r.token || ""; if (this._tok) sessionStorage.setItem(TOK_KEY, this._tok);
          pw.value = ""; this._setLocked(false); this._poll();
        } else if (r.err === "blocked") {
          err.textContent = `Zu viele Versuche – bitte ${r.wait} s warten.`;
        } else {
          err.textContent = "Falsches Passwort."; pw.select();
        }
      } catch (x) { err.textContent = "Home Assistant nicht erreichbar."; }
      btn.disabled = false;
    });
    this.$("relock").addEventListener("click", async () => {
      await this._fetch(API + "/unlock", { method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ lock: true }) }).catch(() => {});
      this._setLocked(true); this.$("relock").hidden = true;
    });
  }

  // ---------- Fahr-Joystick (wie App, Sample4Mixed$89) ----------
  _wireJoystick() {
    const j = this.$("joy");
    j.addEventListener("pointerdown", e => {
      j.setPointerCapture(e.pointerId); j.classList.add("held");
      this._jv = null; this._joyMove(e);
      clearInterval(this._jt); this._jt = setInterval(() => this._joySend(), 150);
    });
    j.addEventListener("pointermove", e => { if (this._jt) this._joyMove(e); });
    j.addEventListener("pointerup", () => this._joyEnd());
    j.addEventListener("pointercancel", () => this._joyEnd());
  }
  _joySend() { if (this._jv) this.cmd("drive", { l: this._jv[0], r: this._jv[1], ms: 400 }); }
  _joyMove(e) {
    const j = this.$("joy"), b = j.getBoundingClientRect(), R = b.width / 2 - 20;
    let x = e.clientX - b.left - b.width / 2, y = e.clientY - b.top - b.height / 2;
    const m = Math.hypot(x, y); if (m > R) { x *= R / m; y *= R / m; }
    this.$("jk").style.transform = `translate(${x}px,${y}px)`;
    const v = x / R * 100, w = y / R * 100; let l = 0, r = 0;
    if (Math.abs(v) >= 10 || Math.abs(w) >= 10) {
      if (Math.abs(w) <= Math.abs(v)) { const s = Math.trunc(Math.abs(v) * 799 / 100) + 200; [l, r] = v > 0 ? [s, -s] : [-s, s]; }
      else { const s = Math.trunc(Math.abs(w) * 799 / 100) + 200; [l, r] = w < 0 ? [s, s] : [-s, -s]; }
    }
    if (!this._jv || this._jv[0] !== l || this._jv[1] !== r) { this._jv = [l, r]; this._joySend(); }
  }
  _joyEnd() {
    clearInterval(this._jt); this._jt = null; this._jv = null;
    this.$("joy").classList.remove("held"); this.$("jk").style.transform = ""; this.cmd("stop");
  }

  // ---------- Kamera-Joystick (wie App, Sample4Mixed$90) ----------
  _wireCamera() {
    const c = this.$("cam");
    c.addEventListener("pointerdown", e => { c.setPointerCapture(e.pointerId); c.classList.add("held"); this._hw = null; this._camMove(e); clearInterval(this._ht); this._ht = setInterval(() => this._camSend(), 150); });
    c.addEventListener("pointermove", e => { if (this._ht) this._camMove(e); });
    c.addEventListener("pointerup", () => this._camEnd());
    c.addEventListener("pointercancel", () => this._camEnd());
  }
  _camSend() { if (this._hw) this.cmd("head", { where: this._hw, ms: 400 }); }
  _camMove(e) {
    const c = this.$("cam"), b = c.getBoundingClientRect(), R = b.height / 2 - 30;
    let y = e.clientY - b.top - b.height / 2; y = Math.max(-R, Math.min(R, y));
    this.$("ck").style.transform = `translateY(${y}px)`;
    const w = y / R * 100, where = w < -10 ? "up" : w > 10 ? "down" : "stop";
    if (where !== this._hw) { this._hw = where; this._camSend(); }
  }
  _camEnd() {
    clearInterval(this._ht); this._ht = null; this._hw = null;
    this.$("cam").classList.remove("held"); this.$("ck").style.transform = ""; this.cmd("head", { where: "stop" });
  }

  // ---------- Knoepfe ----------
  _wireButtons() {
    const on = (id, fn) => this.$(id).addEventListener("click", fn);
    on("light", () => this.cmd("light", { on: !this._st.light }).then(() => this._poll()));
    on("alert", () => this.cmd("alert", { on: !this._st.alert }).then(() => this._poll()));
    on("listen", () => { const o = !this._st.listen; this.cmd("listen", { on: o }).then(() => this._poll()); o ? this._startAudio() : this._stopAudio(); });
    on("dockb", () => this.cmd("dock"));
    on("undock", () => { if (confirm("Von der Ladestation abfahren?")) this.cmd("undock"); });
    on("cancel", () => this.cmd("cancel"));
    on("standup", () => this.cmd("standup"));
    on("stop", () => { this._releaseAll(); this.cmd("stop"); this.cmd("head", { where: "stop" }); });
    on("snap", async () => {
      const r = await this._fetch(API + "/snapshot.jpg"); if (!r.ok) return;
      const a = document.createElement("a"); a.href = URL.createObjectURL(await r.blob());
      a.download = "rover-" + new Date().toISOString().replace(/[:.]/g, "-") + ".jpg"; a.click();
    });
    this.shadowRoot.querySelectorAll("[data-q]").forEach(b =>
      b.addEventListener("click", () => this.cmd("quality", { q: +b.dataset.q }).then(() => this._poll())));
    // Querformat-Leisten: dieselben Funktionen wie die Knoepfe in der Mitte
    this.shadowRoot.querySelectorAll("[data-proxy]").forEach(b =>
      b.addEventListener("click", () => this.$(b.dataset.proxy).click()));
    on("rq", () => this.cmd("quality", { q: ((this._st.quality || 0) + 1) % 3 }).then(() => this._poll()));
    const full = this.$("rfull");
    if (!document.fullscreenEnabled) full.hidden = true;
    full.addEventListener("click", () => document.fullscreenElement
      ? document.exitFullscreen().catch(() => {}) : this.requestFullscreen().catch(() => {}));
  }

  // ---------- Tastatur ----------
  _key(e, isDown) {
    if (!this.isConnected || this._locked || e.composedPath().some(n => n.tagName === "INPUT" || n.tagName === "TEXTAREA")) return;
    const k = e.key.toLowerCase();
    const map = { w: "f", arrowup: "f", s: "b", arrowdown: "b", a: "l", arrowleft: "l", d: "r", arrowright: "r" };
    if (map[k]) {
      e.preventDefault(); if (e.repeat) return;
      if (isDown) { this._down.add(k); this._keyDrive(map[k]); }
      else { this._down.delete(k); const rest = [...this._down].pop(); this._keyDrive(rest ? map[rest] : null); }
    } else if (k === "q" || k === "e") {
      if (e.repeat) return;
      if (isDown) { this._hw = k === "q" ? "up" : "down"; this._camSend(); clearInterval(this._ht); this._ht = setInterval(() => this._camSend(), 150); }
      else this._camEnd();
    } else if (k === "l" && isDown && !e.repeat) this.$("light").click();
    else if (k === " ") { e.preventDefault(); if (e.repeat) return; isDown ? this._talkStart() : this._talkStop(); }
  }
  _keyDrive(d) {
    if (d === this._kdir) return; this._kdir = d; clearInterval(this._kt);
    if (!d) { this.cmd("stop"); return; }
    const vec = { f: [1, 1], b: [-1, -1], l: [-1, 1], r: [1, -1] }[d];
    const send = () => this.cmd("drive", { l: vec[0] * 999, r: vec[1] * 999, ms: 400 });
    send(); this._kt = setInterval(send, 150);
  }

  // ---------- Ton hoeren (PCM16 8000 Hz) ----------
  async _startAudio() {
    this._stopAudio();
    this._actx = this._actx || new AudioContext(); await this._actx.resume();
    let playT = this._actx.currentTime + 0.3, rest = new Uint8Array(0);
    const res = await this._fetch(API + "/audio"); const reader = res.body.getReader(); this._areader = reader;
    while (this._areader === reader) {
      const { value, done } = await reader.read().catch(() => ({ done: true })); if (done) break;
      const buf = new Uint8Array(rest.length + value.length); buf.set(rest); buf.set(value, rest.length);
      const n = buf.length >> 1; rest = buf.slice(n * 2); if (!n) continue;
      const dv = new DataView(buf.buffer, 0, n * 2), ab = this._actx.createBuffer(1, n, 8000), ch = ab.getChannelData(0);
      for (let i = 0; i < n; i++) ch[i] = dv.getInt16(i * 2, true) / 32768;
      const src = this._actx.createBufferSource(); src.buffer = ab; src.connect(this._actx.destination);
      const now = this._actx.currentTime;
      if (playT < now || playT > now + 1) playT = now + 0.15;
      src.start(playT); playT += ab.duration;
    }
  }
  _stopAudio() { if (this._areader) { this._areader.cancel().catch(() => {}); this._areader = null; } }

  // ---------- Sprechen (Mikrofon -> 11025 Hz PCM16) ----------
  _wireTalk() {
    const t = this.$("talk");
    if (!window.isSecureContext) this.$("talkhint").textContent = "Sprechen braucht HTTPS (z. B. über deinen Fernzugang).";
    for (const b of [t, this.$("rtalk")]) {
      b.addEventListener("pointerdown", e => { b.setPointerCapture(e.pointerId); this._talkStart(); });
      b.addEventListener("pointerup", () => this._talkStop());
      b.addEventListener("pointercancel", () => this._talkStop());
    }
  }
  async _talkStart() {
    if (this._talking) return; this._talking = true; this.$("talk").classList.add("held"); this.$("rtalk").classList.add("held");
    try {
      this._mctx = this._mctx || new AudioContext(); await this._mctx.resume();
      this._mic = this._mic || await navigator.mediaDevices.getUserMedia({ audio: { echoCancellation: true, noiseSuppression: true } });
      const src = this._mctx.createMediaStreamSource(this._mic); const proc = this._mctx.createScriptProcessor(2048, 1, 1);
      const ratio = this._mctx.sampleRate / 11025; let pos = 0;
      proc.onaudioprocess = e => {
        if (!this._talking) return; const x = e.inputBuffer.getChannelData(0); const out = [];
        for (; pos < x.length; pos += ratio) { const v = Math.max(-1, Math.min(1, x[Math.floor(pos)])); out.push(v * 32767 | 0); }
        pos -= x.length;
        this._fetch(API + "/talk", { method: "POST", body: new Int16Array(out).buffer }).catch(() => {});
      };
      src.connect(proc); proc.connect(this._mctx.destination); this._proc = proc;
      await this.cmd("talk", { on: true });
    } catch (err) { this.$("talkhint").textContent = "Mikrofon nicht verfügbar: " + err.message; this._talkStop(); }
  }
  _talkStop() {
    if (!this._talking) return; this._talking = false; this.$("talk").classList.remove("held"); this.$("rtalk").classList.remove("held");
    if (this._proc) { this._proc.disconnect(); this._proc = null; }
    this.cmd("talk", { on: false });
  }
}

if (!customElements.get("appbot-riley-panel")) customElements.define("appbot-riley-panel", AppbotRileyPanel);
