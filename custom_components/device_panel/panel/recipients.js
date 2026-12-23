/**
 * Empfängergruppen (seit 2.248.0, Wunsch des Nutzers; Vorbild: Alarmageddon 1.100.0): mehrere Empfänger unter einem Namen, als eigener Dienst
 * "notify.<name>" in Home Assistant. Dazu die Gruppen, die Home Assistant schon kennt (nur lesbar, mit der Marke "Home Assistant"). Ein einziges
 * Fenster für alles: die Liste (Suche, Filter Alle / Eigene / Home Assistant) und das Formular (Name, Mitglieder). Es öffnet aus dem Kapitel
 * "Überwachung und Meldungen" (ganz oben im Reiter "Allgemein") und aus dem Einrichtungsassistenten (Schritt "Meldungen"): dasselbe Fenster, nichts doppelt
 * gepflegt. Sofort gespeichert (WebSocket recipient_group_*), nicht Teil des Entwurfs der Einstellungen. Nur Administratoren.
 */

// Wie der Server (recipient_groups.service_name): Kleinschrift, alles ausser Buchstaben und Ziffern wird "_", ohne Buchstabe oder Ziffer kein Name.
// Nur für die Vorschau; massgebend ist der Server.
export function serviceName(name) {
  const text = String(name || "").normalize("NFKD").replace(/[̀-ͯ]/g, "");
  if (!/[a-z0-9]/i.test(text)) return "";
  return text.toLowerCase().replace(/[^a-z0-9]+/g, "_").replace(/^_+|_+$/g, "");
}

// "notify.mobile_app_handy_anna" -> "Handy Anna": die Companion-App-Dienste lesbar, andere Dienste mit ihrem Namen
export function memberLabel(service) {
  const base = String(service || "").replace(/^notify\./, "").replace(/^mobile_app_/, "");
  const text = base.replace(/_+/g, " ").trim();
  return text ? text.replace(/(^|\s)(\S)/g, (_m, space, ch) => space + ch.toUpperCase()) : String(service || "");
}

export class RecipientGroupsUi {
  constructor(host, deps) {
    this.host = host;
    this.h = deps;
    this.own = [];
    this.ha = [];
    this.candidates = [];
    this.max = 20;
    this.maxMembers = 20;
    this.nameMax = 40;
    this.loaded = false;
    this.error = "";
    this.q = "";
    this.filter = "all";
    this.form = null; // offenes Formular: { id, name, members: [Dienste], error, saving }
  }

  t(key, ...args) {
    return this.host._t(key, ...args);
  }

  get listDlg() {
    return this.host.shadowRoot.querySelector("dialog.rg-dlg");
  }

  get formDlg() {
    return this.host.shadowRoot.querySelector("dialog.rg-form-dlg");
  }

  get admin() {
    return this.host._hass?.user?.is_admin !== false;
  }

  // Die Liste kommt auf Abruf (nur Administratoren), nie mit den Daten für alle
  async load() {
    if (!this.host._hass || !this.admin) return;
    const stamp = () => JSON.stringify([this.own, this.ha]);
    const before = stamp();
    try {
      this._apply(await this.host._hass.callWS({ type: "device_panel/recipient_groups" }));
      this.error = "";
    } catch (err) {
      this.error = this.h.errText(err);
    }
    this.loaded = true;
    // Blosses Öffnen ändert nichts am Ziel: der Assistent lädt seine Auswahl nur neu, wenn sich die Gruppen geändert haben
    this._changed(before !== stamp());
    this.refreshMembers();
  }

  _apply(res) {
    if (!res || !Array.isArray(res.own)) return;
    this.own = res.own;
    this.ha = res.ha || [];
    this.candidates = res.candidates || [];
    this.max = res.max || this.max;
    this.maxMembers = res.max_members || this.maxMembers;
    this.nameMax = res.name_max || this.nameMax;
    this.loaded = true;
  }

