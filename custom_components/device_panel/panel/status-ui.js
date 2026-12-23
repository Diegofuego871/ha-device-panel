/**
 * App "Status" (seit 2.62.0, docs/mockups/status-v1, Variante A): Läuft die Integration? Oben der kleine Config-Teil (Meldung bei
 * Stillstand: Schalter und Empfänger als Auswahlliste wie bei den Reitern der Einstellungen), darunter der Zustand der Teile (läuft,
 * verspätet, steht) und die Zeile zum letzten Start. Die Zahlen kommen von device_panel/status_get (status.py), die Einstellungen
 * lesen und schreiben get_options / set_options; das Fenster fragt die Teile alle 9 Sekunden neu, solange es offen ist; im Reiter "System" alle 3 Sekunden die aktuellen Werte, alle 30 Sekunden die Kurven mit 24 Std. und alle 5 Minuten die übrigen (seit 2.250.0).
 * Seit 2.68.0 zeigt der Abschnitt "System" CPU, Arbeitsspeicher und Festplatte als kleine Kurven (system_stats.py, device_panel/status_system).
 * Seit 2.72.0 hat die App Reiter, seit 2.73.0 drei: "Dienste" (die Teile der Integration), "System" (CPU, Arbeitsspeicher, Festplatte als
 * Kurven) und "Einstellungen" (Meldungen, Grenzen, Quelle der Werte). Die Einstellungen sind ein Entwurf (this.draft) und gelten erst nach
 * "Speichern"; beim Schliessen mit Änderungen fragt die App nach. Die Systemwerte werden nur geholt, solange "System" oder "Einstellungen" offen ist.
 */

// Zeitformat und Zeitzone aus dem Benutzerprofil von Home Assistant
const { Date } = await import(`./clock.js${new URL(import.meta.url).search}`);

// Takt des Fensters (seit 2.250.0, seit 2.252.0 alle 3 statt 5 Sekunden): bei jedem Takt die aktuellen Werte aller Karten (Reiter "System", in jedem
// Zeitraum), alle 30 Sekunden die Kurven mit 24 Std., alle 5 Minuten die mit längerem Zeitraum; die Teile im Reiter "Dienste" alle 9 Sekunden.
// System Monitor liest selbst alle 15 Sekunden.
const REFRESH_MS = 3000;
const LOAD_EVERY = 3;
const SYS_DAY_EVERY = 10;
const SYS_LONG_EVERY = 100;
// So lange gilt eine geholte Kurve beim Zurückwechseln des Zeitraums (Millisekunden)
const SYS_CACHE_MS = 60000;
const SYS_RANGES = ["24h", "7d", "30d", "90d", "180d", "365d"];
// Höchstens so viele Sensoren zeigt die Auswahl auf einmal (der Rest folgt nach der Eingabe)
const PICK_MAX = 60;
const LOAD_KINDS = ["cpu", "ram", "disk"];
// Mindestdauer der Meldung bei hoher Auslastung (seit 2.74.0, seit 2.77.0 je Art): Zahl der Prüfungen in Folge (eine je Minute)
const minutesKey = (kind) => `status_${kind}_minutes`;
const STATE_TABS = ["services", "system", "settings"];
const SYS_OPTION = { cpu: "status_cpu_entity", ram: "status_ram_entity", disk: "status_disk_entity", net: "status_net_interface" };
const PART_ORDER = ["routines", "magic", "availability", "battery", "charge", "new", "updates", "signal"];

export class StatusUi {
  constructor(host, deps) {
    this.host = host;
    this.h = deps;
    this.data = null;
    this.cfg = null;
    this.error = null;
    this.saving = false;
    // Entwurf der Einstellungen: nur die geänderten Optionen (Schlüssel wie in set_options); Grenzen bleiben als getippter Text stehen
    this.draft = {};
    this._timer = null;
    // System: Antwort von status_system, Zeitraum der Festplatte, Zähler für das Nachladen
    this.sys = null;
    this.sysError = null;
    // Zeitraum je Kurve (seit 2.128.0): bisher gab es ihn nur für die Festplatte
    this.ranges = { cpu: "24h", ram: "24h", disk: "24h", net: "24h" };
    // Wechsel des Zeitraums (seit 2.208.0): welche Karte gerade lädt, und schon geholte Kurven je Art und Zeitraum (kurz zwischengespeichert)
    this.sysLoading = {};
    this.sysCache = new Map();
    this._ticks = 0;
    // Neustart von Hand (seit 2.63.0): confirm = Teil mit offener Rückfrage, busy = Teil, der gerade neu startet, flash = Hinweis danach
    this.ui = { confirm: null, busy: null, flash: "", flashTimer: null, pick: null, pickQ: "", enabled: {}, enabling: null, enableAsk: null, tab: "services", saved: false, saveError: "" };
  }

  t(key, ...args) {
    return this.host._t(key, ...args);
  }

  get dlg() {
    return this.host.shadowRoot.querySelector("dialog.status-dlg");
  }

  // --- Öffnen und Schliessen ---------------------------------------------------

  // tab: Reiter beim frischen Öffnen (Meldung bei hoher Auslastung öffnet "system"); sonst "services"
  open(tab = "services") {
    const dlg = this.dlg;
    if (!dlg) return;
    if (!dlg.open) {
      this.resetDraft();
      this.ui.tab = STATE_TABS.includes(tab) ? tab : "services";
    }
    this.frame();
    if (!dlg.open) {
      if (typeof dlg.showModal === "function") dlg.showModal();
      else dlg.setAttribute("open", "");
    }
    this.load(true);
    if (this.ui.tab !== "services") this.loadSystem();
    this._ticks = 0;
    window.clearInterval(this._timer);
    this._timer = window.setInterval(() => {
      // Nichts holen, solange das Panel verdeckt ist (wie die Liste der Geräte); beim Zurückkehren kommt der nächste Takt
      if (document.visibilityState === "hidden") return;
      const n = ++this._ticks;
      if (n % LOAD_EVERY === 0) this.load();
      if (this.ui.tab !== "system" || !this.sys) return;
      // Die aktuellen Werte bei jedem Takt und für jede Karte, egal welchen Zeitraum sie zeigt (seit 2.252.0: vorher fiel der Takt aus, an dem
      // Kurven fällig waren, und Karten mit längerem Zeitraum hingen dann hinterher). Kurven: alle 5 Minuten alle Karten, alle 30 Sekunden die mit 24 Std.
      this.loadNow();
      const ids = this.sys.metrics.map((m) => m.id);
      const due = n % SYS_LONG_EVERY === 0 ? ids : n % SYS_DAY_EVERY === 0 ? ids.filter((k) => (this.ranges[k] || "24h") === "24h") : [];
      if (due.length) this.refreshSystem(due);
    }, REFRESH_MS);
  }

  close() {
    window.clearInterval(this._timer);
    this._timer = null;
    this.resetDraft();
    const dlg = this.dlg;
    if (dlg?.open) {
      if (typeof dlg.close === "function") dlg.close();
      else dlg.removeAttribute("open");
    }
  }

