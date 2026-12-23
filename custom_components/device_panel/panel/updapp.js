/**
 * App "Updates" (seit 2.164.0 als "Geräte-Updates", docs/mockups/updates-v1, Variante A; seit 2.188.0 alle Updates, die Home Assistant kennt: Geräte, Apps,
 * HACS, Home Assistant Core, Betriebssystem, Supervisor): alle offenen Updates in einem Fenster. Chips nach Art und Integration
 * wählen vor, die Kästchen vorne verfeinern, ein Knopf startet die Auswahl nach einer Rückfrage. Updates, die Home Assistant oder den Rechner neu
 * starten (Core, Betriebssystem), sind nie vorgewählt, nur eines davon je Start; der Server lässt sie zuletzt und allein laufen. Der Server (update_queue.py) arbeitet die Auswahl
 * ab, höchstens drei Updates gleichzeitig und eines je Integration; das Fenster darf zu sein. Die Zahlen kommen von device_panel/updates_list,
 * der Fortschritt (Prozent, Neustart) direkt aus dem Zustand der Update-Entität in hass.states. Nur für Administratoren.
 */

const REFRESH_MS = 3000;
// Merkmal "Backup" der Update-Entität (UpdateEntityFeature.BACKUP)
const FEATURE_BACKUP = 8;

export class UpdApp {
  constructor(host, deps) {
    this.host = host;
    this.h = deps;
    this.data = { available: [], queue: [] };
    this.error = "";
    // view: "list" (Auswahl), "run" (Stand der gestarteten); step: "list" oder "confirm" (Rückfrage vor dem Start)
    this.ui = { view: "list", step: "list", filter: "all", sel: new Set(), backup: true, restartAfter: false, busy: false, loaded: false };
    this._timer = null;
    this._sig = "";
  }

  t(key, ...args) {
    return this.host._t(key, ...args);
  }

  get dlg() {
    return this.host.shadowRoot.querySelector("dialog.updapp-dlg");
  }

  // --- Öffnen und Schliessen ---------------------------------------------------

  async open() {
    const dlg = this.dlg;
    if (!dlg) return;
    if (!dlg.open) {
      this.ui = { view: "list", step: "list", filter: "all", sel: new Set(), backup: true, restartAfter: false, busy: false, loaded: false };
      this.error = "";
      this.actError = "";
      this.frame();
      if (typeof dlg.showModal === "function") dlg.showModal();
      else dlg.setAttribute("open", "");
    }
    await this.load();
    // Vor der Antwort geschlossen: kein Takt für ein Fenster, das niemand sieht
    if (!this.dlg?.open) return;
    window.clearInterval(this._timer);
    this._timer = window.setInterval(() => {
      if (document.visibilityState !== "hidden") this.load();
    }, REFRESH_MS);
  }

  close() {
    window.clearInterval(this._timer);
    this._timer = null;
    const dlg = this.dlg;
    if (dlg?.open) {
      if (typeof dlg.close === "function") dlg.close();
      else dlg.removeAttribute("open");
    }
  }