  // Alles nachführen, was die Gruppen zeigt: das Kapitel in den Einstellungen, die Liste und im Einrichtungsassistenten die Auswahl des Ziels
  _changed(targets = true) {
    if (this.host._settings && this.host.shadowRoot.querySelector("dialog.settings")?.open) this.host._renderSettings();
    this.renderList();
    if (targets) this.host._wizard?.refreshTargets?.();
  }

  // ----- Kapitel in den Einstellungen (Überwachung und Meldungen, ganz oben in "Allgemein") -----

  chapterHtml() {
    const { escape, mdi } = this.h;
    const full = this.own.length >= this.max;
    const count = this.loaded
      ? `<b>${escape(this.t("rgCount", this.own.length))}</b>${this.ha.length ? ` <span class="rg-t2">${escape(this.t("rgHaMore", this.ha.length))}</span>` : ""}`
      : `<span class="rg-t2">${escape(this.t("rgLoading"))}</span>`;
    return `<div class="opt rg-sum">
      <div class="opt-short">${escape(this.t("rgIntro"))}</div>
      <div class="rg-sum-head"><div class="rg-sum-tx">${count}</div></div>
      <div class="rg-sum-btns"><button type="button" class="dlg-btn" data-set="rg-add"${full ? " disabled" : ""}>${mdi("plus", 18)}<span>${escape(this.t("rgAdd"))}</span></button>
        <button type="button" class="dlg-btn" data-set="rg-open">${mdi("accountMultiple", 18)}<span>${escape(this.t("rgOpen"))}</span></button></div>
      ${full ? `<div class="opt-short">${escape(this.t("rgMaxHint", this.max))}</div>` : ""}</div>`;
  }

  // ----- Liste -----

  openList() {
    const dlg = this.listDlg;
    if (!dlg) return;
    if (!dlg.open) {
      this.q = "";
      this.filter = "all";
    }
    this.renderList(true);
    if (!dlg.open) {
      if (typeof dlg.showModal === "function") dlg.showModal();
      else dlg.setAttribute("open", "");
    }
    this.host._blurOnTouch();
    this.load();
  }

  closeList() {
    const dlg = this.listDlg;
    if (dlg?.open) {
      if (typeof dlg.close === "function") dlg.close();
      else dlg.removeAttribute("open");
    }
  }

  // Die gleitende Kapsel der Filter-Leiste setzt seg.js von selbst (ein Beobachter fürs ganze Panel); _initSeg hier nicht aufrufen, es löscht
  // die gemerkte Lage der Kapseln, und der Wechsel springt dann statt zu gleiten.
  renderList(force = false) {
    const dlg = this.listDlg;
    if (!dlg || (!dlg.open && !force)) return;
    const { escape, mdi } = this.h;
    const body = dlg.querySelector("[data-rg-body]");
    // Steht die Liste schon da, nur sie neu zeichnen: das Suchfeld behält Text und Fokus
    if (body && !force) {
      body.innerHTML = this.body();
      const foot = dlg.querySelector("[data-rg-foot]");
      if (foot) foot.innerHTML = this.foot();
      return;
    }
    dlg.innerHTML = `<div class="dlg-head"><span class="dlg-avatar app app-groups">${mdi("accountMultiple", 28)}</span>
        <div class="dlg-title"><h2>${escape(this.t("rgTitle"))}</h2></div>
        <button type="button" class="dlg-close" data-rg="close" title="${escape(this.t("close"))}" aria-label="${escape(this.t("close"))}">${mdi("close", 18)}</button></div>
      <div class="dlg-body"><div class="hc-tools">
          <label class="list-search">${mdi("search", 18)}<input type="search" data-rg="search" value="${escape(this.q)}" placeholder="${escape(this.t("rgFilter"))}" autocomplete="off" aria-label="${escape(this.t("rgFilter"))}">${this.host._fieldClearHtml("data-fc", "", this.q)}</label></div>
        <div data-rg-body>${this.body()}</div>
        <details class="hc-about"><summary>${mdi("info", 16)}<span>${escape(this.t("rgAboutTitle"))}</span></summary>
          <ul><li>${escape(this.t("rgAbout1"))}</li><li>${escape(this.t("rgAbout2"))}</li><li>${escape(this.t("rgAbout3"))}</li></ul></details></div>
      <div class="dlg-actions" data-rg-foot>${this.foot()}</div>`;
  }