  bind(dlg) {
    dlg.addEventListener("click", (ev) => {
      if (ev.target === dlg) {
        const r = dlg.getBoundingClientRect();
        if (ev.clientY < r.top || ev.clientY > r.bottom || ev.clientX < r.left || ev.clientX > r.right) this.guard(() => this.close());
        return;
      }
      if (ev.target.closest("[data-st-close]")) return this.guard(() => this.close());
      // Letztes Backup: zur Backup-Seite von Home Assistant (wie die Meldung bei einem Backup-Fehler)
      if (ev.target.closest("[data-st-bkopen]")) return this.guard(() => {
        this.close();
        this.host._navigate("/config/backup");
      });
      if (ev.target.closest("[data-st-add]")) {
        // Die Seite "Integration hinzufügen" von Home Assistant, gleich bei "System Monitor" (nur öffnen, nichts wird geändert)
        this.guard(() => {
          this.close();
          this.host._navigate?.("/config/integrations/dashboard/add?domain=systemmonitor");
        });
        return;
      }
      const ba = ev.target.closest("[data-st-bkauto]");
      if (ba) {
        this.setDraft("status_backup_auto", ba.dataset.stBkauto === "auto");
        // Eine ungültige feste Zahl wird beim Wechsel auf "Automatisch" verworfen (sonst bliebe sie als Änderung stehen und liesse sich speichern)
        if (this.val("status_backup_auto") && this.intBad("status_backup_minutes", [10, 1440])) delete this.draft.status_backup_minutes;
        this.render(true);
        return;
      }
      const bk = ev.target.closest("[data-st-bk]");
      if (bk) {
        // "Sofort" = leere Uhrzeit; "Einmal täglich" beginnt mit 09:00 (der Nutzer stellt sie dann ein)
        this.setDraft("status_backup_time", bk.dataset.stBk === "time" ? String(this.val("status_backup_time") || "09:00") : "");
        this.render(true);
        return;
      }
      const tab = ev.target.closest("[data-st-tab]");
      if (tab) {
        if (STATE_TABS.includes(tab.dataset.stTab) && tab.dataset.stTab !== this.ui.tab) {
          this.ui.tab = tab.dataset.stTab;
          this.ui.pick = null;
          this.ui.pickQ = "";
          const sc = this.dlg.querySelector(".dlg-body");
          this.render(true);
          if (sc) sc.scrollTop = 0;
          // Systemwerte erst jetzt holen (im Reiter "Dienste" braucht man sie nicht)
          if (this.ui.tab !== "services") this.loadSystem();
          // Der Stand der Einstellungen kann seit dem Öffnen ein anderer sein
          if (this.ui.tab === "settings") this.load();
        }
        return;
      }
      if (ev.target.closest("[data-st-save]")) return this.saveAll();
      if (ev.target.closest("[data-st-discard]")) {
        this.resetDraft();
        this.render(true);
        return;
      }
      // Einschalten mit Rückfrage: erst nennt die App, was geändert wird, dann der Knopf "Einschalten"
      const enableAsk = ev.target.closest("[data-st-enable-ask]");
      if (enableAsk) {
        this.ui.enableAsk = enableAsk.dataset.stEnableAsk;
        this.render();
        return;
      }
      if (ev.target.closest("[data-st-enable-no]")) {
        this.ui.enableAsk = null;
        this.render();
        return;
      }
      const enable = ev.target.closest("[data-st-enable]");
      if (enable) return this.enable(enable.dataset.stEnable);
      const pick = ev.target.closest("[data-st-pick]");
      if (pick) {
        const kind = pick.dataset.stPick;
        this.ui.pick = this.ui.pick === kind ? null : kind;
        this.ui.pickQ = "";
        this.render();
        if (this.ui.pick) this.dlg.querySelector("[data-st-pickq]")?.focus();
        return;
      }
      const choose = ev.target.closest("[data-st-choose]");
      if (choose) return this.choose(choose.dataset.stKind, choose.dataset.stChoose);
      const range = ev.target.closest("[data-st-range]");
      if (range) {
        const kind = range.dataset.stKind;
        if (this.ranges[kind] && SYS_RANGES.includes(range.dataset.stRange) && range.dataset.stRange !== this.ranges[kind]) {
          this.ranges = { ...this.ranges, [kind]: range.dataset.stRange };
          this.pickRange(kind, range.dataset.stRange);
        }
        return;
      }
      const ask = ev.target.closest("[data-st-restart]");
      const yes = ev.target.closest("[data-st-restart-yes]");
      if (ask) this.ui.confirm = ask.dataset.stRestart;
      else if (ev.target.closest("[data-st-restart-no]")) this.ui.confirm = null;
      else if (yes) return this.restart(yes.dataset.stRestartYes);
      else return;
      this.render();
    });
    dlg.addEventListener("input", (ev) => {
      // Suche in der Sensor-Auswahl: nur die Liste neu zeichnen, damit das Feld den Fokus behält
      if (ev.target.matches?.("[data-st-pickq]")) {
        this.ui.pickQ = ev.target.value;
        const list = this.dlg.querySelector("[data-st-picklist]");
        if (list && this.ui.pick) list.innerHTML = this.pickListHtml(this.ui.pick);
      } else if (ev.target.matches?.("[data-st-limit]") && LOAD_KINDS.includes(ev.target.dataset.stLimit)) {
        // Grenze: beim Tippen nur den Entwurf und die Leiste unten nachführen (das Feld behält den Fokus), Fehler zeigt "change"
        this.setDraft(`status_${ev.target.dataset.stLimit}_limit`, ev.target.value);
        this.renderFoot();
      } else if (ev.target.matches?.("[data-st-minutes]") && LOAD_KINDS.includes(ev.target.dataset.stMinutes)) {
        this.setDraft(minutesKey(ev.target.dataset.stMinutes), ev.target.value);
        this.renderFoot();
      } else if (ev.target.matches?.("[data-st-bkmin]")) {
        this.setDraft("status_backup_minutes", ev.target.value);
        this.renderFoot();
      }
    });
    // Schliesst der Browser das Fenster selbst (Zurück-Geste am Handy), ohne den Weg über close(): auch dann endet der Takt und der Entwurf verfällt. "close" kommt verspätet,
    // darum nicht, wenn das Fenster schon wieder offen ist
    dlg.addEventListener("close", () => {
      if (dlg.open) return;
      window.clearInterval(this._timer);
      this._timer = null;
      this.resetDraft();
    });
    // Esc: wie Schliessen (mit Rückfrage, wenn Änderungen offen sind)
    dlg.addEventListener("cancel", (ev) => {
      ev.preventDefault();
      this.guard(() => this.close());
    });
    dlg.addEventListener("change", (ev) => {
      const el = ev.target;
      if (el.matches("[data-st-notify]")) this.setDraft("status_notify", el.checked);
      else if (el.matches("[data-st-bkon]")) this.setDraft("status_backup_alert", el.checked);
      else if (el.matches("[data-st-bkmin]")) this.setDraft("status_backup_minutes", el.value);
      else if (el.matches("[data-st-bktime]")) {
        // Leeres Feld (Uhrzeit gelöscht): der Wert bleibt, das Neuzeichnen setzt ihn zurück
        if (el.value) this.setDraft("status_backup_time", el.value);
      }
      else if (el.matches("[data-st-target]")) this.setDraft("notify_service_status", el.value);
      else if (el.matches("[data-st-alert]") && LOAD_KINDS.includes(el.dataset.stAlert)) this.setDraft(`status_${el.dataset.stAlert}_alert`, el.checked);
      else if (el.matches("[data-st-limit]") && LOAD_KINDS.includes(el.dataset.stLimit)) this.setDraft(`status_${el.dataset.stLimit}_limit`, el.value);
      else if (el.matches("[data-st-minutes]") && LOAD_KINDS.includes(el.dataset.stMinutes)) this.setDraft(minutesKey(el.dataset.stMinutes), el.value);
      else return;
      this.render(true);
    });
  }

  // --- Laden und Speichern -----------------------------------------------------

  // options: auch die Einstellungen holen. Nur ihr Reiter braucht sie, und der Server stellt dafür den ganzen Katalog zusammen (Geräte, Integrationen,
  // Updates, Ziele): beim Öffnen, beim Wechsel auf den Reiter und im Takt nur, solange er offen ist
  async load(options = this.ui.tab === "settings" || !this.cfg) {
    const call = (msg) => this.host._hass.callWS(msg);
    try {
      const [snap, opts] = await Promise.all([call({ type: "device_panel/status_get" }), options ? call({ type: "device_panel/get_options" }) : null]);
      this.data = snap;
      if (opts) this.cfg = { values: opts.values, targets: opts.notify_targets || [], limits: opts.limits || {} };
      this.error = null;
      this.host._statusSum = { problems: snap.problems, down: snap.down };
      this.host._apps?.paintDots();
    } catch (err) {
      this.error = this.h.errText(err);
    }
    this.render();
  }

  // Zeitraum einer Karte gewählt (seit 2.208.0): der Reiter wechselt sofort; ist die Kurve frisch zwischengespeichert, steht sie gleich da, sonst lädt
  // nur diese Karte (die alte Kurve bleibt gedimmt unter der Ladeanzeige)
  pickRange(kind, key) {
    const hit = this.sysCache.get(`${kind}:${key}`);
    if (hit && this.sys && Date.now() - hit.at < SYS_CACHE_MS) {
      // Die Kurve aus dem Zwischenspeicher, der aktuelle Wert aber von der Karte (er ist höchstens 3 Sekunden alt, der gespeicherte bis zu einer Minute)
      const cur = this.sys.metrics.find((x) => x.id === kind);
      const same = cur && (cur.entity_id ?? null) === (hit.metric.entity_id ?? null);
      this.mergeMetric(same ? { ...hit.metric, current: cur.current, ...(kind === "disk" && cur.size ? { size: cur.size } : {}) } : hit.metric);
      this.sysLoading = { ...this.sysLoading, [kind]: false };
      this.render();
      return;
    }
    this.sysLoading = { ...this.sysLoading, [kind]: true };
    this.render();
    this.loadSystem(kind);
  }

  mergeMetric(metric) {
    const i = this.sys.metrics.findIndex((x) => x.id === metric.id);
    if (i >= 0) this.sys.metrics[i] = metric;
    else this.sys.metrics.push(metric);
  }

  // CPU, Arbeitsspeicher, Festplatte, Netzwerk (status_system); kind = nur diese Karte (Wechsel des Zeitraums), sonst alle
  async loadSystem(kind = null) {
    const ranges = this.ranges;
    const msg = { type: "device_panel/status_system", range: ranges.disk, ranges, ...(kind && this.sys ? { kinds: [kind] } : {}) };
    const only = msg.kinds ? kind : null;
    try {
      const res = await this.host._hass.callWS(msg);
      // Überholt: inzwischen ein anderer Zeitraum gewählt (die neuere Abfrage zeichnet)
      if (only ? ranges[only] !== this.ranges[only] : ranges !== this.ranges) return;
      if (only && this.sys) {
        for (const m of res.metrics) this.mergeMetric(m);
        this.sys.candidates = res.candidates;
        this.sys.interfaces = res.interfaces;
        this.sys.integrations = res.integrations;
        this.sysLoading = { ...this.sysLoading, [only]: false };
      } else {
        this.sys = res;
        this.sysLoading = {};
      }
      this.sysError = null;
      for (const m of res.metrics) this.sysCache.set(`${m.id}:${res.ranges[m.id]}`, { at: Date.now(), metric: m });
      // "Eingeschaltet"-Hinweis nur, solange die Sensoren noch fehlen; sind sie da (oder fehlt nichts mehr), gilt er nicht mehr
      for (const m of res.metrics) if (!m.disabled?.length) delete this.ui.enabled[m.id];
    } catch (err) {
      this.sysError = this.h.errText(err);
      this.sysLoading = {};
    }
    this.render();
  }

