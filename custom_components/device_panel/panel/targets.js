/**
 * Auswahl der Push-Ziele (seit 2.248.1, Wunsch des Nutzers): überall dieselbe Anzeige. Der Vorsatz "notify." fällt weg (er steht in jedem Eintrag und
 * kostet auf dem Handy den Platz; der Wert bleibt notify.<name>, die volle Kennung steht im Tooltip), die Einträge stehen in Blöcken: "Gruppen" (eigene
 * Empfängergruppen zuerst, dann die von Home Assistant), "Dienste", "Entitäten". "Kein Ziel" und ein nicht mehr vorhandenes Ziel stehen ohne Block.
 */

// Anzeige ohne Vorsatz: notify.mobile_app_iphone -> mobile_app_iphone
export const shortTarget = (value) => String(value || "").replace(/^notify\./, "");

// Die Ziele des Servers (options_api.notify_targets) als Zeilen [Wert, Text, Block, Tooltip] in fester Reihenfolge
export function targetRows(list, t) {
  const rows = { none: [], own: [], ha: [], service: [], entity: [], missing: [] };
  for (const x of list || [{ value: "none", kind: "none" }]) {
    const full = x.value;
    if (x.kind === "none") rows.none.push([full, t("notifyNone"), "", ""]);
    else if (x.kind === "missing") rows.missing.push([full, t("notifyMissing", shortTarget(full)), "", full]);
    else if (x.group === "own") rows.own.push([full, shortTarget(full), "tgGroups", full]);
    else if (x.group === "ha") rows.ha.push([full, shortTarget(full), "tgGroups", full]);
    else if (x.kind === "entity") rows.entity.push([full, shortTarget(full), "tgEntities", full]);
    else rows.service.push([full, shortTarget(full), "tgServices", full]);
  }
  return [...rows.none, ...rows.own, ...rows.ha, ...rows.service, ...rows.entity, ...rows.missing].map(([v, text, block, tip]) => [v, text, block ? t(block) : "", tip]);
}

// <option>-Zeilen aus [Wert, Text, Block, Tooltip]; Zeilen mit gleichem Block stehen in einem <optgroup>
export function optionsHtml(rows, selected, escape) {
  let html = "";
  let open = "";
  for (const [value, text, block, tip] of rows) {
    if ((block || "") !== open) {
      if (open) html += "</optgroup>";
      if (block) html += `<optgroup label="${escape(block)}">`;
      open = block || "";
    }
    html += `<option value="${escape(value)}"${tip ? ` title="${escape(tip)}"` : ""}${value === selected ? " selected" : ""}>${escape(text)}</option>`;
  }
  return html + (open ? "</optgroup>" : "");
}