  bind(dlg) {
    dlg.addEventListener("close", () => {
      window.clearInterval(this._timer);
      this._timer = null;
    });
    dlg.addEventListener("click", (ev) => {
      if (ev.target === dlg) {
        const r = dlg.getBoundingClientRect();
        if (ev.clientY < r.top || ev.clientY > r.bottom || ev.clientX < r.left || ev.clientX > r.right) this.close();
        return;
      }
      const el = ev.target.closest("[data-ua]");
      if (!el) return;
      const act = el.dataset.ua;
      if (act === "close") this.close();
      else if (act === "check") this.check();
      // Wie in der Kopfzeile des Launchers: immer erst die Rückfrage, die sichere Antwort hat den Fokus (seit 2.211.0)
      else if (act === "restart") this.host._askRestart(() => this.restartNow());
      else if (act === "filter") this.setFilter(el.dataset.key);
      else if (act === "next") {
        this.ui.step = "confirm";
        this.render();
      } else if (act === "back") {
        this.ui.step = "list";
        this.render();
      } else if (act === "go") this.start([...this.ui.sel]);
      else if (act === "retry") this.start([el.dataset.entity]);
      else if (act === "tolist") {
        this.ui.view = "list";
        this.ui.step = "list";
        this.render();
      } else if (act === "info") {
        // Einzelnes Update mit Release Notes im bekannten Fenster (2.161.0), darüber gelegt; ohne Gerät im Panel (Apps, HACS, Home Assistant) der Dialog von Home Assistant
        // Auch mit Gerät, das das Panel nicht zeigt (zum Beispiel das Dienst-Gerät von HACS): _openUpdate fände es nicht und täte nichts
        if (el.dataset.device && this.host._devices.some((d) => d.id === el.dataset.device)) this.host._openUpdate(el.dataset.entity, el.dataset.device);
        else this.host._openMoreInfo(el.dataset.entity);
      }
    });
    dlg.addEventListener("change", (ev) => {
      const el = ev.target;
      if (el.matches?.("[data-ua-sel]")) {
        if (el.checked) {
          this.ui.sel.add(el.dataset.uaSel);
          // Nur ein Update mit Neustart je Start: ein zweites (Core und Betriebssystem) nimmt das erste heraus
          if (this.byId(el.dataset.uaSel)?.restart) for (const u of this.data.available) if (u.restart && u.entity_id !== el.dataset.uaSel) this.ui.sel.delete(u.entity_id);
        } else this.ui.sel.delete(el.dataset.uaSel);
        this.render();
      } else if (el.matches?.("[data-ua-backup]")) this.ui.backup = el.checked;
      else if (el.matches?.("[data-ua-restart]")) {
        this.ui.restartAfter = el.checked;
        // Angewählt: orange umrandet wie der Hinweis "Neustart nötig"
        el.closest(".ua-ropt")?.classList.toggle("on", el.checked);
      }
    });
  }

  // --- Daten -----------------------------------------------------------------

  async load() {
    // Ein Start zwischen Frage und Antwort überholt diese Antwort: sie zeigte noch die Warteschlange von vorher
    const seq = (this._seq = (this._seq || 0) + 1);
    try {
      const res = await this.host._hass.callWS({ type: "device_panel/updates_list" });
      if (seq !== this._seq) return;
      this.data = res;
      this.host._updCount = res.available.length;
      // Der Neustart-Hinweis gilt auch für den Launcher und die Punkte in der Kopfzeile (seit 2.258.0): nicht erst mit dem nächsten Abruf der Liste
      if (Array.isArray(res.restart_needed)) this.host._restartNeeded = res.restart_needed;
      this.host._gearDot?.(true);
      this.host._apps?.paintDots?.();
      this.error = "";
      const active = res.queue.some((q) => q.status === "waiting" || q.status === "running");
      if (!this.ui.loaded) {
        // Bei der ersten Antwort (auch wenn der erste Versuch scheiterte): läuft schon etwas, gleich den Stand zeigen; sonst alles vorwählen
        this.ui.view = active ? "run" : "list";
        this.ui.sel = new Set(res.available.filter((u) => !u.restart).map((u) => u.entity_id));
      }
      this.ui.loaded = true;
      // Was nicht mehr offen ist, aus der Auswahl nehmen
      const open = new Set(res.available.map((u) => u.entity_id));
      for (const id of [...this.ui.sel]) if (!open.has(id)) this.ui.sel.delete(id);
    } catch (err) {
      if (seq !== this._seq) return;
      // Verbindung weg (Home Assistant startet gerade neu, Handy im Ruhezustand): kein Fehlerbild, der nächste Takt holt den Stand neu (seit 2.213.0).
      // Vorher stand nach einem Neustart aus diesem Fenster eine rote Zeile "result".
      if (!this.h.isConnectionError?.(err)) this.error = this.h.errText(err);
    }
    this.render();
  }