  // Kurven im Takt auffrischen (seit 2.250.0): nur die genannten Karten, ohne die Listen der Sensoren; eine Karte, die gerade wegen eines
  // Zeitraumwechsels lädt, oder deren Zeitraum sich inzwischen geändert hat, bleibt unberührt
  async refreshSystem(kinds) {
    const want = kinds.filter((k) => !this.sysLoading[k]);
    if (!this.sys || this._refreshing || !want.length) return;
    this._refreshing = true;
    const ranges = this.ranges;
    try {
      const res = await this.host._hass.callWS({ type: "device_panel/status_system", range: ranges.disk, ranges, kinds: want, lists: false });
      for (const m of res.metrics) {
        if (res.ranges[m.id] !== this.ranges[m.id] || this.sysLoading[m.id]) continue;
        this.mergeMetric(m);
        this.sysCache.set(`${m.id}:${res.ranges[m.id]}`, { at: Date.now(), metric: m });
        if (!m.disabled?.length) delete this.ui.enabled[m.id];
      }
      this.sys.integrations = res.integrations;
      this.sysError = null;
    } catch (err) {
      this.sysError = this.h.errText(err);
    }
    this._refreshing = false;
    if (this.dlg?.open) this.render();
  }

  // Nur die aktuellen Werte (alle 3 Sekunden): die Zahl im Kopf jeder Karte, die Grösse der Festplatte und die Werte des Netzwerks werden an Ort und
  // Stelle ersetzt, ohne das Fenster neu zu zeichnen. Hat sich der Sensor einer Karte geändert, holt die Karte sich die Kurve neu.
  async loadNow() {
    if (!this.sys || this._nowBusy) return;
    this._nowBusy = true;
    const stale = [];
    try {
      const res = await this.host._hass.callWS({ type: "device_panel/status_system_now" });
      for (const m of this.sys.metrics) {
        const cur = res.metrics?.[m.id];
        if (!cur) continue;
        if ((cur.entity_id ?? null) !== (m.entity_id ?? null)) stale.push(m.id);
        else if (!this.sysLoading[m.id]) {
          m.current = cur.current;
          if (m.id === "disk") m.size = cur.size ?? m.size;
        }
      }
    } catch {
      // Ein Aussetzer zählt nicht: die Zahlen bleiben stehen, die nächste Abfrage folgt in 3 Sekunden
    }
    this._nowBusy = false;
    if (stale.length) this.refreshSystem(stale);
    else this.paintNow();
  }

  paintNow() {
    const dlg = this.dlg;
    if (!dlg?.open || this.ui.tab !== "system" || !this.sys) return;
    for (const m of this.sys.metrics) {
      const card = dlg.querySelector(`[data-st-metric-card="${m.id}"]`);
      if (!card || this.sysLoading[m.id] || !m.entity_id || m.missing || m.pending || m.off) continue;
      const val = card.querySelector("[data-st-now]");
      if (val) this.h.setInner(val, m.id === "net" ? this.netValsHtml(m) : this.valHtml(m));
      const size = m.size && card.querySelector("[data-st-size]");
      if (size) size.textContent = this.t("stSysSize", this.num(m.size.used), this.num(m.size.total), m.size.unit, this.num(m.size.free));
    }
  }

  // Zahl im Kopf einer Karte (CPU, RAM, Festplatte): Prozent, bei einem Sensor in Gigabyte (oder anderer Einheit) sein Wert
  valHtml(m) {
    const { escape } = this.h;
    if (m.current == null) return `<small>–</small>`;
    return m.mode === "absolute" ? `${escape(this.num(m.current))}<small>${escape(m.unit)}</small>` : `${escape(String(Math.round(m.current)))}<small>%</small>`;
  }

  // Die zwei Werte im Kopf der Netzwerk-Karte (Eingang und Ausgang)
  netValsHtml(m) {
    const { escape } = this.h;
    const one = (dir, cls) => {
      const v = m.current?.[dir];
      const r = v == null ? null : this.rate(v);
      return `<span class="nw-val ${cls}"><i>${escape(this.t(dir === "in" ? "stSysNetIn" : "stSysNetOut"))}</i>${r ? `${escape(r.num)}<small>${escape(r.unit)}</small>` : "<small>–</small>"}</span>`;
    };
    return `${one("in", "nw-in")}${one("out", "nw-out")}`;
  }

  // Ausgeschaltete Sensoren einschalten (nur auf Knopfdruck, nur System Monitor und Supervisor); HA lädt die Integration von selbst neu
  async enable(kind) {
    if (this.ui.enabling) return;
    this.ui.enabling = kind;
    this.ui.enableAsk = null;
    this.render();
    try {
      await this.host._hass.callWS({ type: "device_panel/status_system_enable", kind });
      this.ui.enabled[kind] = true;
      this.sysError = null;
      // Die Integration lädt nach etwa 30 Sekunden neu; danach einmal nachsehen (sonst beim nächsten Takt)
      window.setTimeout(() => this.dlg?.open && this.loadSystem(), 45000);
    } catch (err) {
      this.sysError = this.h.errText(err);
    }
    this.ui.enabling = null;
    this.render();
  }

  // Sensor für eine Art wählen ("" = automatisch); gilt erst nach "Speichern"
  choose(kind, entityId) {
    if (!SYS_OPTION[kind]) return;
    this.ui.pick = null;
    this.ui.pickQ = "";
    this.setDraft(SYS_OPTION[kind], entityId);
    this.render(true);
  }

  // --- Entwurf der Einstellungen -----------------------------------------------

  resetDraft() {
    this.draft = {};
    this.ui.saved = false;
    this.ui.saveError = "";
    this.ui.pick = null;
    this.ui.pickQ = "";
  }

  // Wert einer Option: der Entwurf, sonst der gespeicherte Stand
  val(key) {
    return key in this.draft ? this.draft[key] : this.cfg?.values?.[key];
  }

  // Entwurf nachführen; ein Wert, der dem gespeicherten gleicht, ist keine Änderung mehr
  setDraft(key, value) {
    const cur = this.cfg?.values?.[key];
    const same = typeof cur === "number" ? String(value).trim() === String(cur) : value === cur || (cur === undefined && value === "");
    if (same) delete this.draft[key];
    else this.draft[key] = value;
    this.ui.saved = false;
    this.ui.saveError = "";
  }

  changes() {
    return Object.keys(this.draft);
  }

  // Zahl im Entwurf ungültig: leer, keine ganze Zahl oder ausserhalb des erlaubten Bereichs (Grenze 1 bis 100, Mindestdauer 1 bis 60)
  intBad(key, fallback = [1, 100]) {
    if (!(key in this.draft)) return false;
    const [lo, hi] = this.cfg?.limits?.[key] || fallback;
    const text = String(this.draft[key]).trim();
    const n = Number(text);
    return !text || !Number.isInteger(n) || n < lo || n > hi;
  }

  limitBad(kind) {
    return this.intBad(`status_${kind}_limit`);
  }

  minutesBad(kind) {
    return this.intBad(minutesKey(kind), [1, 60]);
  }

  backupMinutesBad() {
    if (this.val("status_backup_auto")) return false;
    return this.intBad("status_backup_minutes", [10, 1440]);
  }

  anyBad() {
    return LOAD_KINDS.some((k) => this.limitBad(k) || this.minutesBad(k)) || this.backupMinutesBad();
  }

  // Beim Schliessen mit offenen Änderungen fragen (wie im Fenster Einstellungen), sonst gleich ausführen
  guard(run) {
    if (!this.changes().length) return run();
    this.host._askDiscard(() => {
      this.resetDraft();
      run();
    });
  }

  // Alle Änderungen in einem Zug speichern; das Fenster bleibt offen, "Gespeichert" erscheint kurz
  async saveAll() {
    if (this.saving || !this.changes().length || this.anyBad()) return;
    const values = {};
    for (const [key, value] of Object.entries(this.draft)) values[key] = key.endsWith("_limit") || key.endsWith("_minutes") ? Number(String(value).trim()) : value;
    const sent = { ...this.draft };
    this.saving = true;
    this.ui.saveError = "";
    this.render(true);
    try {
      await this.host._hass.callWS({ type: "device_panel/set_options", values });
      // Was seit dem Senden dazukam oder sich nochmals änderte, bleibt offen
      for (const [key, value] of Object.entries(sent)) if (this.draft[key] === value) delete this.draft[key];
      this.ui.saved = !this.changes().length;
    } catch (err) {
      this.ui.saveError = this.h.errText(err);
    }
    this.saving = false;
    // Eine neue Quelle ändert die Karten: beides neu holen
    this.sysCache.clear();
    await Promise.all([this.load(true), this.loadSystem()]);
    this.render(true);
  }