  foot() {
    const { mdi, escape } = this.h;
    const full = this.own.length >= this.max;
    return `<button type="button" class="dlg-btn" data-rg="close">${mdi("close", 18)}${escape(this.t("close"))}</button>
      <button type="button" class="dlg-btn primary" data-rg="add"${full ? " disabled" : ""}>${mdi("plus", 18)}${escape(this.t("rgAdd"))}</button>`;
  }

  matches(g) {
    const q = this.q.trim().toLowerCase();
    if (!q) return true;
    return [g.name, g.service, ...(g.members || []).map(memberLabel), ...(g.members || [])].some((x) => String(x).toLowerCase().includes(q));
  }

  pills(members) {
    const { escape } = this.h;
    return `<div class="rg-pills">${members.map((m) => `<span class="rg-pill" title="${escape(m)}">${escape(memberLabel(m))}</span>`).join("") || `<span class="rg-t2">${escape(this.t("rgNoMembers"))}</span>`}</div>`;
  }

  body() {
    const { escape, mdi } = this.h;
    if (!this.loaded) return `<div class="pl-ldwrap empty">${this.host._loaderHtml("var(--dp-primary)")}</div>`;
    if (this.error && !this.own.length && !this.ha.length) return `<div class="dlg-error">${escape(this.error)}</div>`;
    const tabs = [["all", this.own.length + this.ha.length, "rgAll"], ["own", this.own.length, "rgOwn"], ["ha", this.ha.length, "rgHa"]];
    const filterBar = `<div class="sub-tabs rg-filter" role="tablist">${tabs
      .map(([k, n, label]) => `<button type="button" role="tab" class="sub-tab${this.filter === k ? " on" : ""}" data-dlg="rg-filter" data-rg="filter" data-v="${k}" aria-selected="${this.filter === k}">${escape(this.t(label))} <span class="rg-t2">${n}</span></button>`)
      .join("")}</div>`;
    if (!this.own.length && !this.ha.length) {
      return `<div class="hc-empty"><span>${escape(this.t("rgEmpty"))}</span><button type="button" class="dlg-btn primary" data-rg="add">${mdi("plus", 18)}${escape(this.t("rgAdd"))}</button></div>`;
    }
    const list = [...(this.filter === "ha" ? [] : this.own.map((g) => ({ ...g, own: true }))), ...(this.filter === "own" ? [] : this.ha.map((g) => ({ ...g, own: false, id: "" })))].filter((g) => this.matches(g));
    if (!list.length) return `${filterBar}<p class="dlg-note">${escape(this.t("rgNoMatch"))}</p>`;
    const btn = (act, icon, label, id, cls = "") => `<button type="button" class="hc-ib${cls ? ` ${cls}` : ""}" data-rg="${act}" data-id="${escape(id)}" title="${escape(label)}" aria-label="${escape(label)}">${mdi(icon, 18)}</button>`;
    const rows = list.map((g) => {
      const note = g.own && g.registered === false ? `<div class="hc-state warn">${escape(this.t("rgNotRegistered"))}</div>` : "";
      const right = g.own
        ? `<div class="hc-btns">${btn("edit", "pencil", this.t("rgEdit"), g.id)}${btn("delete", "trash", this.t("rgRemove"), g.id, "bad")}</div>`
        : `<span class="rg-lock" title="${escape(this.t("rgReadOnly"))}" aria-label="${escape(this.t("rgReadOnly"))}">${mdi("lock", 16)}</span>`;
      return `<div class="rg-row${g.own ? "" : " ha"}" data-rg-row="${escape(g.id || g.service)}"><div class="rg-name"><b>${escape(g.name)}</b>${g.own ? "" : ` <span class="rg-brand">${mdi("home", 12)} ${escape(this.t("rgBrandHa"))}</span>`}${note}</div>
        <div class="rg-svc">${escape(g.service)}</div><div class="rg-mem">${this.pills(g.members || [])}</div><div class="rg-act">${right}</div></div>`;
    }).join("");
    const head = `<div class="rg-row rg-head" aria-hidden="true"><div>${escape(this.t("rgColName"))}</div><div>${escape(this.t("rgColService"))}</div><div>${escape(this.t("rgColMembers"))}</div><div></div></div>`;
    return `${filterBar}<div class="rg-rows">${head}${rows}</div><p class="rg-note">${escape(this.t("rgHaNote"))}</p>`;
  }