  // Nach neuen Updates suchen (seit 2.200.0): wie "Nach Updates suchen" in den Einstellungen von Home Assistant ruft das Panel
  // homeassistant.update_entity für alle Update-Entitäten auf. Das lässt Home Assistant (über den Supervisor), Apps und Geräte neu fragen. Der Marketplace
  // fragt seine Quellen damit nicht neu (er prüft selbst nur alle paar Stunden, siehe README: eigene App "Aktion").
  async check() {
    if (this.ui.checking) return;
    this.ui.checking = true;
    this.ui.checkMsg = null;
    window.clearTimeout(this._checkTimer);
    this.render();
    const hass = this.host._hass;
    const ids = Object.keys(hass?.states || {}).filter((k) => k.startsWith("update."));
    let failed = "";
    try {
      if (ids.length) await this.host._callService("homeassistant", "update_entity", { entity_id: ids });
    } catch (err) {
      failed = this.h.errText(err);
    }
    await this.load();
    this.ui.checking = false;
    this.ui.checkState = failed ? "err" : "ok";
    this.ui.checkMsg = failed ? { kind: "err", text: this.t("appupCheckFail", failed) } : { kind: "ok", text: this.t("appupChecked", this.data.available.length) };
    this.render();
    // Grüner bzw. roter Knopf und Hinweis bleiben kurz stehen
    this._checkTimer = window.setTimeout(() => {
      this.ui.checkState = "";
      this.ui.checkMsg = null;
      this.render();
    }, 6000);
  }

  // Neustart aus diesem Fenster (seit 2.213.0): der Hinweis steht hier im Fenster (der Hinweis des Launchers läge darunter); bricht die Verbindung ab,
  // ist das der Neustart selbst und kein Fehler
  async restartNow() {
    window.clearTimeout(this._checkTimer);
    this.ui.checkMsg = { kind: "ok", text: this.t("restartStarting") };
    this.render();
    try {
      await this.host._callService("homeassistant", "restart", {});
    } catch (err) {
      if (this.h.isConnectionError?.(err)) return;
      this.ui.checkMsg = { kind: "err", text: `${this.t("verRestartError")} ${this.h.errText(err)}` };
      this.render();
    }
  }

  byId(id) {
    return this.data.available.find((u) => u.entity_id === id);
  }

  // Aus set hass: nur neu zeichnen, wenn sich Zustand oder Prozent einer gezeigten Update-Entität geändert haben
  onHass() {
    if (!this.dlg?.open) return;
    const states = this.host._hass?.states || {};
    const ids = [...this.data.queue, ...this.data.available].map((u) => u.entity_id);
    const sig = ids.map((id) => { const s = states[id]; return s ? `${s.state}|${s.attributes?.in_progress}|${s.attributes?.update_percentage}` : "-"; }).join(",");
    if (sig === this._sig) return;
    this._sig = sig;
    this.render();
  }

  // Zeilen: Name des Geräts oder der Entität, Art (Apps, HACS, Home Assistant) oder Integration (Anzeigename), Versionen
  info(u) {
    const d = u.device_id ? this.host._devices.find((x) => x.id === u.device_id) : null;
    const kind = u.kind || "devices";
    return { name: d?.name || u.title, integ: kind === "devices" ? this.host._scopeName(u.platform) : this.t(`appupKind_${kind}`) };
  }