  // Teil von Hand neu starten (status_restart); danach der neue Stand und ein kurzer Hinweis
  async restart(part) {
    if (this.ui.busy) return;
    this.ui.busy = part;
    this.error = null;
    this.render();
    let failed = null;
    try {
      await this.host._hass.callWS({ type: "device_panel/status_restart", part });
      this.flash(this.t("stRestartDone", this.t(`stPart_${part}`)));
    } catch (err) {
      failed = this.h.errText(err);
    }
    this.ui.busy = null;
    this.ui.confirm = null;
    await this.load();
    // load() räumt den Fehler weg; der des Neustarts bleibt stehen, bis der nächste Abruf (oder Neustart) kommt
    if (failed) {
      this.error = failed;
      this.render();
    }
  }

  flash(text) {
    window.clearTimeout(this.ui.flashTimer);
    this.ui.flash = text;
    this.ui.flashTimer = window.setTimeout(() => {
      this.ui.flash = "";
      this.render();
    }, 8000);
  }

  // --- Anzeige -----------------------------------------------------------------

  frame() {
    const dlg = this.dlg;
    const { escape, mdi } = this.h;
    dlg.innerHTML = `<div class="dlg-head"><span class="dlg-avatar app app-status">${mdi("pulse", 28)}</span>
        <div class="dlg-title"><h2>${escape(this.t("stTitle"))}</h2></div>
        <button type="button" class="dlg-close" data-st-close title="${escape(this.t("close"))}" aria-label="${escape(this.t("close"))}">${mdi("close", 18)}</button></div>
      <div class="dlg-body"><div class="st-wrap" data-st-body></div></div><div data-st-foot></div>`;
    this.render();
  }

  render(force = false) {
    const body = this.dlg?.querySelector("[data-st-body]");
    if (!body) return;
    // Auswahl nicht zerstören, solange sie geöffnet ist (Neuzeichnen mit jeder Abfrage)
    if (!force && this.host.shadowRoot.activeElement?.matches?.("[data-st-target], [data-st-pickq], [data-st-limit], [data-st-minutes], [data-st-bktime], [data-st-bkmin]")) return;
    const scroll = body.closest(".dlg-body")?.scrollTop || 0;
    // Abgleich statt Ersetzen (seit 2.261.3): das Fenster zeichnet sich regelmässig neu; so bleiben Fokus, Scrollposition und Animationen
    this.h.setInner(body, this.html());
    const sc = body.closest(".dlg-body");
    if (sc) sc.scrollTop = scroll;
    this.renderFoot();
  }

  // Leiste unten mit Speichern: nur im Reiter "Einstellungen", getrennt vom Rest, damit das Tippen in einem Feld sie nachführen kann
  renderFoot() {
    const foot = this.dlg?.querySelector("[data-st-foot]");
    if (!foot) return;
    if (this.ui.tab !== "settings" || !this.cfg) {
      this.h.setInner(foot, "");
      return;
    }
    const { escape } = this.h;
    const t = (k, ...a) => this.t(k, ...a);
    const n = this.changes().length;
    const bad = this.anyBad();
    const saved = !n && this.ui.saved;
    const status = n ? t("settingsChanges", n) : saved ? t("settingsSavedShort") : "";
    this.h.setInner(foot, `<div class="dlg-actions"><span class="set-count${saved ? " saved" : ""}" role="status" data-st-count>${escape(status)}</span>
      <button type="button" class="dlg-btn primary" data-st-save ${n && !bad && !this.saving ? "" : "disabled"}>${this.h.mdi("save", 18)}${escape(this.saving ? t("settingsSaving") : t("settingsSave"))}</button>
      ${n ? `<button type="button" class="dlg-btn" data-st-discard>${this.h.mdi("close", 18)}${escape(t("discardYes"))}</button>` : `<button type="button" class="dlg-btn" data-st-close>${this.h.mdi("close", 18)}${escape(t("close"))}</button>`}</div>`);
  }

  configHtml() {
    const { escape } = this.h;
    const t = (k, ...a) => this.t(k, ...a);
    if (!this.cfg) return "";
    const v = this.cfg.values;
    const targets = this.h.targetRows(this.cfg.targets, t);
    const global = v.notify_service;
    const stdLabel = !global || global === "none" ? t("notifyStdNone") : t("notifyStd", targets.find(([val]) => val === global)?.[1] || global);
    const options = [["", stdLabel], ...targets.filter(([val]) => val !== "none")];
    const own = this.val("notify_service_status") || "";
    // Kein Ziel (weder eigenes noch globales): der Schalter ist an, aber es geht nichts raus. Das soll nicht still bleiben.
    const target = own || global;
    const noTarget = (Boolean(this.val("status_notify")) || Boolean(this.val("status_backup_alert")) || LOAD_KINDS.some((k) => this.val(`status_${k}_alert`))) && (!target || target === "none");
    const select = `<span class="opt-select"><select data-st-target aria-label="${escape(t("optNotifyTargetTab"))}">${this.h.optionsHtml(options, own, escape)}</select>${this.h.mdi("chevronDown", 18)}</span>`;
    // Empfänger (seit 2.77.0 ein eigener Abschnitt oben): gilt für alle Meldungen der Status-App, bei Stillstand wie bei hoher Auslastung
    return `<div class="set-title">${escape(t("stTargetTitle"))}</div>
      <div class="opt"><div class="opt-line"><span class="opt-label">${escape(t("optNotifyTargetTab"))}</span>${select}</div>
        <div class="opt-short">${escape(t("stTargetShort"))}</div>
        ${noTarget ? `<div class="opt-warn" data-st-notarget role="alert">${this.h.mdi("alert", 14)}<span>${escape(t("stNoTarget"))}</span></div>` : ""}</div>
      <div class="set-title">${escape(t("stCfgTitle"))}</div>
      <div class="opt"><div class="opt-line"><span class="opt-label">${escape(t("stNotify"))}</span>
        <label class="switch"><input type="checkbox" data-st-notify ${this.val("status_notify") ? "checked" : ""} aria-label="${escape(t("stNotify"))}"><span></span></label></div>
        <div class="opt-short">${escape(t("stNotifyShort"))}</div></div>`;
  }

  // Meldung bei Backup-Fehler (seit 2.185.0): Schalter, Zeitpunkt "Sofort" oder "Ab Uhrzeit"; derselbe Empfänger wie oben
  backupHtml() {
    const { escape } = this.h;
    const t = (k, ...a) => this.t(k, ...a);
    if (!this.cfg) return "";
    const on = Boolean(this.val("status_backup_alert"));
    const clock = String(this.val("status_backup_time") || "");
    const when = on
      ? `<div class="opt"><div class="opt-line"><span class="opt-label">${escape(t("stBkWhen"))}</span>
          <div class="sub-tabs" role="tablist">${[["now", "stBkNow"], ["time", "stBkFrom"]]
            .map(([id, k]) => `<button type="button" role="tab" class="sub-tab${(id === "time") === Boolean(clock) ? " on" : ""}" data-st-bk="${id}" aria-selected="${(id === "time") === Boolean(clock)}">${escape(t(k))}</button>`)
            .join("")}</div></div>
        ${clock ? `<div class="opt-line st-min"><span class="opt-label">${escape(t("stBkTime"))}</span><span class="opt-input"><input type="time" data-st-bktime value="${escape(clock)}" aria-label="${escape(t("stBkTime"))}"></span></div>
        <div class="opt-short">${escape(t("stBkTimeShort"))}</div>` : ""}</div>`
      : "";
    const [mlo, mhi] = this.cfg.limits?.status_backup_minutes || [10, 1440];
    const mbad = this.backupMinutesBad();
    const auto = Boolean(this.val("status_backup_auto"));
    const info = this.data?.backup || { minutes: null, runs: 0 };
    const dur = (m) => (m >= 60 ? t("stBkHM", Math.floor(m / 60), m % 60) : t("stBkM", m));
    const modes = [["auto", "stBkMaxAuto"], ["fixed", "stBkMaxFixed"]]
      .map(([id, k]) => `<button type="button" role="tab" class="sub-tab${(id === "auto") === auto ? " on" : ""}" data-st-bkauto="${id}" aria-selected="${(id === "auto") === auto}">${escape(t(k))}</button>`)
      .join("");
    // Automatisch: der berechnete Wert (längster der letzten gelungenen Backups plus 20 Minuten) oder der feste Wert, solange zu wenige Läufe bekannt sind
    const autoLine = info.minutes != null ? t("stBkMaxNow", dur(info.minutes), info.runs) : t("stBkMaxFew", dur(info.fallback ?? (Number(this.val("status_backup_minutes")) || 180)), info.runs);
    const fixed = `<div class="opt-line st-min"><span class="opt-label">${escape(t("stBkMaxValue"))}</span>
          <span class="opt-input${mbad ? " bad" : ""}"><input type="number" inputmode="numeric" step="1" min="${mlo}" max="${mhi}" data-st-bkmin value="${escape(String(this.val("status_backup_minutes")))}" aria-label="${escape(t("stBkMax"))}"><span class="unit">${escape(t("stLoadMinUnit"))}</span></span></div>
          ${mbad ? `<div class="opt-warn" role="alert">${this.h.mdi("alert", 14)}<span>${escape(t("stBkMaxRange", mlo, mhi))}</span></div>` : ""}`;
    const longest = on
      ? `<div class="opt${mbad ? " invalid" : ""}"><div class="opt-line"><span class="opt-label">${escape(t("stBkMax"))}</span><div class="sub-tabs" role="tablist">${modes}</div></div>
          ${auto ? `<div class="opt-short" data-st-bkauto-info>${escape(autoLine)}</div>` : fixed}
          <div class="opt-short">${escape(t("stBkMaxShort"))}</div></div>`
      : "";
    return `<div class="set-title">${escape(t("stBkTitle"))}</div>
      <div class="opt"><div class="opt-line"><span class="opt-label">${escape(t("stBkLabel"))}</span>
        <label class="switch"><input type="checkbox" data-st-bkon ${on ? "checked" : ""} aria-label="${escape(t("stBkLabel"))}"><span></span></label></div>
        <div class="opt-short">${escape(t("stBkShort"))}</div></div>${longest}${when}`;
  }