  // ----- Formular -----

  openForm(id = null) {
    const group = id ? this.own.find((g) => g.id === id) : null;
    if (!group && this.own.length >= this.max) return;
    this.form = { id: group?.id || null, name: group?.name || "", members: [...(group?.members || [])], error: "", saving: false };
    this.renderForm(true);
    const dlg = this.formDlg;
    if (!dlg) return;
    if (!dlg.open) {
      if (typeof dlg.showModal === "function") dlg.showModal();
      else dlg.setAttribute("open", "");
    }
    this.host._blurOnTouch();
    if (!group) dlg.querySelector('[data-rg="f-name"]')?.focus();
    // Die wählbaren Dienste frisch holen: ein Handy kann dazugekommen sein
    this.load();
  }

  closeForm() {
    this.form = null;
    const dlg = this.formDlg;
    if (dlg?.open) {
      if (typeof dlg.close === "function") dlg.close();
      else dlg.removeAttribute("open");
    }
  }

  problems(f = this.form) {
    if (!serviceName(f.name)) return "rgErr_name_required";
    if (f.name.trim().length > this.nameMax) return "rgErr_name_required";
    if (f.members.length > this.maxMembers) return "rgErr_too_many";
    return "";
  }

  // Auswahl und gewählte Mitglieder im offenen Formular nachführen (frisch geladene Dienste), ohne das Namensfeld oder eine offene Auswahl anzufassen
  refreshMembers() {
    const body = this.formDlg?.querySelector("[data-rg-fbody]");
    if (!this.form || !body) return;
    const select = body.querySelector('[data-rg="f-add"]');
    if (select && select !== this.host.shadowRoot.activeElement) select.innerHTML = this.membersHtml().options;
    const pills = body.querySelector(".rg-chosen");
    if (pills) pills.innerHTML = this.membersHtml().pills;
  }

  membersHtml() {
    const { escape, mdi } = this.h;
    const f = this.form;
    const chosen = new Set(f.members);
    // Nur der lesbare Name (wie in den Marken); die Kennung steht im Tooltip und nur dann in Klammern, wenn zwei Dienste denselben Namen ergäben
    const names = new Map();
    for (const c of this.candidates) names.set(memberLabel(c), (names.get(memberLabel(c)) || 0) + 1);
    const options = `<option value="">${escape(this.t("rgMemberAdd"))}</option>${this.candidates.filter((c) => !chosen.has(c)).map((c) => `<option value="${escape(c)}" title="${escape(c)}">${escape(names.get(memberLabel(c)) > 1 ? `${memberLabel(c)} (${c})` : memberLabel(c))}</option>`).join("")}`;
    const pills = f.members.map((m) => `<span class="rg-pill x${this.candidates.includes(m) ? "" : " miss"}" title="${escape(this.candidates.includes(m) ? m : this.t("rgMissing", m))}">${escape(memberLabel(m))}<button type="button" class="rg-x" data-rg="rm" data-m="${escape(m)}" aria-label="${escape(this.t("rgRemoveMember", memberLabel(m)))}">${mdi("close", 12)}</button></span>`).join("");
    return { options, pills };
  }