  // Symbol der Zeile (seit 2.188.2): das Logo der Integration wie in der Geräteliste (Geräte: ihre Integration, HACS: HACS, Apps: Supervisor,
  // Home Assistant: Home Assistant); Logos kommen vom Brand-Dienst der eigenen Instanz, ohne Logo stehen die Anfangsbuchstaben der Integration oder Art
  badge(u) {
    const kind = u.kind || "devices";
    const domain = kind === "devices" ? u.platform : kind === "hacs" ? (u.platform || "hacs") : kind === "addons" ? "hassio" : "homeassistant";
    // Apps (seit 2.201.0): das eigene Symbol der App, wie es Home Assistant zeigt (entity_picture der Update-Entität, /api/hassio/addons/<Name>/icon); nur ein
    // Pfad dieser Instanz, nie eine fremde Adresse (nichts geht ins Internet). Ohne Symbol bleibt das Logo des Supervisors.
    if (kind === "addons") {
      const pic = this.host._hass?.states?.[u.entity_id]?.attributes?.entity_picture;
      if (typeof pic === "string" && /^\/[^/\\]/.test(pic)) {
        const src = this.host._hass.hassUrl ? this.host._hass.hassUrl(pic) : pic;
        return `<span class="ibadge has-img"><img src="${this.h.escape(src)}" alt="" width="22" height="22" draggable="false"></span>`;
      }
    }
    // HACS und Marketplace (seit 2.238.1): ist es eine Integration, die in dieser Instanz läuft, zeigt die Zeile ihr eigenes Logo vom Brand-Dienst der
    // Instanz (auch das lokale brand/icon.png einer von Hand hinzugefügten Integration, die nicht im öffentlichen Katalog steht); ohne Logo bleibt das von HACS
    if (kind === "hacs") {
      const own = this.brandDomain(u);
      if (own && this.host._brandSrc(own)) return this.host._ibadge(own, this.info(u).integ);
    }
    return this.host._ibadge(domain, this.info(u).integ);
  }