  // Meldung bei hoher Auslastung (seit 2.71.0): je Art Schalter und Grenze in Prozent; derselbe Empfänger wie oben
  loadHtml() {
    const { escape } = this.h;
    const t = (k, ...a) => this.t(k, ...a);
    if (!this.cfg) return "";
    const rows = LOAD_KINDS.map((kind) => {
      const name = t(`stSys${kind[0].toUpperCase()}${kind.slice(1)}`);
      const [lo, hi] = this.cfg.limits?.[`status_${kind}_limit`] || [1, 100];
      const err = this.limitBad(kind) ? String(this.draft[`status_${kind}_limit`]) : undefined;
      const metric = this.sys?.metrics?.find((m) => m.id === kind);
      // Nur ein Prozentwert lässt sich mit der Grenze vergleichen; bei einem Sensor in Gigabyte (oder keinem) gibt es keine Meldung
      const noPercent = metric && (!metric.entity_id || metric.mode === "absolute");
      const [mlo, mhi] = this.cfg.limits?.[minutesKey(kind)] || [1, 60];
      const mbad = this.minutesBad(kind);
      return `<div class="opt${err !== undefined || mbad ? " invalid" : ""}"><div class="opt-line"><span class="opt-label">${escape(name)}</span>
          <span class="st-ctl"><span class="opt-input${err !== undefined ? " bad" : ""}"><input type="number" inputmode="numeric" step="1" min="${lo}" max="${hi}" data-st-limit="${kind}" value="${escape(String(this.val(`status_${kind}_limit`)))}" aria-label="${escape(t("stLoadLimit", name))}"><span class="unit">%</span></span>
          <label class="switch"><input type="checkbox" data-st-alert="${kind}" ${this.val(`status_${kind}_alert`) ? "checked" : ""} aria-label="${escape(t("stLoadOn", name))}"><span></span></label></span></div>
          ${err !== undefined ? `<div class="opt-warn" role="alert">${this.h.mdi("alert", 14)}<span>${escape(t("stLoadRange", lo, hi))}</span></div>` : ""}
          <div class="opt-line st-min"><span class="opt-label">${escape(t("stLoadMinutes"))}</span>
          <span class="st-ctl"><span class="opt-input${mbad ? " bad" : ""}"><input type="number" inputmode="numeric" step="1" min="${mlo}" max="${mhi}" data-st-minutes="${kind}" value="${escape(String(this.val(minutesKey(kind))))}" aria-label="${escape(t("stLoadMinutesOf", name))}"><span class="unit">${escape(t("stLoadMinUnit"))}</span></span><span class="st-pad" aria-hidden="true"></span></span></div>
          ${mbad ? `<div class="opt-warn" role="alert">${this.h.mdi("alert", 14)}<span>${escape(t("stLoadMinRange", mlo, mhi))}</span></div>` : ""}
          ${noPercent && this.val(`status_${kind}_alert`) ? `<div class="opt-short">${escape(t("stLoadNoPercent"))}</div>` : ""}</div>`;
    }).join("");
    return `<div class="set-title">${escape(t("stLoadTitle"))}</div>${rows}<div class="opt-short">${escape(t("stLoadShort"))}</div>`;
  }

  // Alter als Satz: "vor 8 Sek.", "vor 3 Min.", "vor 2 Std."
  ago(seconds) {
    const s = Math.max(0, Math.round(seconds));
    if (s < 90) return this.t("stAgoSec", s);
    if (s < 5400) return this.t("stAgoMin", Math.round(s / 60));
    return this.t("stAgoHour", Math.round(s / 3600));
  }

  partText(p) {
    const t = (k, ...a) => this.t(k, ...a);
    if (p.state !== "ok") {
      if (p.age_s == null) return t("stNotLoaded");
      return p.expect_s ? t("stLastTickOld", Math.max(1, Math.round(p.age_s / 60)), p.expect_s) : t("stOverdue", Math.max(1, Math.round(p.age_s / 60)));
    }
    if (p.id === "routines") return t("stRoutinesOk", p.loaded ?? 0);
    if (p.id === "magic") return t("stMagicOk", p.loaded ?? 0);
    if (p.expect_s) return p.last ? t("stLastTick", this.ago(this.data.now - p.last)) : t("stWaiting");
    return t("stActive");
  }

  // Knopf "Neu starten" nur bei einem Teil, der nicht läuft (verspätet oder steht)
  actsHtml(p) {
    if (p.state === "ok" || this.ui.confirm === p.id) return "";
    const busy = this.ui.busy === p.id;
    return `<span class="st-acts"><button type="button" class="linkbtn" data-st-restart="${this.h.escape(p.id)}"${this.ui.busy ? " disabled" : ""}>${this.h.escape(this.t(busy ? "stRestartBusy" : "stRestart"))}</button></span>`;
  }

  // Rückfrage unter der Zeile; was der Neustart tut und was er nicht tut
  confirmHtml(p) {
    const { escape } = this.h;
    const t = (k, ...a) => this.t(k, ...a);
    const busy = this.ui.busy === p.id;
    const name = t(`stPart_${p.id}`);
    return `<div class="st-confirm mg-confirm"><b>${escape(t("stRestartAsk", name))}</b>
      <small>${escape(t("stRestartNote"))}${p.id === "routines" ? ` ${escape(t("stRestartNoteRoutines"))}` : ""}</small>
      <div class="mg-btns small"><button type="button" class="dlg-btn" data-st-restart-no${busy ? " disabled" : ""}>${this.h.mdi("close", 18)}${escape(t("rtCancel"))}</button>
      <button type="button" class="dlg-btn primary" data-st-restart-yes="${escape(p.id)}"${busy ? " disabled" : ""}>${this.h.mdi("reset", 18)}${escape(t(busy ? "stRestartBusy" : "stRestartYes"))}</button></div></div>`;
  }

  // Letztes gelungenes Backup (seit 2.262.0, Wunsch des Nutzers): eigener Abschnitt unter den Diensten, mit Zeit, Dauer und dem Weg zur Backup-Seite von
  // Home Assistant. Die Daten kommen aus der Backup-Überwachung (backup_alert.py): Ende und Dauer des letzten beobachteten Laufs, sonst der Zeitpunkt des Sensors
  lastBackupHtml() {
    const { escape, mdi } = this.h;
    const t = (k, ...a) => this.t(k, ...a);
    const last = this.data?.backup?.last;
    let main = t("stBkLastNone");
    let sub = "";
    if (last?.at) {
      const ago = Math.max(0, (Date.now() + (this.host._offset || 0)) / 1000 - last.at);
      main = `${this.host._fmtTime(last.at, true)} · ${ago < 60 ? t("seenNow") : t("seenAgo", this.host._fmtSeconds(ago, true))}`;
      sub = last.secs != null ? t("stBkLastDur", this.host._fmtSeconds(last.secs)) : t("stBkLastDurUnknown");
    }
    return `<div class="set-title">${escape(t("stBkLastTitle"))}</div>
      <div class="st-card"><button type="button" class="st-bklast" data-st-bkopen title="${escape(t("stBkLastOpen"))}" aria-label="${escape(t("stBkLastOpen"))}">
        <span class="st-t"><b>${escape(main)}</b>${sub ? `<small>${escape(sub)}</small>` : ""}</span><span class="cbtn" aria-hidden="true">${mdi("chevronRight", 16)}</span></button></div>`;
  }