  renderForm(force = false) {
    const dlg = this.formDlg;
    const f = this.form;
    if (!dlg || !f) return;
    const { escape, mdi } = this.h;
    const edit = Boolean(f.id);
    const slug = serviceName(f.name);
    const { options, pills } = this.membersHtml();
    const blocked = Boolean(this.problems(f)) || f.saving;
    const state = `<div class="rg-chap"><i></i>${escape(this.t("rgChapName"))}</div>
        <input class="rg-field" type="text" data-rg="f-name" maxlength="${this.nameMax * 2}" value="${escape(f.name)}"${edit ? " readonly" : ""} placeholder="${escape(this.t("rgNamePh"))}" autocomplete="off" aria-label="${escape(this.t("rgChapName"))}">
        <div class="rg-prev" data-rg-prev>${this.previewHtml(slug, edit)}</div>
        <div class="rg-chap"><i></i>${escape(this.t("rgChapMembers"))} <span class="rg-t2">${escape(this.t("rgMemberCount", f.members.length, this.maxMembers))}</span></div>
        <label class="rg-sel"><select data-rg="f-add" aria-label="${escape(this.t("rgMemberAdd"))}"${f.members.length >= this.maxMembers ? " disabled" : ""}>${options}</select>${mdi("chevronDown", 18)}</label>
        <div class="rg-pills rg-chosen">${pills}</div>
        <p class="rg-hint">${escape(this.t("rgMemberHint"))}</p>
        <div class="opt-error" role="alert" data-rg-err>${escape(f.error)}</div>`;
    const body = dlg.querySelector("[data-rg-fbody]");
    if (!force && body) {
      const nameEl = body.querySelector('[data-rg="f-name"]');
      if (nameEl && this.host.shadowRoot.activeElement === nameEl) {
        // Es wird getippt: nur Vorschau, Fehler und Knopf nachführen, das Namensfeld behält Fokus und Schreibmarke
        const prev = body.querySelector("[data-rg-prev]");
        if (prev) prev.innerHTML = this.previewHtml(slug, edit);
        const err = body.querySelector("[data-rg-err]");
        if (err) err.textContent = f.error;
      } else {
        body.innerHTML = state;
      }
      const save = dlg.querySelector('[data-rg="save"]');
      if (save) save.disabled = blocked;
      return;
    }
    dlg.innerHTML = `<div class="dlg-head"><span class="dlg-avatar app app-groups">${mdi("accountMultiple", 28)}</span>
        <div class="dlg-title"><h2>${escape(this.t(edit ? "rgFormEdit" : "rgFormAdd"))}</h2></div>
        <button type="button" class="dlg-close" data-rg="f-close" title="${escape(this.t("close"))}" aria-label="${escape(this.t("close"))}">${mdi("close", 18)}</button></div>
      <div class="dlg-body" data-rg-fbody>${state}</div>
      <div class="dlg-actions"><button type="button" class="dlg-btn" data-rg="f-close">${mdi("close", 18)}${escape(this.t("rgCancel"))}</button>
        <button type="button" class="dlg-btn primary" data-rg="save"${blocked ? " disabled" : ""}>${mdi("check", 18)}${escape(this.t("rgSave"))}</button></div>`;
  }

  // Vorschau des Dienstnamens (HTML, der Name ist schon maskiert)
  previewHtml(slug, edit) {
    const { escape } = this.h;
    const first = slug ? this.t("rgPreview", `<span class="rg-code">${escape(`notify.${slug}`)}</span>`) : escape(this.t("rgPreviewNone"));
    return `${first} ${escape(this.t(edit ? "rgNameFixed" : "rgNameFixedHint"))}`;
  }