  // Domain der Integration hinter einem HACS-Update: aus dem Bild der Update-Entität (HACS verweist auf brands.home-assistant.io/_/<domain>/…), sonst aus
  // dem Namen des GitHub-Projekts (release_url, "ha-alarmageddon" gibt "alarmageddon") oder dem Titel; nur eine, die in dieser Instanz geladen ist
  // (hass.config.components), nie ein geratener Name. Keine, wenn es keine Integration ist (Karte, Design).
  brandDomain(u) {
    const hass = this.host._hass;
    const attrs = hass?.states?.[u.entity_id]?.attributes || {};
    const loaded = new Set(hass?.config?.components || []);
    const slug = (x) => String(x || "").toLowerCase().replace(/^(ha|hass|homeassistant)[-_]/, "").replace(/[^a-z0-9]+/g, "_").replace(/^_+|_+$/g, "");
    const cand = [];
    const pic = String(attrs.entity_picture || "").match(/\/(?:_|integration)\/([a-z0-9_]+)\/(?:dark_)?(?:icon|logo)/i);
    if (pic) cand.push(pic[1].toLowerCase());
    const repo = String(attrs.release_url || "").match(/github\.com\/[^/]+\/([^/?#]+)/i);
    if (repo) cand.push(slug(repo[1]));
    cand.push(slug(u.title || u.name));
    return cand.find((c) => c && c !== "hacs" && loaded.has(c)) || null;
  }

  // Chip einer Zeile: Geräte nach Integration, alles andere nach Art
  groupKey(u) {
    return !u.kind || u.kind === "devices" ? u.platform : `kind:${u.kind}`;
  }

  // Welches Update startet was neu: Home Assistant oder den Rechner (Hinweis in der Zeile und in der Rückfrage)
  restartKind(u) {
    return !u.restart ? "" : u.entity_id.includes("operating_system") ? "os" : "core";
  }

  async start(ids) {
    if (!ids.length || this.ui.busy) return;
    this.ui.busy = true;
    this.render();
    try {
      const res = await this.host._hass.callWS({ type: "device_panel/updates_start", entity_ids: ids, backup: this.ui.backup && this.backupPossible(ids), restart_after: this.restartOption(ids) && this.ui.restartAfter });
      this._seq = (this._seq || 0) + 1;
      this.data.queue = res.queue;
      this.data.restart_after = Boolean(res.restart_after);
      // Der Schalter gilt nur für diesen Start und steht danach wieder auf aus
      this.ui.restartAfter = false;
      this.ui.view = "run";
      this.ui.step = "list";
      this.actError = "";
    } catch (err) {
      // Bleibt bis zum nächsten Start stehen: der Takt lädt alle paar Sekunden erfolgreich und leerte den Fehler sonst
      this.actError = this.h.errText(err);
      this.ui.step = "list";
    }
    this.ui.busy = false;
    this.render();
  }

  // Schalter "Danach Home Assistant neu starten" (seit 2.261.0): nur mit einer Integration aus dem Marketplace in der Auswahl (seit 2.269.0; Firmware, Apps
  // und Karten brauchen keinen Neustart) und ohne Update, das selbst neu startet (Core, Betriebssystem)
  restartOption(ids) {
    const picked = ids.map((id) => this.byId(id));
    return picked.some((u) => u?.needs_restart) && !picked.some((u) => u?.restart);
  }

  restartOptHtml(ids) {
    if (!this.restartOption(ids)) return "";
    const { escape } = this.h;
    return `<label class="ua-ropt${this.ui.restartAfter ? " on" : ""}"><span class="switch"><input type="checkbox" data-ua-restart ${this.ui.restartAfter ? "checked" : ""}><span></span></span><span>${escape(this.t("appupRestartAfter"))}<small>${escape(this.t("appupRestartAfterHint"))}</small></span></label>`;
  }

  backupPossible(ids) {
    const by = new Map(this.data.available.map((u) => [u.entity_id, u]));
    return ids.some((id) => (by.get(id)?.features || 0) & FEATURE_BACKUP);
  }

  setFilter(key) {
    this.ui.filter = key;
    // Der Chip wählt genau seine Einträge vor ("Alle": alle); ein Update mit Neustart nur auf ausdrücklichen Wunsch (der Chip "Home Assistant" nimmt eines)
    const items = this.data.available.filter((u) => key === "all" || this.groupKey(u) === key);
    const sel = items.filter((u) => !u.restart);
    const restart = key === "all" ? null : items.find((u) => u.restart);
    this.ui.sel = new Set([...sel, ...(restart ? [restart] : [])].map((u) => u.entity_id));
    this.ui.step = "list";
    this.render();
  }

  // --- Anzeige ---------------------------------------------------------------

  frame() {
    const { escape, mdi } = this.h;
    this.dlg.innerHTML = `<div class="dlg-head"><span class="dlg-avatar app app-updates">${mdi("verUp", 28)}</span>
        <div class="dlg-title"><h2>${escape(this.t("appupTitle"))}</h2><div class="dlg-sub" data-ua-sub></div></div>
        <span class="dlg-acts">${this.host._hass?.user?.is_admin !== false ? `<button type="button" class="dlg-act ua-pw" data-ua="restart" title="${escape(this.t("appsRestart"))}" aria-label="${escape(this.t("appsRestart"))}">${mdi("power", 18)}</button>` : ""}<button type="button" class="dlg-act" data-ua="check" data-ua-check title="${escape(this.t("appupCheck"))}" aria-label="${escape(this.t("appupCheck"))}">${mdi("reset", 18)}</button><span class="dlg-sep" aria-hidden="true"></span></span>
        <button type="button" class="dlg-close" data-ua="close" title="${escape(this.t("close"))}" aria-label="${escape(this.t("close"))}">${mdi("close", 18)}</button></div>
      <div class="dlg-body" data-ua-body></div><div class="dlg-actions" data-ua-foot></div>`;
    this.render();
  }

  // Integrationen, deren Dateien neuer sind als der laufende Code (seit 2.212.0): erst ein Neustart von Home Assistant macht sie aktiv.
  // Der Server vergleicht die Version im manifest.json auf der Platte mit der geladenen (restart_pending.py), egal woher das Update kam.
  restartHtml() {
    const list = this.data?.restart_needed || [];
    if (!list.length || this.host._hass?.user?.is_admin === false) return "";
    const { escape, mdi } = this.h;
    const names = list.map((x) => `${x.name} (${x.running} → ${x.installed})`).join(", ");
    return `<div class="ua-rst" role="status"><span class="ua-rst-ic" aria-hidden="true">${mdi("power", 18)}</span><div class="ua-rst-t"><b>${escape(this.t("appupRestartNeeded"))}</b><small>${escape(this.t("appupRestartWhich", names))}</small></div><button type="button" class="dlg-btn" data-ua="restart">${mdi("power", 16)}${escape(this.t("restartYes"))}</button></div>`;
  }

  render() {
    const dlg = this.dlg;
    const body = dlg?.querySelector("[data-ua-body]");
    if (!body) return;
    const { escape } = this.h;
    const t = (k, ...a) => this.t(k, ...a);
    const scroll = body.scrollTop;
    const run = this.ui.view === "run" && this.data.queue.length > 0;
    const avail = this.data.available;
    const sub = dlg.querySelector("[data-ua-sub]");
    const foot = dlg.querySelector("[data-ua-foot]");
    // Knopf "Nach Updates suchen": dreht sich während der Suche, danach kurz grün (Erfolg) oder rot (Fehler)
    const cb = dlg.querySelector("[data-ua-check]");
    if (cb) {
      cb.disabled = Boolean(this.ui.checking);
      cb.classList.toggle("run-ok", this.ui.checkState === "ok");
      cb.classList.toggle("run-err", this.ui.checkState === "err");
      cb.innerHTML = this.ui.checking ? `<span class="ap-spin">${this.h.mdi("reset", 18)}</span>` : this.h.mdi(this.ui.checkState === "ok" ? "check" : this.ui.checkState === "err" ? "close" : "reset", 18);
    }
    const closeBtn = (cls = "") => `<button type="button" class="dlg-btn${cls}" data-ua="close">${this.h.mdi("close", 18)}${escape(t("close"))}</button>`;
    const err = [this.actError, this.error].filter(Boolean).map((x) => `<div class="dlg-error">${escape(x)}</div>`).join("");
    const rst = this.restartHtml();
    if (!this.ui.loaded) {
      sub.textContent = "";
      this.h.setInner(body, `<div class="ver-prog"><i></i></div>`);
      this.h.setInner(foot, closeBtn());
      return;
    }
    // Abgleich statt Ersetzen (seit 2.261.3): die Ansicht wird alle 3 Sekunden neu berechnet; so bleiben Fokus, Scrollposition und Animationen
    let bodyHtml = "";
    let footHtml = "";
    if (run) {
      const q = this.data.queue;
      const count = (s) => q.filter((x) => this.runState(x).kind === s).length;
      const parts = [
        [count("running"), "appupRunN"],
        [count("waiting"), "appupWaitN"],
        [count("done"), "appupDoneN"],
        [count("failed"), "appupFailN"],
      ].filter(([n]) => n);
      sub.textContent = parts.map(([n, k]) => t(k, n)).join(" · ");
      // Orange wie der Hinweis "Neustart nötig" (seit 2.261.3, Wunsch des Nutzers): ein Neustart ist gleich kritisch, ob von Hand oder automatisch
      const after = this.data.restart_after ? `<div class="ua-rst ua-after" role="status"><span class="ua-rst-ic" aria-hidden="true">${this.h.mdi("power", 18)}</span><div class="ua-rst-t"><b>${escape(t("appupRestartAfterRun"))}</b></div></div>` : "";
      bodyHtml = `${err}${rst}${after}<div class="ua-list">${q.map((x) => this.runRow(x)).join("")}</div>`;
      const active = count("running") + count("waiting") > 0;
      const more = !active && avail.some((u) => !q.some((x) => x.entity_id === u.entity_id && (x.status === "waiting" || x.status === "running")));
      footHtml = `${more ? `<button type="button" class="dlg-btn" data-ua="tolist">${this.h.mdi("arrowLeft", 18)}${escape(t("appupToList"))}</button>` : ""}${closeBtn(more ? "" : " primary")}`;
    } else if (!avail.length) {
      sub.textContent = t("appupAllCurrent");
      bodyHtml = `${err}${rst}<div class="ua-empty">${this.h.mdi("check", 34)}<p>${escape(t("appupEmpty"))}</p></div>`;
      footHtml = closeBtn(" primary");
    } else if (this.ui.step === "confirm") {
      const n = this.ui.sel.size;
      sub.textContent = t("appupAvail", avail.length);
      const backup = this.backupPossible([...this.ui.sel]);
      const picked = [...this.ui.sel].map((id) => this.byId(id)).filter(Boolean);
      const restart = picked.map((u) => this.restartKind(u)).find(Boolean);
      const hasApp = picked.some((u) => u.kind === "addons");
      const extra = [restart ? t(restart === "os" ? "appupConfirmRestartOs" : "appupConfirmRestartCore") : "", hasApp ? t("appupConfirmApps") : "", this.ui.restartAfter && this.restartOption([...this.ui.sel]) ? t("appupConfirmRestartAfter") : ""].filter(Boolean);
      bodyHtml = `${err}${rst}<div class="nf-note">${this.h.mdi("alert", 16)}<div><p><b>${escape(t("appupConfirmTitle", n))}</b></p><p>${escape(t("appupConfirmText"))}</p>${extra.map((x) => `<p>${escape(x)}</p>`).join("")}</div></div>
        ${backup ? `<label class="ua-backup"><span class="switch"><input type="checkbox" data-ua-backup ${this.ui.backup ? "checked" : ""}><span></span></span><span>${escape(t("appupBackup"))}<small>${escape(t("appupBackupHint"))}</small></span></label>` : ""}`;
      footHtml = `${this.restartOptHtml([...this.ui.sel])}<button type="button" class="dlg-btn" data-ua="back">${this.h.mdi("arrowLeft", 18)}${escape(t("updBack"))}</button><button type="button" class="dlg-btn primary" data-ua="go" ${this.ui.busy ? "disabled" : ""}>${this.h.mdi("verDownload", 18)}${escape(t("appupConfirmYes", n))}</button>`;
    } else {
      sub.textContent = t("appupAvail", avail.length);
      const groups = new Map();
      for (const u of avail) groups.set(this.groupKey(u), (groups.get(this.groupKey(u)) || 0) + 1);
      const label = (k) => (k.startsWith("kind:") ? t(`appupGroup_${k.slice(5)}`) : this.host._scopeName(k));
      // Erst die Arten (Home Assistant, Apps, HACS), dann die Integrationen der Geräte
      const rank = (k) => ["kind:core", "kind:addons", "kind:hacs"].indexOf(k) + 1 || 9;
      const chips = [["all", t("appupAll"), avail.length], ...[...groups].sort(([a], [b]) => rank(a) - rank(b)).map(([k, n]) => [k, label(k), n])]
        .map(([k, label, n]) => `<button type="button" class="chip${this.ui.filter === k ? " on" : ""}" data-ua="filter" data-key="${escape(k)}"><span>${escape(label)}</span><span class="n">${n}</span></button>`)
        .join("");
      const rows = avail.map((u) => this.listRow(u)).join("");
      bodyHtml = `${err}${rst}<div class="ua-chips">${chips}</div><div class="ua-list">${rows}</div>`;
      const n = this.ui.sel.size;
      footHtml = `${this.restartOptHtml([...this.ui.sel])}${closeBtn()}<button type="button" class="dlg-btn primary" data-ua="next" ${n ? "" : "disabled"}>${this.h.mdi("verDownload", 18)}${escape(t("appupStart", n))}</button>`;
    }
    // Ergebnis der Suche (bleibt kurz stehen)
    if (this.ui.checkMsg) bodyHtml = `<div class="${this.ui.checkMsg.kind === "err" ? "dlg-error" : "dlg-note"}" role="status">${escape(this.ui.checkMsg.text)}</div>${bodyHtml}`;
    this.h.setInner(body, bodyHtml);
    this.h.setInner(foot, footHtml);
    body.scrollTop = scroll;
  }

  listRow(u) {
    const { escape, mdi } = this.h;
    const { name, integ } = this.info(u);
    const on = this.ui.sel.has(u.entity_id);
    return `<div class="ua-row"><label class="ua-cb"><input type="checkbox" data-ua-sel="${escape(u.entity_id)}" ${on ? "checked" : ""} aria-label="${escape(name)}"><span>${mdi("check", 14)}</span></label>
      <button type="button" class="ua-main" data-ua="info" data-entity="${escape(u.entity_id)}" data-device="${escape(u.device_id || "")}">${this.badge(u)}<span class="ua-t"><b>${escape(name)}</b><small>${escape(integ)} · ${escape(u.installed ?? "?")} → ${escape(u.latest ?? "?")}</small>${this.restartKind(u) ? `<small class="ua-restart">${escape(this.t(this.restartKind(u) === "os" ? "appupRestartOs" : "appupRestartCore"))}</small>` : ""}</span><span class="cbtn" aria-hidden="true">${mdi("chevronRight", 16)}</span></button></div>`;
  }

  // Zustand einer gestarteten Zeile: Warteschlange des Servers, Fortschritt aus dem Zustand der Entität
  runState(x) {
    const st = this.host._hass?.states?.[x.entity_id];
    const a = st?.attributes || {};
    const raw = a.in_progress;
    const percent = Number.isFinite(Number(a.update_percentage)) && a.update_percentage != null ? Number(a.update_percentage) : typeof raw === "number" ? raw : null;
    if (x.status === "waiting") return { kind: "waiting" };
    if (x.status === "done") return { kind: "done" };
    if (x.status === "failed") return { kind: "failed" };
    const gone = !st || st.state === "unavailable" || st.state === "unknown";
    return { kind: "running", percent: gone ? null : percent, gone, active: raw === true || typeof raw === "number" };
  }

  runRow(x) {
    const { escape, mdi } = this.h;
    const t = (k, ...a) => this.t(k, ...a);
    const d = x.device_id ? this.host._devices.find((v) => v.id === x.device_id) : null;
    const name = d?.name || x.title;
    const s = this.runState(x);
    let line = "";
    let cls = "";
    let extra = "";
    let lead = "";
    let why = "";
    if (s.kind === "waiting") line = t("appupWaiting");
    else if (s.kind === "done") {
      line = t("updDone", x.latest ?? "?");
      cls = " ok";
      lead = `<span class="ua-ic ok">${mdi("check", 16)}</span>`;
    } else if (s.kind === "failed") {
      line = t("appupFailed");
      // Grund: die Meldung der Integration (zum Beispiel "Gerät nicht erreichbar") oder ein Kennwort des Servers, das hier übersetzt wird
      const known = { "update failed": "appupWhyFailed", "no progress": "appupWhyNoProgress", timeout: "appupWhyTimeout" }[x.error];
      why = known ? t(known) : x.error || "";
      cls = " bad";
      lead = `<span class="ua-ic bad">${mdi("alert", 16)}</span>`;
      extra = `<button type="button" class="ua-retry" data-ua="retry" data-entity="${escape(x.entity_id)}" title="${escape(t("appupRetry"))}" aria-label="${escape(t("appupRetry"))}">${mdi("reset", 16)}</button>`;
    } else {
      const finishing = x.settling && !s.gone && !s.active;
      line = s.gone ? t(x.kind === "addons" ? "updRebootingApp" : x.kind === "core" || x.kind === "hacs" ? "updRebootingOther" : "updRebooting") : finishing ? t("updFinishing") : s.percent != null ? t("updPercent", Math.round(s.percent)) : t("updRunning");
      extra = s.gone ? `<div class="upd-bar"><i style="width:100%"></i></div>` : s.percent != null ? `<div class="upd-bar" role="progressbar" aria-valuenow="${Math.round(s.percent)}" aria-valuemin="0" aria-valuemax="100"><i style="width:${Math.max(2, Math.min(100, s.percent))}%"></i></div>` : `<div class="ver-prog"><i></i></div>`;
    }
    return `<div class="ua-row run ${s.kind}">${this.badge(x)}${lead}<div class="ua-t"><b>${escape(name)}</b><small class="ua-st${cls}">${escape(line)}</small>${why ? `<small class="ua-why">${escape(why)}</small>` : ""}${s.kind === "running" ? extra : ""}</div>${s.kind === "failed" ? extra : ""}</div>`;
  }
}