  zoneHtml() {
    const { escape, mdi } = this.h;
    const t = (k, ...a) => this.t(k, ...a);
    const d = this.data;
    if (!d) return this.error ? `<p class="mg-note">${escape(t("stLoadError", this.error))}</p>` : this.firstLoadHtml();
    const bad = d.problems > 0;
    const names = d.parts.filter((p) => p.state !== "ok").map((p) => t(`stPart_${p.id}`)).join(", ");
    const banner = bad
      ? `<div class="st-banner bad"><span class="ic">${mdi("pulse", 22)}</span><span><b>${escape(t("stProblems", d.problems))}</b><small>${escape(t("stProblemsSub", names))}</small></span></div>`
      : `<div class="st-banner ok"><span class="ic">${mdi("check", 22)}</span><span><b>${escape(t("stAllOk"))}</b><small>${escape(t("stAllOkSub", d.parts.length))}</small></span></div>`;
    const pill = (state) => `<span class="pill ${state === "ok" ? "on" : state === "late" ? "warn" : "off"}"><span class="pd"></span>${escape(t(`stState_${state}`))}</span>`;
    const parts = [...d.parts].sort((a, b) => PART_ORDER.indexOf(a.id) - PART_ORDER.indexOf(b.id));
    const rows = parts.map((p) => `<div class="st-line"><span class="st-t"><b>${escape(t(`stPart_${p.id}`))}</b><small>${escape(this.partText(p))}</small>${this.actsHtml(p)}</span>${pill(p.state)}</div>${this.ui.confirm === p.id ? this.confirmHtml(p) : ""}`).join("");
    const started = new Date(d.started * 1000).toLocaleString(this.host._locale?.() || undefined, { dateStyle: "short", timeStyle: "short" });
    const flash = this.ui.flash ? `<div class="st-flash" role="status">${mdi("check", 16)}<span>${escape(this.ui.flash)}</span></div>` : "";
    return `<div class="set-title">${escape(t("stStateTitle"))}</div>${banner}${flash}<div class="st-card">${rows}</div>
      ${this.lastBackupHtml()}
      <p class="st-start">${escape(t("stStart", started, d.routines_loaded, d.routines_missed))}</p>
      ${this.error ? `<div class="dlg-error" role="alert">${escape(this.error)}</div>` : ""}`;
  }

  // Eine Kurve mit Fläche und Hilfslinien bei 0, halber und voller Höhe (Prozent: 0 bis 100; sonst bis zur Achse des Sensors)
  plotHtml(m) {
    const { escape } = this.h;
    const span = m.end - m.start || 1;
    const x = (at) => Math.max(0, Math.min(1000, ((at - m.start) / span) * 1000));
    const top = m.mode === "absolute" ? m.axis_max || 1 : 100;
    const y = (v) => 100 - Math.max(0, Math.min(100, (v / top) * 100));
    const pts = m.points;
    const line = pts.map(([at, v], i) => `${i ? "L" : "M"}${x(at).toFixed(1)},${y(v).toFixed(2)}`).join(" ");
    const area = `${line} L${x(pts[pts.length - 1][0]).toFixed(1)},100 L${x(pts[0][0]).toFixed(1)},100 Z`;
    const marks = [top, top / 2, 0];
    // Zeitstrahl (seit 2.70.0): Uhrzeiten bei 24 Std. (alle 3 Stunden), sonst Tage bzw. Monate; wie bei Batterie und Empfang
    const ticks = this.ticks(m);
    const vlines = ticks.map((tk) => `<line class="bh-grid bh-v" x1="${(tk.pos * 10).toFixed(1)}" x2="${(tk.pos * 10).toFixed(1)}" y1="0" y2="100" vector-effect="non-scaling-stroke"/>`).join("");
    const grid = vlines + marks.map((v) => `<line class="bh-grid" x1="0" x2="1000" y1="${y(v)}" y2="${y(v)}" vector-effect="non-scaling-stroke"/>`).join("");
    const labels = marks.map((v) => `<span class="st-sys-y" style="top:${y(v)}%">${this.num(v)}</span>`).join("");
    const tickRow = `<div class="avail-ticks bh-ticks st-sys-ticks" data-st-ticks>${ticks
      .map((tk) => `<span class="${tk.minor ? "minor" : ""}" style="left:${tk.pos.toFixed(2)}%">${escape(tk.label)}</span>`)
      .join("")}<span class="now-label">${escape(this.t("stSysNow"))}</span></div>`;
    return `<div class="st-sys-plot"><svg class="bh-svg" viewBox="0 0 1000 100" preserveAspectRatio="none" aria-hidden="true">${grid}<path class="bh-area" d="${area}"/><path class="bh-line" d="${line}" vector-effect="non-scaling-stroke"/></svg>${labels}</div>${tickRow}`;
  }

  // Marken des Zeitstrahls je Zeitraum (die Hilfsfunktion des Panels kennt 24h, 7d, 30d, 90d, 180d und 365d)
  ticks(m) {
    const mode = { 1: "24h", 7: "7d", 30: "30d", 90: "90d", 180: "180d", 365: "365d" }[m.days] || "24h";
    return this.host._ticks?.(m.start, m.end, mode) || [];
  }

  // Zahl im Format der HA-Sprache, eine Nachkommastelle nur wenn nötig
  num(n) {
    return Number(n).toLocaleString(this.host._locale?.() || undefined, { maximumFractionDigits: 1 });
  }

  // Knopf "Einschalten" für ausgeschaltete Sensoren (mit Namen), danach der Hinweis, dass HA die Integration gleich neu lädt
  enableHtml(m) {
    const { escape } = this.h;
    const t = (k, ...a) => this.t(k, ...a);
    if (!m.disabled?.length) return "";
    if (this.ui.enabled[m.id]) return `<p class="st-sys-note ok" role="status">${escape(t("stSysEnabled"))}</p>`;
    const list = m.disabled.map((d) => `<li>${escape(d.name)} <small>(${escape(d.entity_id)})</small></li>`).join("");
    if (this.ui.enableAsk === m.id || this.ui.enabling === m.id) {
      const busy = this.ui.enabling === m.id;
      return `<div class="st-confirm mg-confirm" data-st-enable-confirm><b>${escape(t("stSysEnableAsk"))}</b><ul class="st-sys-list">${list}</ul><small>${escape(t("stSysEnableNote"))}</small>
        <div class="mg-btns small"><button type="button" class="dlg-btn" data-st-enable-no${busy ? " disabled" : ""}>${this.h.mdi("close", 18)}${escape(t("rtCancel"))}</button>
        <button type="button" class="dlg-btn primary" data-st-enable="${escape(m.id)}"${this.ui.enabling ? " disabled" : ""}>${this.h.mdi("power", 18)}${escape(t(busy ? "stSysEnabling" : "stSysEnableYes"))}</button></div></div>`;
    }
    return `<ul class="st-sys-list">${list}</ul><div class="st-sys-act"><button type="button" class="dlg-btn" data-st-enable-ask="${escape(m.id)}"${this.ui.enabling ? " disabled" : ""}>${this.h.mdi("power", 18)}${escape(t("stSysEnable"))}</button></div>`;
  }

  metricHtml(m) {
    if (m.id === "net") return this.netHtml(m);
    const { escape } = this.h;
    const t = (k, ...a) => this.t(k, ...a);
    const title = t(`stSys${m.id[0].toUpperCase()}${m.id.slice(1)}`);
    const range = this.ranges[m.id] || "24h";
    const scope = m.scope === "own" ? m.name : m.scope === "none" ? "" : t(`stSysScope_${m.scope}`);
    const absolute = m.mode === "absolute";
    const val = `<span class="st-sys-val" data-st-now>${this.valHtml(m)}</span>`;
    const tabs = `<div class="sub-tabs" role="tablist">${SYS_RANGES.map((k) => `<button type="button" role="tab" class="sub-tab${k === range ? " on" : ""}" data-st-range="${k}" data-st-kind="${escape(m.id)}" aria-selected="${k === range}">${escape(t(`stSysRange_${k}`))}</button>`).join("")}</div>`;
    let body;
    if (!m.entity_id) {
      // Ohne "System Monitor": sagen, wie man es hinzufügt (nicht zwingend, die Auswahl unten nimmt jeden Sensor)
      const noInteg = this.sys && this.sys.integrations && !this.sys.integrations.systemmonitor && !m.disabled?.length;
      body = `<p class="st-sys-note">${escape(t(m.disabled?.length ? "stSysOff" : noInteg ? "stSysNoInteg" : "stSysNone"))}</p>${this.enableHtml(m)}${
        noInteg ? `<div class="st-sys-act"><button type="button" class="dlg-btn" data-st-add>${this.h.mdi("plus", 18)}${escape(t("stSysAdd"))}</button></div>` : ""
      }`;
    }
    else if (m.missing) body = `<p class="st-sys-note warn">${escape(t("stSysMissing"))}</p>`;
    else if (m.pending) body = `<p class="st-sys-note" role="status">${escape(t("stSysPending"))}</p>`;
    else if (m.off) body = `<p class="st-sys-note warn">${escape(t("stSysOwnOff"))}</p>${this.enableHtml(m)}`;
    else if (this.sysLoading[m.id]) {
      // Zeitraum gewechselt, Kurve lädt: die alte bleibt gedimmt stehen, die Ladeanzeige liegt darüber (Reiter und Fuss zeigen schon den neuen Zeitraum)
      const loader = this.host._loaderHtml("var(--dp-primary)");
      body = `<div class="pl-ldwrap">${m.points.length ? this.plotHtml(m) : `<div class="st-sys-plot"></div>`}${loader}</div><div class="st-sys-foot"><span>${escape(t(`stSysAgo_${range}`))}</span><span class="mid"></span></div>`;
    }
    else if (!m.points.length) body = `<p class="st-sys-note">${escape(t("stSysNoData"))}</p>`;
    else {
      const stats =
        m.avg != null && m.max != null ? (absolute ? t("stSysAvgMaxUnit", this.num(m.avg), this.num(m.max), m.unit) : t("stSysAvgMax", Math.round(m.avg), Math.round(m.max))) : "";
      body = `${this.plotHtml(m)}<div class="st-sys-foot"><span>${escape(t(`stSysAgo_${range}`))}</span><span class="mid">${escape(stats)}</span></div>
        ${!["24h", "7d"].includes(range) && m.source !== "statistics" ? `<p class="st-sys-note">${escape(t("stSysNoStats"))}</p>` : ""}`;
    }
    // Festplatte: wie viel das in Gigabyte ist (seit 2.69.0), sonst ein Hinweis, welche Sensoren dazu fehlen
    const sz = m.size;
    const size = sz
      ? `<div class="st-sys-size" data-st-size>${escape(t("stSysSize", this.num(sz.used), this.num(sz.total), sz.unit, this.num(sz.free)))}</div>`
      : m.id === "disk" && m.entity_id && !m.missing && m.disabled?.length
        ? `<p class="st-sys-note">${escape(t(absolute ? "stSysSizeOffAbs" : "stSysSizeOff"))}</p>${this.enableHtml(m)}`
        : "";
    return `<div class="st-sys" data-st-metric-card="${escape(m.id)}"><div class="st-sys-head"><span class="st-sys-t"><b>${escape(title)}</b>${scope ? `<small>${escape(scope)}</small>` : ""}</span>${val}</div>${size}${tabs}${body}</div>`;
  }