  errorText(err) {
    const known = err?.code ? this.t(`rgErr_${err.code}`) : "";
    return known || this.h.errText(err);
  }

  async save() {
    const f = this.form;
    if (!f || f.saving || this.problems(f)) return;
    f.saving = true;
    f.error = "";
    this.renderForm();
    try {
      const res = f.id
        ? await this.host._hass.callWS({ type: "device_panel/recipient_group_update", group_id: f.id, members: f.members })
        : await this.host._hass.callWS({ type: "device_panel/recipient_group_add", name: f.name.trim(), members: f.members });
      this._apply(res);
      // Inzwischen kann ein anderes Formular offen sein
      if (this.form === f) this.closeForm();
      this._changed();
      this.host._refreshSettingsTargets?.();
    } catch (err) {
      f.saving = false;
      f.error = this.errorText(err);
      // Formular inzwischen zu (oder ein anderes offen): der Fehler darf nicht untergehen
      if (this.form === f) this.renderForm();
      else this.host._toast(`${f.name.trim()}: ${f.error}`);
    }
  }

  remove(id) {
    const group = this.own.find((g) => g.id === id);
    if (!group) return;
    this.host._askConfirm({ title: "rgDeleteTitle", note: "rgDeleteText", no: "rgCancel", yes: "rgRemove", noIcon: "close", yesIcon: "trash", args: [group.name, group.service] }, async () => {
      try {
        this._apply(await this.host._hass.callWS({ type: "device_panel/recipient_group_remove", group_id: id }));
      } catch (err) {
        this.host._toast(this.t("rgError", this.errorText(err)));
      }
      this._changed();
      this.host._refreshSettingsTargets?.();
    });
  }

  // ----- Ereignisse -----

  bind(listDlg, formDlg) {
    const outside = (dlg, ev, close) => {
      if (ev.target !== dlg) return false;
      const r = dlg.getBoundingClientRect();
      if (ev.clientY < r.top || ev.clientY > r.bottom || ev.clientX < r.left || ev.clientX > r.right) close();
      return true;
    };
    listDlg.addEventListener("click", (ev) => {
      if (outside(listDlg, ev, () => this.closeList())) return;
      const el = ev.target.closest("[data-rg]");
      if (el && !el.disabled) this.onClick(el);
    });
    listDlg.addEventListener("input", (ev) => this.onInput(ev.target));
    formDlg.addEventListener("click", (ev) => {
      if (outside(formDlg, ev, () => this.closeForm())) return;
      const el = ev.target.closest("[data-rg]");
      if (el && !el.disabled) this.onClick(el);
    });
    formDlg.addEventListener("input", (ev) => this.onInput(ev.target));
    formDlg.addEventListener("change", (ev) => this.onInput(ev.target));
    formDlg.addEventListener("close", () => {
      this.form = null;
    });
  }

  onClick(el) {
    const act = el.dataset.rg;
    if (act === "close") this.closeList();
    else if (act === "add") this.openForm();
    else if (act === "edit") this.openForm(el.dataset.id);
    else if (act === "delete") this.remove(el.dataset.id);
    else if (act === "filter") {
      this.filter = el.dataset.v || "all";
      this.renderList();
    } else if (act === "f-close") this.closeForm();
    else if (act === "save") this.save();
    else if (act === "rm" && this.form) {
      this.form.members = this.form.members.filter((m) => m !== el.dataset.m);
      this.form.error = "";
      this.renderForm(true);
    } else return false;
    return true;
  }

  onInput(el) {
    const act = el?.dataset?.rg;
    if (act === "search") {
      this.q = el.value;
      this.renderList();
    } else if (act === "f-name" && this.form) {
      this.form.name = el.value;
      this.form.error = "";
      this.renderForm();
    } else if (act === "f-add" && this.form && el.value) {
      if (!this.form.members.includes(el.value)) this.form.members.push(el.value);
      this.form.error = "";
      this.renderForm(true);
    }
  }
}