  // --- Netzwerk (seit 2.249.0, docs/mockups/network-v1, Variante A): eine Kurve mit zwei Linien, Eingang und Ausgang -----------------------

  // Rate in Mbit/s lesbar: unter 1 in kbit/s, ab 1000 in Gbit/s; eine Nachkommastelle bis 100
  rate(v) {
    const [x, unit] = v >= 1000 ? [v / 1000, "Gbit/s"] : v > 0 && v < 1 ? [v * 1000, "kbit/s"] : [v, "Mbit/s"];
    return { num: Number(x).toLocaleString(this.host._locale?.() || undefined, { maximumFractionDigits: x < 100 ? 1 : 0 }), unit };
  }

  // Datum kurz (Tag und Monat, in einem anderen Jahr mit Jahr): seit wann die Spitze gemessen wird
  day(seconds) {
    const d = new Date(seconds * 1000);
    const opts = { day: "numeric", month: "numeric", ...(d.getFullYear() === new Date().getFullYear() ? {} : { year: "numeric" }) };
    return d.toLocaleDateString(this.host._locale?.() || undefined, opts);
  }

  // Menge in Byte (Summe im Zeitraum), dezimal wie im Netzwerk üblich: kB, MB, GB, TB
  bytes(n) {
    const steps = [[1e12, "TB"], [1e9, "GB"], [1e6, "MB"], [1e3, "kB"]];
    const [div, unit] = steps.find(([d]) => n >= d) || [1, "B"];
    const x = n / div;
    return `${Number(x).toLocaleString(this.host._locale?.() || undefined, { maximumFractionDigits: x < 100 ? 1 : 0 })} ${unit}`;
  }

  // Kurve mit zwei Linien (Eingang mit Fläche); die Achse bis axis_max in der Einheit, die zu ihr passt (kbit/s, Mbit/s, Gbit/s)
  netPlotHtml(m) {
    const { escape } = this.h;
    const span = m.end - m.start || 1;
    const x = (at) => Math.max(0, Math.min(1000, ((at - m.start) / span) * 1000));
    const top = m.axis_max || 1;
    const y = (v) => 100 - Math.max(0, Math.min(100, (v / top) * 100));
    const path = (pts) => pts.map(([at, v], i) => `${i ? "L" : "M"}${x(at).toFixed(1)},${y(v).toFixed(2)}`).join(" ");
    const [factor] = top >= 1000 ? [1 / 1000] : top < 1 ? [1000] : [1];
    const ticks = this.ticks(m);
    const marks = [top, top / 2, 0];
    const vlines = ticks.map((tk) => `<line class="bh-grid bh-v" x1="${(tk.pos * 10).toFixed(1)}" x2="${(tk.pos * 10).toFixed(1)}" y1="0" y2="100" vector-effect="non-scaling-stroke"/>`).join("");
    const grid = vlines + marks.map((v) => `<line class="bh-grid" x1="0" x2="1000" y1="${y(v)}" y2="${y(v)}" vector-effect="non-scaling-stroke"/>`).join("");
    const labels = marks.map((v) => `<span class="st-sys-y" style="top:${y(v)}%">${this.num(v * factor)}</span>`).join("");
    const { in: inn, out } = m.points;
    const area = inn.length ? `${path(inn)} L${x(inn[inn.length - 1][0]).toFixed(1)},100 L${x(inn[0][0]).toFixed(1)},100 Z` : "";
    const tickRow = `<div class="avail-ticks bh-ticks st-sys-ticks" data-st-ticks>${ticks
      .map((tk) => `<span class="${tk.minor ? "minor" : ""}" style="left:${tk.pos.toFixed(2)}%">${escape(tk.label)}</span>`)
      .join("")}<span class="now-label">${escape(this.t("stSysNow"))}</span></div>`;
    return `<div class="st-sys-plot"><svg class="bh-svg" viewBox="0 0 1000 100" preserveAspectRatio="none" aria-hidden="true">${grid}${
      inn.length ? `<path class="bh-area nw-a-in" d="${area}"/><path class="bh-line nw-l-in" d="${path(inn)}" vector-effect="non-scaling-stroke"/>` : ""
    }${out.length ? `<path class="bh-line nw-l-out" d="${path(out)}" vector-effect="non-scaling-stroke"/>` : ""}</svg>${labels}</div>${tickRow}`;
  }

  netHtml(m) {
    const { escape } = this.h;
    const t = (k, ...a) => this.t(k, ...a);
    const range = this.ranges.net || "24h";
    const scope = m.scope === "own" ? m.interface : m.interface ? `${t("stSysScope_host")} · ${m.interface}` : "";
    const head = `<div class="st-sys-head"><span class="st-sys-t"><b>${escape(t("stSysNet"))}</b>${scope ? `<small>${escape(scope)}</small>` : ""}</span>${
      m.interface && !m.missing && !m.pending && !m.off ? `<span class="nw-vals" data-st-now>${this.netValsHtml(m)}</span>` : ""
    }</div>`;
    const tabs = `<div class="sub-tabs" role="tablist">${SYS_RANGES.map((k) => `<button type="button" role="tab" class="sub-tab${k === range ? " on" : ""}" data-st-range="${k}" data-st-kind="net" aria-selected="${k === range}">${escape(t(`stSysRange_${k}`))}</button>`).join("")}</div>`;
    const has = m.points.in.length || m.points.out.length;
    let body;
    if (!m.interface) {
      // Nichts gefunden: ausgeschaltet (Knopf zum Einschalten), System Monitor fehlt (Knopf zum Hinzufügen) oder sonst ein Hinweis
      const noInteg = this.sys && this.sys.integrations && !this.sys.integrations.systemmonitor && !m.disabled?.length;
      body = `<p class="st-sys-note">${escape(t(m.disabled?.length ? "stSysOff" : noInteg ? "stSysNetNoInteg" : "stSysNetNone"))}</p>${this.enableHtml(m)}${
        noInteg ? `<div class="st-sys-act"><button type="button" class="dlg-btn" data-st-add>${this.h.mdi("plus", 18)}${escape(t("stSysAdd"))}</button></div>` : ""
      }`;
    }
    else if (m.missing) body = `<p class="st-sys-note warn">${escape(t("stSysNetMissing"))}</p>`;
    else if (m.pending) body = `<p class="st-sys-note" role="status">${escape(t("stSysPending"))}</p>`;
    else if (m.off) body = `<p class="st-sys-note warn">${escape(t("stSysNetOff"))}</p>${this.enableHtml(m)}`;
    else if (this.sysLoading.net) {
      // Zeitraum gewechselt: die alte Kurve bleibt gedimmt, die Ladeanzeige liegt darüber (wie bei den anderen Karten)
      const loader = this.host._loaderHtml("var(--dp-primary)");
      body = `<div class="pl-ldwrap">${has ? this.netPlotHtml(m) : `<div class="st-sys-plot"></div>`}${loader}</div><div class="st-sys-foot"><span>${escape(t(`stSysAgo_${range}`))}</span><span class="mid"></span></div>`;
    }
    else if (!has) body = `<p class="st-sys-note">${escape(t("stSysNoData"))}</p>`;
    else {
      // Ø und Spitze stehen seit 2.253.0 in den Kacheln je Richtung (vorher eine Zeile im Fuss, auf dem Handy abgeschnitten): die Spitze ist die
      // höchste Rate über eine Minute, in jedem Zeitraum gleich gemessen; reicht die Messung nicht über den ganzen Zeitraum, steht das Datum dabei
      const shown = (v) => { const r = this.rate(v); return `${r.num} ${r.unit}`; };
      const total = (dir) => {
        const since = m.max_since?.[dir];
        const avg = m.avg[dir] == null ? "" : `<small data-st-net-avg>${escape(t("stSysNetAvg", shown(m.avg[dir])))}</small>`;
        const peak = m.max[dir] == null ? "" : `<small data-st-net-peak>${escape(t("stSysNetPeak", shown(m.max[dir])))}${since ? ` <i data-st-net-since>${escape(t("stSysNetPeakSince", this.day(since)))}</i>` : ""}</small>`;
        return `<div class="nw-${dir}"><span>${escape(t(dir === "in" ? "stSysNetIn" : "stSysNetOut"))}, ${escape(t(`stSysRange_${range}`))}</span><b>${m.total[dir] == null ? "–" : escape(this.bytes(m.total[dir]))}</b>${avg}${peak}</div>`;
      };
      body = `${this.netPlotHtml(m)}<div class="st-sys-foot"><span>${escape(t(`stSysAgo_${range}`))}</span><span class="mid"></span></div>
        <div class="nw-sum" data-st-net-sum>${total("in")}${total("out")}</div>
        ${m.max.in != null || m.max.out != null ? `<p class="st-sys-note nw-note" data-st-net-note>${escape(t("stSysNetPeakNote"))}</p>` : ""}
        ${!["24h", "7d"].includes(range) && m.source !== "statistics" ? `<p class="st-sys-note">${escape(t("stSysNoStats"))}</p>` : ""}`;
    }
    return `<div class="st-sys" data-st-metric-card="net">${head}${tabs}${body}</div>`;
  }

  // Sensoren zur Auswahl für die Art: Prozent-Sensoren für CPU und RAM, bei der Festplatte auch Sensoren in Gigabyte; gefiltert nach der Eingabe
  pickOptions(kind) {
    const q = this.ui.pickQ.trim().toLowerCase();
    const own = this.val(SYS_OPTION[kind]) || "";
    // Alle Sensor-Entitäten mit Zahl; die naheliegenden (Prozent, bei der Festplatte auch Gigabyte) stehen vorn, den Rest findet die Suche
    const fits = (c) => c.pref && (kind === "disk" || c.unit === "%");
    let list = [...(this.sys?.candidates || [])].sort((a, b) => Number(fits(b)) - Number(fits(a)));
    // Gewählt, aber nicht (mehr) in der Liste: trotzdem anzeigen, damit die Wahl sichtbar bleibt
    if (own && !list.some((c) => c.entity_id === own)) list = [{ entity_id: own, name: own, unit: "" }, ...list];
    return list.filter((c) => !q || `${c.name} ${c.entity_id}`.toLowerCase().includes(q));
  }

  // Schnittstellen zur Auswahl (Netzwerk): Name, bei ausgeschalteten Zählern mit Hinweis; gefiltert nach der Eingabe
  pickInterfaces() {
    const q = this.ui.pickQ.trim().toLowerCase();
    const own = this.val(SYS_OPTION.net) || "";
    let list = (this.sys?.interfaces || []).map((i) => ({ entity_id: i.interface, name: i.interface, off: i.off }));
    if (own && !list.some((c) => c.entity_id === own)) list = [{ entity_id: own, name: own }, ...list];
    return list.filter((c) => !q || c.name.toLowerCase().includes(q));
  }

  pickListHtml(kind) {
    const { escape, mdi } = this.h;
    const t = (k, ...a) => this.t(k, ...a);
    const own = this.val(SYS_OPTION[kind]) || "";
    const m = this.sys.metrics.find((x) => x.id === kind);
    const autoName = m && m.scope !== "own" && m.entity_id ? m.name : "";
    const q = this.ui.pickQ.trim();
    const all = kind === "net" ? this.pickInterfaces() : this.pickOptions(kind);
    const shown = all.slice(0, PICK_MAX);
    const row = (id, name, sub) => `<button type="button" class="st-opt${id === own ? " on" : ""}" role="radio" aria-checked="${id === own}" data-st-kind="${escape(kind)}" data-st-choose="${escape(id)}"><span class="st-opt-t"><b>${escape(name)}</b>${sub ? `<small>${escape(sub)}</small>` : ""}</span>${id === own ? mdi("check", 18) : ""}</button>`;
    const rows = [
      // "Automatisch" steht immer oben (auch wenn die Suche sonst nichts findet), solange nichts getippt ist
      ...(q ? [] : [row("", autoName ? t("stSysAuto", autoName) : t("stSysAutoNone"), "")]),
      ...shown.map((c) => row(c.entity_id, c.name, kind === "net" ? (c.off ? t("stSysIfaceOff") : "") : c.name === c.entity_id ? "" : c.entity_id)),
    ];
    if (!shown.length) rows.push(`<p class="st-sys-note">${escape(t("listSearchNone"))}</p>`);
    if (all.length > shown.length) rows.push(`<p class="st-sys-note">${escape(t("stSysPickMore", all.length - shown.length))}</p>`);
    return rows.join("");
  }

  // Auswahl des Sensors je Art: automatisch oder ein eigener, mit Suchfeld (eine Liste mit Dutzenden Sensoren lässt sich sonst nicht lesen)
  sourceHtml() {
    const { escape, mdi } = this.h;
    const t = (k, ...a) => this.t(k, ...a);
    const rows = this.sys.metrics
      .map((m) => {
        const own = this.val(SYS_OPTION[m.id]) || "";
        const known = own && this.sys.candidates.find((c) => c.entity_id === own);
        const label = own ? known?.name || own : m.entity_id && m.scope !== "own" ? t("stSysAuto", m.name) : t("stSysAutoNone");
        const open = this.ui.pick === m.id;
        const title = t(`stSys${m.id[0].toUpperCase()}${m.id.slice(1)}`);
        const picker = open
          ? `<div class="st-pick"><label class="list-search" data-for="st-pick">${mdi("search", 18)}<input type="search" data-st-pickq value="${escape(this.ui.pickQ)}" placeholder="${escape(t("stSysPickSearch"))}" aria-label="${escape(t("stSysPickSearch"))}" enterkeyhint="search" autocomplete="off" autocapitalize="off" spellcheck="false">${this.host._fieldClearHtml("data-fc", "", this.ui.pickQ)}</label>
              <div class="st-pick-list" role="radiogroup" data-st-picklist>${this.pickListHtml(m.id)}</div></div>`
          : "";
        return `<div class="opt"><div class="opt-line"><span class="opt-label">${escape(title)}</span>
          <button type="button" class="st-pickbtn" data-st-pick="${escape(m.id)}" aria-expanded="${open}" aria-label="${escape(title)}"><span>${escape(label)}</span>${mdi("chevronDown", 18)}</button></div>${picker}</div>`;
      })
      .join("");
    return `<div class="set-title">${escape(t("stSysSrcTitle"))}</div>${rows}<div class="opt-short">${escape(t("stSysSrcShort"))}</div><div class="opt-short">${escape(t("stSysSrcNet"))}</div>`;
  }

  // Erstes Laden ohne alten Inhalt (seit 2.252.0): die drei Punkte allein in der Mitte, nie ein Text "Lädt …" (Design-Regel Ladeanzeige)
  firstLoadHtml() {
    return `<div class="pl-ldwrap empty" data-st-first>${this.host._loaderHtml("var(--dp-primary)", true)}</div>`;
  }

  // CPU, Arbeitsspeicher, Festplatte (status_system); jede Kurve hat ihren Zeitraum
  systemHtml() {
    const { escape } = this.h;
    const t = (k, ...a) => this.t(k, ...a);
    if (!this.sys) return this.sysError ? `<p class="mg-note">${escape(t("stSysError", this.sysError))}</p>` : this.firstLoadHtml();
    return `${this.sys.metrics.map((m) => this.metricHtml(m)).join("")}
      ${this.sysError ? `<div class="dlg-error" role="alert">${escape(t("stSysError", this.sysError))}</div>` : ""}`;
  }

  // Reiterleiste "Dienste" | "System" | "Einstellungen"; ein Punkt an den Einstellungen zeigt ungespeicherte Änderungen in den anderen Reitern
  tabsHtml() {
    const { escape } = this.h;
    const mark = this.changes().length ? " chg" : "";
    return `<div class="sub-tabs" role="tablist">${STATE_TABS.map((id) => {
      const on = id === this.ui.tab;
      return `<button type="button" role="tab" class="sub-tab${on ? " on" : ""}${id === "settings" && !on ? mark : ""}" data-st-tab="${id}" aria-selected="${on}">${escape(this.t(`stTab_${id}`))}</button>`;
    }).join("")}</div>`;
  }

  settingsHtml() {
    const { escape } = this.h;
    const source = this.sys ? this.sourceHtml() : `<div class="set-title">${escape(this.t("stSysSrcTitle"))}</div>${this.sysError ? `<p class="mg-note">${escape(this.t("stSysError", this.sysError))}</p>` : this.firstLoadHtml()}`;
    const err = this.ui.saveError ? `<div class="dlg-error" role="alert">${escape(this.t("settingsSaveError"))} ${escape(this.ui.saveError)}</div>` : "";
    return `${this.configHtml()}${this.backupHtml()}${this.loadHtml()}${source}${err}`;
  }

  html() {
    const body = this.ui.tab === "settings" ? this.settingsHtml() : this.ui.tab === "system" ? this.systemHtml() : this.zoneHtml();
    return `${this.tabsHtml()}${body}`;
  }
}
