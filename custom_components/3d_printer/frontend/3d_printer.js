/*
 * 3D Printer frontend: colours tiles and opens a dialog for 3d_printer.* entities.
 * Served and loaded by the 3d_printer integration itself; no dashboard resource needed.
 * Plain web components, no build step.
 */
(() => {
  if (window.__printer3dFrontendLoaded) return;
  window.__printer3dFrontendLoaded = true;

  const VERSION = "0.1.1";
  const F = { PAUSE: 1, RESUME: 2, STOP: 4 };
  const ACTIVE = ["preparing", "printing", "paused", "attention"];

  // ------------------------------------------------------------------ i18n
  const STRINGS = {
    en: {
      close: "Close", history: "History", settings: "Settings", image: "Model", camera: "Camera",
      open_camera: "Open the camera", no_camera: "The camera gives no picture right now.",
      pause: "Pause", resume: "Resume", stop: "Stop", stop_sure: "Tap again to stop",
      remaining: "Remaining", ready_at: "Ready at", layer: "Layer", layers: "Layers", weight: "Weight", length: "Filament",
      temperatures: "Temperatures", nozzle: "Nozzle", left_nozzle: "Left nozzle", right_nozzle: "Right nozzle",
      bed: "Bed", chamber: "Chamber", target: "target", filament: "Filament", empty: "Empty", in_use: "In use",
      drying: "Drying", left: "left", light: "Light", speed: "Speed", door: "Door", open: "Open", closed: "Closed",
      started: "Started", nozzle_kind: "Nozzle type", total_time: "Total print time", details: "Details",
      entities: "Linked entities", min: "min", h: "h", slot: "Slot {n}",
    },
    nl: {
      close: "Sluiten", history: "Geschiedenis", settings: "Instellingen", image: "Model", camera: "Camera",
      open_camera: "Camera openen", no_camera: "De camera geeft nu geen beeld.",
      pause: "Pauzeren", resume: "Hervatten", stop: "Stoppen", stop_sure: "Tik nogmaals om te stoppen",
      remaining: "Resterend", ready_at: "Klaar om", layer: "Laag", layers: "Lagen", weight: "Gewicht", length: "Filament",
      temperatures: "Temperaturen", nozzle: "Nozzle", left_nozzle: "Linkernozzle", right_nozzle: "Rechternozzle",
      bed: "Bed", chamber: "Kamer", target: "doel", filament: "Filament", empty: "Leeg", in_use: "In gebruik",
      drying: "Drogen", left: "nog", light: "Licht", speed: "Snelheid", door: "Deur", open: "Open", closed: "Dicht",
      started: "Gestart", nozzle_kind: "Nozzletype", total_time: "Totale printtijd", details: "Details",
      entities: "Gekoppelde entiteiten", min: "min", h: "u", slot: "Vak {n}",
    },
  };
  const lang = (hass) => (hass?.locale?.language || hass?.language || "en").split("-")[0];
  const locale = (hass) => hass?.locale?.language || "en";
  const t = (hass, key, vars = {}) => {
    const s = (STRINGS[lang(hass)] || STRINGS.en)[key] ?? STRINGS.en[key] ?? key;
    return s.replace(/\{(\w+)\}/g, (_, k) => vars[k] ?? "");
  };

  // ----------------------------------------------------------------- icons (MDI, Apache-2.0)
  const MDI = {
    play: "M8,5.14V19.14L19,12.14L8,5.14Z",
    pause: "M14,19H18V5H14M6,19H10V5H6V19Z",
    stop: "M18,18H6V6H18V18Z",
    close: "M19,6.41L17.59,5L12,10.59L6.41,5L5,6.41L10.59,12L5,17.59L6.41,19L12,13.41L17.59,19L19,17.59L13.41,12L19,6.41Z",
    cog: "M12,8A4,4 0 0,1 16,12A4,4 0 0,1 12,16A4,4 0 0,1 8,12A4,4 0 0,1 12,8M12,10A2,2 0 0,0 10,12A2,2 0 0,0 12,14A2,2 0 0,0 14,12A2,2 0 0,0 12,10M10,22C9.75,22 9.54,21.82 9.5,21.58L9.13,18.93C8.5,18.68 7.96,18.34 7.44,17.94L4.95,18.95C4.73,19.03 4.46,18.95 4.34,18.73L2.34,15.27C2.21,15.05 2.27,14.78 2.46,14.63L4.57,12.97L4.5,12L4.57,11L2.46,9.37C2.27,9.22 2.21,8.95 2.34,8.73L4.34,5.27C4.46,5.05 4.73,4.96 4.95,5.05L7.44,6.05C7.96,5.66 8.5,5.32 9.13,5.07L9.5,2.42C9.54,2.18 9.75,2 10,2H14C14.25,2 14.46,2.18 14.5,2.42L14.87,5.07C15.5,5.32 16.04,5.66 16.56,6.05L19.05,5.05C19.27,4.96 19.54,5.05 19.66,5.27L21.66,8.73C21.79,8.95 21.73,9.22 21.54,9.37L19.43,11L19.5,12L19.43,13L21.54,14.63C21.73,14.78 21.79,15.05 21.66,15.27L19.66,18.73C19.54,18.95 19.27,19.04 19.05,18.95L16.56,17.95C16.04,18.34 15.5,18.68 14.87,18.93L14.5,21.58C14.46,21.82 14.25,22 14,22H10M11.25,4L10.88,6.61C9.68,6.86 8.62,7.5 7.85,8.39L5.44,7.35L4.69,8.65L6.8,10.2C6.4,11.37 6.4,12.64 6.8,13.8L4.68,15.36L5.43,16.66L7.86,15.62C8.63,16.5 9.68,17.14 10.87,17.38L11.24,20H12.76L13.13,17.39C14.32,17.14 15.37,16.5 16.14,15.62L18.57,16.66L19.32,15.36L17.2,13.81C17.6,12.64 17.6,11.37 17.2,10.2L19.31,8.65L18.56,7.35L16.15,8.39C15.38,7.5 14.32,6.86 13.12,6.62L12.75,4H11.25Z",
    history: "M9 17H7V10H9V17M13 17H11V7H13V17M17 17H15V13H17V17M19 19H5V5H19V19.1M19 3H5C3.9 3 3 3.9 3 5V19C3 20.1 3.9 21 5 21H19C20.1 21 21 20.1 21 19V5C21 3.9 20.1 3 19 3Z",
    alert: "M13 14H11V9H13M13 18H11V16H13M1 21H23L12 2L1 21Z",
    chevron: "M7.41,8.58L12,13.17L16.59,8.58L18,10L12,16L6,10L7.41,8.58Z",
    water: "M12,3.25C12,3.25 6,10 6,14C6,17.32 8.69,20 12,20A6,6 0 0,0 18,14C18,10 12,3.25 12,3.25M14.47,9.97L15.53,11.03L9.53,17.03L8.47,15.97M9.75,10A1.25,1.25 0 0,1 11,11.25A1.25,1.25 0 0,1 9.75,12.5A1.25,1.25 0 0,1 8.5,11.25A1.25,1.25 0 0,1 9.75,10M14.25,14.5A1.25,1.25 0 0,1 15.5,15.75A1.25,1.25 0 0,1 14.25,17A1.25,1.25 0 0,1 13,15.75A1.25,1.25 0 0,1 14.25,14.5Z",
  };
  const icon = (name, size = 24) =>
    `<svg viewBox="0 0 24 24" width="${size}" height="${size}" aria-hidden="true"><path fill="currentColor" d="${MDI[name]}"/></svg>`;

  // ---------------------------------------------------------------- helpers
  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
  const rootEl = () => document.querySelector("home-assistant");
  const getHass = () => rootEl()?.hass;
  const has = (s, f) => ((s?.attributes?.supported_features || 0) & f) !== 0;
  const isActive = (s) => ACTIVE.includes(s?.state);
  const usable = (s) => s && !["unavailable", "unknown", ""].includes(s.state);

  const stateLabel = (hass, s) => {
    try { if (hass.formatEntityState) return hass.formatEntityState(s); } catch (_) { /* older HA */ }
    return s.state.replace(/_/g, " ").replace(/^./, (c) => c.toUpperCase());
  };

  const entityName = (hass, printer, entityId) => {
    let name = hass.states[entityId]?.attributes?.friendly_name || entityId;
    const prefix = printer.attributes.friendly_name;
    if (prefix && name.startsWith(prefix + " ")) name = name.slice(prefix.length + 1);
    return name.replace(/^./, (c) => c.toUpperCase());
  };

  const areaName = (hass, entityId) => {
    const entity = hass.entities?.[entityId];
    const area = entity?.area_id || hass.devices?.[entity?.device_id]?.area_id;
    return hass.areas?.[area]?.name || "";
  };

  const RELATIVE_UNITS = [["day", 86400], ["hour", 3600], ["minute", 60], ["second", 1]];
  const fmtAgo = (hass, iso) => {
    const seconds = Math.max(0, Math.round((Date.now() - new Date(iso)) / 1000));
    const [unitName, size] = RELATIVE_UNITS.find(([, n]) => seconds >= n) || RELATIVE_UNITS[3];
    return new Intl.RelativeTimeFormat(locale(hass), { numeric: "auto" }).format(-Math.floor(seconds / size), unitName);
  };

  const remainingSeconds = (s) => {
    const finish = s.attributes.finish_time;
    return finish ? Math.max(0, Math.round((new Date(finish) - Date.now()) / 1000)) : null;
  };

  const fmtDuration = (hass, seconds) => {
    if (seconds == null) return "";
    const m = Math.round(seconds / 60);
    if (m < 60) return `${m} ${t(hass, "min")}`;
    return `${Math.floor(m / 60)}:${String(m % 60).padStart(2, "0")} ${t(hass, "h")}`;
  };

  // The time, with the day in front when that isn't today: prints run overnight.
  const fmtMoment = (hass, iso) => {
    const date = new Date(iso);
    const h12 = { "12": true, "24": false }[hass?.locale?.time_format];
    const time = date.toLocaleTimeString(locale(hass), { hour: "2-digit", minute: "2-digit", ...(h12 === undefined ? {} : { hour12: h12 }) });
    if (date.toDateString() === new Date().toDateString()) return time;
    const near = Math.abs(date - Date.now()) < 6 * 86400000;
    return `${date.toLocaleDateString(locale(hass), near ? { weekday: "short" } : { day: "numeric", month: "short" })} ${time}`;
  };

  const degrees = (s, value) => `${Math.round(value)} ${s.attributes.temperature_unit || "°C"}`;

  const notify = (message) =>
    rootEl()?.dispatchEvent(new CustomEvent("hass-notification", { detail: { message }, bubbles: true, composed: true }));

  // The theme's primary colour, or --printer-3d-color if a theme sets it. A tile's own `color:` wins.
  const accent = () => "var(--printer-3d-color, var(--primary-color))";
  const trouble = (s) => {
    if (["error", "failed"].includes(s.state)) return "var(--error-color)";
    if (s.state === "attention" || (isActive(s) && s.attributes.active_alerts?.length)) return "var(--warning-color)";
    return "";
  };

  // Filament colours arrive as #RRGGBBAA. Only let real colours into a style.
  const COLOUR = /^#(?:[0-9a-f]{3,4}|[0-9a-f]{6}|[0-9a-f]{8})$/i;
  const spoolFill = (colours) => {
    const list = (colours || []).filter((c) => COLOUR.test(c));
    if (!list.length) return "var(--disabled-color, #bdbdbd)";
    if (list.length === 1) return list[0];
    const step = 360 / list.length;
    return `conic-gradient(${list.map((c, i) => `${c} ${i * step}deg ${(i + 1) * step}deg`).join(", ")})`;
  };

  // ================================================================== dialog
  const DIALOG_CSS = `
    :host { position: fixed; inset: 0; z-index: 200; display: flex; align-items: center; justify-content: center;
            font-family: var(--ha-font-family-body, var(--paper-font-body1_-_font-family, Roboto, sans-serif));
            -webkit-tap-highlight-color: transparent; }
    button { font: inherit; color: inherit; cursor: pointer; border: none; }
    button:focus-visible { outline: 2px solid var(--p-color); outline-offset: 2px; }
    .scrim { position: absolute; inset: 0; background: var(--mdc-dialog-scrim-color, rgba(0,0,0,.32));
             animation: fade .2s ease-out; transition: opacity .2s; }
    .dlg { position: relative; display: flex; flex-direction: column; width: min(480px, calc(100vw - 32px));
           max-height: calc(100vh - 48px); overflow: hidden;
           background: var(--ha-dialog-surface-background, var(--card-background-color, var(--ha-card-background, #fff)));
           color: var(--primary-text-color); border-radius: var(--ha-dialog-border-radius, 28px);
           box-shadow: 0 8px 32px rgba(0,0,0,.28); animation: pop .2s ease-out; transition: transform .2s, opacity .2s; }
    .handle { display: none; position: absolute; inset: 0 0 auto; height: 16px; justify-content: center; align-items: center; cursor: grab; touch-action: none; }
    .handle span { width: 40px; height: 4px; border-radius: 2px; background: var(--divider-color, rgba(128,128,128,.4)); }
    .content { overflow-y: auto; overscroll-behavior: contain; -webkit-overflow-scrolling: touch; }
    :host(.closing) .scrim { opacity: 0; }
    :host(.closing) .dlg { opacity: 0; transform: scale(.97); }
    /* The same bar as Home Assistant's own more-info: close, area and name, actions. */
    header { display: flex; align-items: center; min-height: 68px; padding: 0 8px; flex: none; }
    header .tt { flex: 1; min-width: 0; min-height: 48px; padding: 10px 4px; display: flex; flex-direction: column; justify-content: center; }
    header h2, header p { margin: 0; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
    header h2 { font-size: 20px; line-height: 24px; font-weight: 500; }
    header p { font-size: 14px; line-height: 20px; color: var(--secondary-text-color); }
    .hb { background: none; width: 48px; height: 48px; padding: 0; border-radius: 50%; display: flex; align-items: center; justify-content: center; flex: none; }
    .hb:hover { background: color-mix(in srgb, var(--primary-text-color) 8%, transparent); }
    .body { padding: 24px; display: flex; flex-direction: column; gap: 24px; }
    .state { text-align: center; }
    .state p { margin: 0; }
    .state .st { font-size: 36px; line-height: 1.2; font-weight: 400; }
    .state .ch { font-size: 16px; line-height: 1.6; font-weight: 500; padding: 4px 0 0; }
    section, h3, .rows { margin: 0; }
    h3 { margin-bottom: 8px; font-size: 14px; font-weight: 500; color: var(--secondary-text-color); }
    .muted { color: var(--secondary-text-color); }
    /* Picture of the model, or the camera. */
    .media { position: relative; border-radius: 16px; overflow: hidden; height: 220px;
             background: color-mix(in srgb, var(--primary-text-color) 6%, transparent); }
    .media img { width: 100%; height: 100%; object-fit: contain; display: block; }
    .media.cam { cursor: pointer; background: #000; height: auto; aspect-ratio: 16 / 9; }
    .media .msg { position: absolute; inset: 0; display: flex; align-items: center; justify-content: center; padding: 16px; text-align: center; font-size: 14px; color: #fff; }
    .tabs { position: absolute; left: 8px; bottom: 8px; display: flex; padding: 2px; border-radius: 18px; background: rgba(0,0,0,.55); }
    .tabs button { height: 32px; padding: 0 14px; border-radius: 16px; background: none; color: #fff; font-size: 13px; font-weight: 500; }
    .tabs button[aria-pressed=true] { background: #fff; color: #111; }
    .job .name { font-size: 16px; font-weight: 500; overflow-wrap: anywhere; }
    .job .top { display: flex; justify-content: space-between; gap: 12px; align-items: baseline; }
    .bar { height: 8px; border-radius: 4px; overflow: hidden; margin: 10px 0 14px; background: color-mix(in srgb, var(--p-color) 20%, transparent); }
    .bar i { display: block; height: 100%; border-radius: 4px; background: var(--p-color); transition: width .6s; }
    .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(90px, 1fr)); gap: 8px; }
    .cell { padding: 10px 12px; border-radius: 12px; background: color-mix(in srgb, var(--primary-text-color) 5%, transparent); min-width: 0; }
    .cell small { display: block; font-size: 12px; line-height: 16px; color: var(--secondary-text-color); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
    .cell b { display: block; font-size: 16px; line-height: 22px; font-weight: 500; white-space: nowrap; }
    button.cell { text-align: left; }
    button.cell:hover { background: color-mix(in srgb, var(--primary-text-color) 9%, transparent); }
    .alert { display: flex; gap: 10px; align-items: center; padding: 10px 12px; border-radius: 12px; font-size: 14px;
             background: color-mix(in srgb, var(--warning-color, #ffa600) 16%, transparent); }
    .alert svg { color: var(--warning-color, #ffa600); flex: none; }
    .actions { display: flex; gap: 8px; }
    .btn { flex: 1; display: inline-flex; align-items: center; justify-content: center; gap: 6px; height: 48px; padding: 0 12px;
           border-radius: 12px; font-size: 15px; font-weight: 500; background: color-mix(in srgb, var(--p-color) 18%, transparent); }
    .btn:hover { background: color-mix(in srgb, var(--p-color) 28%, transparent); }
    .btn.primary { background: var(--p-color); color: var(--text-primary-color, #fff); }
    .btn.sure { background: var(--error-color, #db4437); color: #fff; }
    .btn.busy { opacity: .6; pointer-events: none; }
    /* Filament */
    .unit + .unit { margin-top: 12px; }
    .unit .uh { display: flex; justify-content: space-between; gap: 12px; font-size: 14px; margin-bottom: 8px; }
    .unit .uh span:last-child { display: inline-flex; align-items: center; gap: 4px; color: var(--secondary-text-color); white-space: nowrap; }
    .slots { display: grid; grid-template-columns: repeat(4, 1fr); gap: 8px; }
    .slot { display: flex; flex-direction: column; align-items: center; gap: 6px; padding: 12px 4px 10px; border-radius: 12px; min-width: 0;
            border: 2px solid transparent; background: color-mix(in srgb, var(--primary-text-color) 5%, transparent); }
    .slot:hover { background: color-mix(in srgb, var(--primary-text-color) 9%, transparent); }
    .slot.on { border-color: var(--p-color); }
    .spool { position: relative; width: 40px; height: 40px; border-radius: 50%; box-shadow: inset 0 0 0 1px color-mix(in srgb, var(--primary-text-color) 30%, transparent); }
    .spool::after { content: ""; position: absolute; inset: 13px; border-radius: 50%;
                    background: var(--ha-dialog-surface-background, var(--card-background-color, #fff));
                    box-shadow: 0 0 0 1px color-mix(in srgb, var(--primary-text-color) 30%, transparent); }
    .spool.none { background: none; box-shadow: none; border: 2px dashed var(--divider-color, #999); box-sizing: border-box; }
    .spool.none::after { display: none; }
    .slot .ty { font-size: 14px; line-height: 18px; font-weight: 500; max-width: 100%; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
    .slot .rm { font-size: 12px; line-height: 14px; color: var(--secondary-text-color); }
    .slot.none .ty { font-weight: 400; color: var(--secondary-text-color); }
    .slot.wide { flex-direction: row; width: 100%; gap: 12px; padding: 8px 12px; box-sizing: border-box; text-align: left; }
    .slot.wide .spool { width: 28px; height: 28px; flex: none; } .slot.wide .spool::after { inset: 9px; }
    .slot.wide .nm { flex: 1; font-size: 14px; }
    /* Rows */
    .rows { display: flex; flex-direction: column; }
    .r { display: flex; align-items: center; justify-content: space-between; gap: 12px; min-height: 48px; width: 100%; padding: 0;
         background: none; border-bottom: 1px solid var(--divider-color, rgba(0,0,0,.12)); font-size: 15px; text-align: left; }
    .r:last-child { border-bottom: none; }
    .r .val { color: var(--secondary-text-color); text-align: right; }
    .r select { font: inherit; font-size: 14px; height: 36px; padding: 0 8px; border: none; border-radius: 10px; color: var(--primary-text-color);
                background: color-mix(in srgb, var(--p-color) 18%, transparent); }
    .r select option { color: initial; }
    .sw { position: relative; width: 44px; height: 24px; border-radius: 12px; background: var(--switch-unchecked-track-color, #9e9e9e); flex: none; transition: background .15s; }
    .sw::after { content: ""; position: absolute; top: 3px; left: 3px; width: 18px; height: 18px; border-radius: 50%; background: #fff; transition: left .15s; box-shadow: 0 1px 2px rgba(0,0,0,.3); }
    .sw.on { background: var(--p-color); } .sw.on::after { left: 23px; }
    details summary { cursor: pointer; font-size: 14px; color: var(--secondary-text-color); list-style: none; display: flex; align-items: center; gap: 4px; }
    details summary::-webkit-details-marker { display: none; }
    details summary svg { transition: transform .15s; } details[open] summary svg { transform: rotate(180deg); }
    .link { background: none; color: var(--primary-color); padding: 0; font-size: 14px; text-align: left; }
    /* Phones: a sheet from the bottom, like Home Assistant's own more-info. */
    @media (max-width: 600px), (max-height: 500px) {
      :host { align-items: flex-end; }
      .dlg { width: 100%; max-height: calc(100% - 48px - env(safe-area-inset-top, 0px));
             border-radius: 28px 28px 0 0; padding-bottom: env(safe-area-inset-bottom, 0px);
             animation: up .28s cubic-bezier(.2,.8,.2,1); box-shadow: 0 -4px 24px rgba(0,0,0,.2); }
      .handle { display: flex; }
      header { padding: 0 4px; touch-action: none; }
      .body { padding: 16px; }
      .grid.four { grid-template-columns: 1fr 1fr; }
      :host(.closing) .dlg { opacity: 1; transform: translateY(100%); transition: transform .22s ease-in; }
    }
    @media (prefers-reduced-motion: reduce) { .scrim, .dlg { animation: none; transition: none; } }
    @keyframes fade { from { opacity: 0 } }
    @keyframes pop { from { opacity: 0; transform: scale(.96) } }
    @keyframes up { from { transform: translateY(100%) } }
  `;

  let bypass = null;
  const openRealMoreInfo = (entityId, view) => {
    bypass = entityId;
    rootEl()?.dispatchEvent(new CustomEvent("hass-more-info", { detail: { entityId, ...(view ? { view } : {}) }, bubbles: true, composed: true }));
    setTimeout(() => { bypass = null; }, 0);
  };

  const EXPECT = {
    pause: (s) => s.state === "paused",
    resume: (s) => s.state === "printing" || s.state === "preparing",
    stop: (s) => !isActive(s),
  };
  const PENDING_MS = 30000;
  const SURE_MS = 4000;
  const CAMERA_MS = 2000;

  class PrinterDialog extends HTMLElement {
    constructor() {
      super();
      this.attachShadow({ mode: "open" });
      this._sig = "";
      this._view = "image";
      this._pending = null;  // { action, until }: a button was pressed, the printer hasn't followed yet
      this._sure = 0;        // until when a second tap on stop counts
      this._values = {};     // entity → { value, until }: what a switch or select was just set to
      this._onKey = (e) => { if (e.key === "Escape") this.close(); };
      this._onPop = () => this.close({ fromHistory: true });
    }

    open(entityId, colour) {
      this.entityId = entityId;
      document.body.appendChild(this);
      this.shadowRoot.innerHTML = `<style>${DIALOG_CSS}</style>
        <div class="scrim"></div>
        <div class="dlg" style="--p-color:${colour || accent()}" role="dialog" aria-modal="true" aria-labelledby="title">
          <div class="handle"><span></span></div>
          <header></header>
          <div class="content"></div>
        </div>`;
      this._header = this.shadowRoot.querySelector("header");
      this._content = this.shadowRoot.querySelector(".content");
      this.shadowRoot.querySelector(".scrim").addEventListener("click", () => this.close());
      this._setupSwipe();
      document.addEventListener("keydown", this._onKey);
      // The back button / back gesture closes the dialog, like Home Assistant's own.
      try { history.pushState({ printer3dDialog: entityId }, ""); window.addEventListener("popstate", this._onPop); } catch (_) { /* ignore */ }
      this._timer = setInterval(() => this._refresh(), 1000);
      this._refresh(true);
    }

    close({ fromHistory = false, keepHistory = false } = {}) {
      if (this._closing) return;
      this._closing = true;
      clearInterval(this._timer);
      document.removeEventListener("keydown", this._onKey);
      window.removeEventListener("popstate", this._onPop);
      if (!fromHistory) {
        try {
          if (history.state?.printer3dDialog) {
            if (keepHistory) history.replaceState(null, ""); else history.back();
          }
        } catch (_) { /* ignore */ }
      }
      this.classList.add("closing");
      setTimeout(() => this.remove(), 220);
    }

    _setupSwipe() {
      const dlg = this.shadowRoot.querySelector(".dlg");
      let startY = null, lastY = 0, lastT = 0, v = 0;
      const down = (e) => {
        if (e.target.closest?.("button")) return;
        if (!matchMedia("(max-width: 600px), (max-height: 500px)").matches) return;
        startY = lastY = e.clientY; lastT = e.timeStamp; v = 0;
        dlg.style.transition = "none";
        e.currentTarget.setPointerCapture?.(e.pointerId);
      };
      const move = (e) => {
        if (startY === null) return;
        v = (e.clientY - lastY) / Math.max(1, e.timeStamp - lastT);
        lastY = e.clientY; lastT = e.timeStamp;
        dlg.style.transform = `translateY(${Math.max(0, e.clientY - startY)}px)`;
      };
      const up = (e) => {
        if (startY === null) return;
        const dy = Math.max(0, e.clientY - startY);
        startY = null;
        dlg.style.transition = "";
        dlg.style.transform = "";
        if (dy > 120 || (dy > 30 && v > 0.6)) this.close();
      };
      for (const zone of [this.shadowRoot.querySelector(".handle"), this._header]) {
        zone.addEventListener("pointerdown", down);
        zone.addEventListener("pointermove", move);
        zone.addEventListener("pointerup", up);
        zone.addEventListener("pointercancel", up);
      }
    }

    // ------------------------------------------------------------------ render
    _entity(hass, s, role) {
      const o = hass.states[s.attributes.entities?.[role]];
      return usable(o) ? o : null;
    }
    _value(hass, id) {
      const set = this._values[id];
      if (set && (Date.now() > set.until || hass.states[id]?.state === set.value)) delete this._values[id];
      return this._values[id]?.value ?? hass.states[id]?.state;
    }

    _refresh(force = false) {
      if (this._closing) return;
      const hass = getHass();
      const s = hass?.states[this.entityId];
      if (!s) { this.close(); return; }
      if (this._pending && (Date.now() > this._pending.until || EXPECT[this._pending.action](s))) this._pending = null;
      if (Date.now() > this._sure) this._sure = 0;
      const a = s.attributes;
      const others = [...Object.values(a.entities || {}), ...(a.alerts || [])].map((id) => hass.states[id]?.last_updated);
      const sig = JSON.stringify([s.last_updated, others, this._pending, this._sure, this._values, this._view, lang(hass)]);
      // Don't pull an open list away from under the user's fingers.
      if (!force && (sig === this._sig || this.shadowRoot.activeElement?.matches?.("select"))) { this._tick(hass, s); return; }
      this._sig = sig;
      this._header.innerHTML = this._renderHeader(hass, s);
      const scroll = this._content.scrollTop;
      this._content.innerHTML = this._renderBody(hass, s);
      this._placeMedia(hass, s);
      this._content.scrollTop = scroll;
      this._bind(hass, s);
      this._tick(hass, s);
    }

    _tick(hass, s) {
      const live = (key, text) => {
        const el = this.shadowRoot.querySelector(`[data-live=${key}]`);
        if (el) el.textContent = text;
      };
      live("remaining", fmtDuration(hass, remainingSeconds(s)));
      live("changed", fmtAgo(hass, s.last_changed));
      if (this._view === "camera") this._nextFrame(hass, s);
    }

    _renderHeader(hass, s) {
      const area = areaName(hass, s.entity_id);
      const button = (action, ic) =>
        `<button class="hb" data-${action} title="${esc(t(hass, action))}" aria-label="${esc(t(hass, action))}">${icon(ic)}</button>`;
      return `${button("close", "close")}
        <div class="tt">${area ? `<p>${esc(area)}</p>` : ""}<h2 id="title">${esc(s.attributes.friendly_name || s.entity_id)}</h2></div>
        ${hass.config?.components?.includes("history") ? button("history", "history") : ""}
        ${hass.user?.is_admin === false ? "" : button("settings", "cog")}`;
    }

    _renderBody(hass, s) {
      return `<div class="body">
        ${this._state(hass, s)}
        ${(s.attributes.alert_messages || []).map((text) => `<div class="alert" role="alert">${icon("alert", 20)}<span>${esc(text)}</span></div>`).join("")}
        <div data-media></div>
        ${this._job(hass, s)}
        ${this._actions(hass, s)}
        ${this._temperatures(hass, s)}
        ${this._filament(hass, s)}
        ${this._controls(hass, s)}
        ${this._details(hass, s)}
        ${this._entities(hass, s)}
      </div>`;
    }

    _state(hass, s) {
      const stage = this._entity(hass, s, "stage");
      const label = stateLabel(hass, s);
      const what = isActive(s) && stage && !["idle", "printing", s.state].includes(stage.state) ? stateLabel(hass, stage) : "";
      return `<div class="state"><p class="st">${esc(label)}</p>${what && what !== label
        ? `<p class="ch">${esc(what)}</p>`
        : `<p class="ch" data-live="changed"></p>`}</div>`;
    }

    // -------------------------------------------------------------------- media
    // The picture survives a refresh of the dialog, so it doesn't flicker.
    _placeMedia(hass, s) {
      const image = this._entity(hass, s, "image")?.attributes.entity_picture;
      const camera = this._entity(hass, s, "camera")?.attributes.entity_picture;
      const place = this.shadowRoot.querySelector("[data-media]");
      if (!image && !camera) { place.remove(); this._media = null; return; }
      if (this._view === "camera" && !camera) this._view = "image";
      if (this._view === "image" && !image) this._view = "camera";
      const both = !!(image && camera);
      const key = JSON.stringify([this._view, both, this._view === "image" ? image : "", lang(hass)]);
      if (this._media?.key !== key) {
        const el = document.createElement("div");
        el.className = `media ${this._view === "camera" ? "cam" : ""}`;
        el.innerHTML = `<img alt="${esc(t(hass, this._view))}">
          ${both ? `<div class="tabs">${["image", "camera"].map((v) =>
            `<button data-view="${v}" aria-pressed="${v === this._view}">${esc(t(hass, v))}</button>`).join("")}</div>` : ""}`;
        const img = el.querySelector("img");
        if (this._view === "image") {
          img.addEventListener("error", () => { img.style.visibility = "hidden"; });
          img.src = hass.hassUrl ? hass.hassUrl(image) : image;
        } else {
          img.style.visibility = "hidden";
          el.title = t(hass, "open_camera");
          el.addEventListener("click", () => this._leaveTo(getHass().states[this.entityId]?.attributes.entities?.camera));
        }
        el.querySelectorAll("[data-view]").forEach((b) => b.addEventListener("click", (e) => {
          e.stopPropagation();
          this._view = b.dataset.view;
          this._refresh(true);
        }));
        this._media = { key, el, img };
        this._frame = { busy: false, at: 0 };
      }
      place.replaceWith(this._media.el);
    }

    // Stills instead of a stream: works for every camera, and only while it is on screen.
    _nextFrame(hass, s) {
      const frame = this._frame;
      const media = this._media;
      const picture = this._entity(hass, s, "camera")?.attributes.entity_picture;
      if (!media || !picture || document.hidden || frame.busy || Date.now() - frame.at < CAMERA_MS) return;
      frame.busy = true;
      const url = `${picture}${picture.includes("?") ? "&" : "?"}t=${Date.now()}`;
      const next = new Image();
      const done = (ok) => {
        frame.busy = false;
        frame.at = Date.now();
        media.el.querySelector(".msg")?.remove();
        if (ok) {
          media.img.src = next.src;
          media.img.style.visibility = "";
        } else if (media.img.style.visibility) {
          media.el.insertAdjacentHTML("beforeend", `<div class="msg">${esc(t(hass, "no_camera"))}</div>`);
        }
      };
      next.onload = () => done(true);
      next.onerror = () => done(false);
      next.src = hass.hassUrl ? hass.hassUrl(url) : url;
    }

    // ---------------------------------------------------------------- the print
    _job(hass, s) {
      const a = s.attributes;
      const active = isActive(s);
      const cells = [];
      const cell = (label, value, live) => cells.push(`<div class="cell"><small>${esc(label)}</small><b${live ? ` data-live="${live}"` : ""}>${esc(value)}</b></div>`);
      if (active && a.finish_time) {
        cell(t(hass, "remaining"), fmtDuration(hass, remainingSeconds(s)), "remaining");
        cell(t(hass, "ready_at"), fmtMoment(hass, a.finish_time));
      }
      const counting = active && a.current_layer != null;
      if (a.total_layers) cell(t(hass, counting ? "layer" : "layers"), counting ? `${a.current_layer} / ${a.total_layers}` : a.total_layers);
      const weight = this._entity(hass, s, "weight");
      if (weight && Number(weight.state) > 0) cell(t(hass, "weight"), stateLabel(hass, weight));
      const length = this._entity(hass, s, "length");
      if (!weight && length && Number(length.state) > 0) cell(t(hass, "length"), stateLabel(hass, length));
      const pct = active ? a.progress : null;
      if (!a.job_name && pct == null && !cells.length) return "";
      return `<section class="job"><div class="top"><span class="name">${esc(a.job_name || "")}</span>${pct != null ? `<b>${esc(pct)}%</b>` : ""}</div>
        ${pct != null ? `<div class="bar" role="progressbar" aria-valuenow="${esc(pct)}" aria-valuemin="0" aria-valuemax="100"><i style="width:${Math.min(100, Math.max(0, Number(pct) || 0))}%"></i></div>` : `<div style="height:8px"></div>`}
        <div class="grid ${cells.length === 4 ? "four" : ""}">${cells.join("")}</div></section>`;
    }

    _actions(hass, s) {
      const b = [];
      if (["printing", "preparing"].includes(s.state) && has(s, F.PAUSE)) b.push(["pause", "pause", ""]);
      if (["paused", "attention"].includes(s.state) && has(s, F.RESUME)) b.push(["resume", "play", "primary"]);
      if (isActive(s) && has(s, F.STOP)) b.push(["stop", "stop", this._sure ? "sure" : ""]);
      if (!b.length) return "";
      return `<div class="actions">${b.map(([svc, ic, cls]) =>
        `<button class="btn ${cls} ${this._pending ? "busy" : ""}" data-svc="${svc}">${icon(ic, 20)}<span>${esc(t(hass, svc === "stop" && this._sure ? "stop_sure" : svc))}</span></button>`).join("")}</div>`;
    }

    _temperatures(hass, s) {
      const a = s.attributes;
      const two = a.left_nozzle_temperature != null || a.right_nozzle_temperature != null;
      const parts = [...(two ? ["left_nozzle", "right_nozzle"] : ["nozzle"]), "bed", "chamber"].filter((p) => a[`${p}_temperature`] != null);
      if (!parts.length) return "";
      return `<section><h3>${esc(t(hass, "temperatures"))}</h3><div class="grid">${parts.map((p) => {
        const target = a[`${p}_target_temperature`];
        return `<button class="cell" data-more="${esc(a.entities?.[`${p}_temperature`])}"><small>${esc(t(hass, p))}</small>
          <b>${esc(degrees(s, a[`${p}_temperature`]))}</b>${target > 0 ? `<small>${esc(t(hass, "target"))} ${esc(degrees(s, target))}</small>` : ""}</button>`;
      }).join("")}</div></section>`;
    }

    _filament(hass, s) {
      const units = s.attributes.filament_units || [];
      if (!units.length) return "";
      const spool = (slot) => (slot.empty ? `<span class="spool none"></span>` : `<span class="spool" style="background:${esc(spoolFill(slot.colors))}"></span>`);
      const kind = (slot) => esc(slot.empty ? t(hass, "empty") : slot.type || slot.name);
      const title = (slot) => esc(`${t(hass, "slot", { n: slot.slot })}: ${slot.empty ? t(hass, "empty") : slot.name}${slot.active ? ` (${t(hass, "in_use")})` : ""}`);
      const cls = (slot) => `slot ${slot.active ? "on" : ""} ${slot.empty ? "none" : ""}`;
      return `<section><h3>${esc(t(hass, "filament"))}</h3>${units.map((unit) => {
        if (unit.external) {
          return unit.slots.map((slot) => `<div class="unit"><button class="${cls(slot)} wide" data-more="${esc(slot.entity_id)}">
            ${spool(slot)}<span class="nm">${esc(unit.name)}</span><span class="ty">${kind(slot)}</span></button></div>`).join("");
        }
        const air = [];
        if (unit.drying) air.push(`${t(hass, "drying")}${unit.drying_remaining ? ` · ${t(hass, "left")} ${fmtDuration(hass, unit.drying_remaining)}` : ""}`);
        if (unit.temperature != null) air.push(degrees(s, unit.temperature));
        const humidity = unit.humidity != null ? `${icon("water", 16)}${Math.round(unit.humidity)}%` : "";
        return `<div class="unit"><div class="uh"><span>${esc(unit.name)}</span><span>${esc(air.join(" · "))}${humidity && air.length ? " · " : ""}${humidity}</span></div>
          <div class="slots">${unit.slots.map((slot) => `<button class="${cls(slot)}" data-more="${esc(slot.entity_id)}" title="${title(slot)}" aria-label="${title(slot)}">
            ${spool(slot)}<span class="ty">${kind(slot)}</span>${slot.remaining != null ? `<span class="rm">${esc(slot.remaining)}%</span>` : ""}</button>`).join("")}</div></div>`;
      }).join("")}</section>`;
    }

    // -------------------------------------------------------- light, speed, details
    _controls(hass, s) {
      const rows = [];
      const light = this._entity(hass, s, "light");
      if (light) {
        const on = this._value(hass, light.entity_id) === "on";
        rows.push(`<button class="r" role="switch" aria-checked="${on}" data-toggle="${esc(light.entity_id)}"><span>${esc(t(hass, "light"))}</span><span class="sw ${on ? "on" : ""}"></span></button>`);
      }
      const speed = this._entity(hass, s, "speed");
      if (speed?.entity_id.startsWith("select.")) {
        const value = this._value(hass, speed.entity_id);
        const label = (x) => (hass.formatEntityState ? hass.formatEntityState(speed, x) : x);
        rows.push(`<label class="r"><span>${esc(t(hass, "speed"))}</span><select data-select="${esc(speed.entity_id)}">${(speed.attributes.options || []).map((x) =>
          `<option value="${esc(x)}" ${x === value ? "selected" : ""}>${esc(label(x))}</option>`).join("")}</select></label>`);
      }
      return rows.length ? `<div class="rows">${rows.join("")}</div>` : "";
    }

    _details(hass, s) {
      const a = s.attributes;
      const rows = [];
      const add = (label, role) => {
        const o = this._entity(hass, s, role);
        if (o) rows.push([label, stateLabel(hass, o)]);
      };
      if (a.start_time && isActive(s)) rows.push([t(hass, "started"), fmtMoment(hass, a.start_time)]);
      if (!a.entities?.speed?.startsWith("select.")) add(t(hass, "speed"), "speed");
      if (a.door) rows.push([t(hass, "door"), t(hass, a.door)]);
      const nozzle = ["nozzle_size", "nozzle_type"].map((role) => this._entity(hass, s, role)).filter(Boolean).map((o) => stateLabel(hass, o));
      if (nozzle.length) rows.push([t(hass, "nozzle_kind"), nozzle.join(" · ")]);
      add(t(hass, "total_time"), "total_time");
      if (!rows.length) return "";
      return `<section><h3>${esc(t(hass, "details"))}</h3><div class="rows">${rows.map(([k, v]) =>
        `<div class="r"><span>${esc(k)}</span><span class="val">${esc(v)}</span></div>`).join("")}</div></section>`;
    }

    _entities(hass, s) {
      const a = s.attributes;
      const ids = [...new Set([...Object.values(a.entities || {}), ...(a.alerts || [])])];
      if (!ids.length) return "";
      return `<details ${this._entitiesOpen ? "open" : ""}><summary>${esc(t(hass, "entities"))} (${ids.length}) ${icon("chevron", 18)}</summary><div class="rows">${ids.map((id) =>
        `<div class="r"><button class="link" data-more="${esc(id)}">${esc(entityName(hass, s, id))}</button><span class="val">${esc(hass.states[id] ? stateLabel(hass, hass.states[id]) : "—")}</span></div>`).join("")}</div></details>`;
    }

    // -------------------------------------------------------------------- events
    _leaveTo(entityId, view) {
      if (!entityId) return;
      this.close({ keepHistory: true });
      openRealMoreInfo(entityId, view);
    }

    _bind(hass, s) {
      const on = (sel, type, fn) => this.shadowRoot.querySelectorAll(sel).forEach((el) => el.addEventListener(type, () => fn(el)));
      const id = s.entity_id;
      on("[data-close]", "click", () => this.close());
      on("[data-history]", "click", () => this._leaveTo(id, "history"));
      on("[data-settings]", "click", () => this._leaveTo(id, "settings"));
      on("[data-more]", "click", (el) => this._leaveTo(el.dataset.more));
      on("details", "toggle", (el) => { this._entitiesOpen = el.open; });

      on("[data-svc]", "click", async (el) => {
        const action = el.dataset.svc;
        // A stopped print is lost, so that takes a second tap.
        if (action === "stop" && !this._sure) {
          this._sure = Date.now() + SURE_MS;
          this._refresh(true);
          return;
        }
        this._sure = 0;
        this._pending = { action, until: Date.now() + PENDING_MS };
        this._refresh(true);
        try {
          await hass.callService("3d_printer", action, { entity_id: id });
        } catch (err) {
          this._pending = null;
          this._refresh(true);
          notify(err?.message || String(err));
        }
      });

      const set = async (entityId, value, service, data) => {
        this._values[entityId] = { value, until: Date.now() + PENDING_MS };
        this._refresh(true);
        try {
          await hass.callService(entityId.split(".")[0], service, { entity_id: entityId, ...data });
        } catch (err) {
          delete this._values[entityId];
          this._refresh(true);
          notify(err?.message || String(err));
        }
      };
      on("[data-toggle]", "click", (el) => {
        const entityId = el.dataset.toggle;
        const next = this._value(getHass(), entityId) === "on" ? "off" : "on";
        set(entityId, next, `turn_${next}`);
      });
      on("[data-select]", "change", (el) => {
        el.blur();
        set(el.dataset.select, el.value, "select_option", { option: el.value });
      });
    }
  }
  customElements.define("printer-3d-more-info-dialog", PrinterDialog);

  const openDialog = (entityId, colour) => {
    document.querySelector("printer-3d-more-info-dialog")?.close();
    document.createElement("printer-3d-more-info-dialog").open(entityId, colour);
  };

  const NAMED = ["primary", "accent", "red", "pink", "purple", "deep-purple", "indigo", "blue", "light-blue", "cyan",
    "teal", "green", "light-green", "lime", "yellow", "amber", "orange", "deep-orange", "brown", "light-grey", "grey",
    "dark-grey", "blue-grey", "black", "white", "disabled"];
  const cssColor = (c) => (NAMED.includes(c) ? `var(--${c}-color)` : c);
  // The colour of the tile that was tapped, so the dialog matches it.
  const tileColour = (ev) => {
    const card = ev.composedPath?.().find((el) => el?.localName === "hui-tile-card");
    const c = card?._config?.color;
    return c && c !== "state" && !/["<>;]/.test(c) ? cssColor(c) : undefined;
  };

  // Replace Home Assistant's more-info for 3d_printer.* entities. Settings and
  // other views, and the links in our own dialog, still go to the original.
  window.addEventListener("hass-more-info", (ev) => {
    const entityId = ev.detail?.entityId;
    if (!entityId || !entityId.startsWith("3d_printer.") || ev.detail.view || bypass === entityId) return;
    if (!getHass()?.states[entityId]) return;
    ev.stopImmediatePropagation();
    ev.preventDefault();
    openDialog(entityId, tileColour(ev));
  }, true);

  // Tile cards. Home Assistant treats every state of a domain it doesn't know as
  // active, so colour the tile ourselves: only while there is a print, or trouble.
  // Behind the state come the time it is ready and the progress, and a thin line
  // along the bottom shows the same. If the tile card changes, this quietly does nothing.
  const drawLine = (haCard, pct) => {
    let line = haCard.querySelector(":scope > .printer-3d-line");
    if (pct == null) { line?.remove(); return; }
    if (!line) {
      line = document.createElement("div");
      line.className = "printer-3d-line";
      line.style.cssText = "position:absolute;inset:0;overflow:hidden;pointer-events:none";
      line.innerHTML = `<div style="position:absolute;left:0;bottom:0;height:3px;background:var(--tile-color);transition:width 1s linear"></div>`;
      haCard.append(line);
    }
    // Follow the card's rounded corners. `inherit` doesn't: a slotted element inherits from the slot.
    line.style.borderRadius = getComputedStyle(haCard).borderRadius;
    line.firstElementChild.style.width = `${Math.min(100, Math.max(0, pct))}%`;
  };
  const drawText = (card, haCard, s) => {
    const secondary = haCard.querySelector("ha-tile-info [slot=secondary]");
    if (!secondary) return;
    let extra = secondary.querySelector(":scope > .printer-3d-extra");
    const a = s?.attributes || {};
    const parts = [];
    if (isActive(s) && !card._config.state_content) {
      if (a.finish_time) parts.push(fmtMoment(card.hass, a.finish_time));
      // Half a phone screen has no room for both, and the line shows the progress too.
      if (a.progress != null && !(parts.length && haCard.clientWidth < 230)) parts.push(`${a.progress}%`);
    }
    if (!parts.length) { extra?.remove(); return; }
    if (!extra) {
      extra = document.createElement("span");
      extra.className = "printer-3d-extra";
      secondary.append(extra);
    }
    extra.textContent = ` · ${parts.join(" · ")}`;
  };
  const decorate = (card) => {
    const id = card._config?.entity;
    if (!id || !id.startsWith("3d_printer.")) return;
    const s = card.hass?.states?.[id];
    const haCard = card.shadowRoot?.querySelector("ha-card");
    if (!haCard) return;
    drawLine(haCard, isActive(s) ? s.attributes.progress : null);
    drawText(card, haCard, s);
    if (!s || s.state === "unavailable") return;
    const own = card._config.color && card._config.color !== "state" ? cssColor(card._config.color) : accent();
    haCard.style.setProperty("--tile-color", trouble(s) || (isActive(s) ? own : "var(--state-inactive-color)"));
  };
  customElements.whenDefined("hui-tile-card").then(() => {
    const Tile = customElements.get("hui-tile-card");
    if (!Tile || Tile.prototype.__printer3d) return;
    const original = Tile.prototype.updated;
    Tile.prototype.updated = function (changed) {
      if (original) original.call(this, changed);
      try { decorate(this); } catch (_) { /* never break the tile */ }
    };
    Tile.prototype.__printer3d = true;
  });

  // tap_action: { action: fire-dom-event, printer_3d_dialog: 3d_printer.xyz }
  window.addEventListener("ll-custom", (ev) => {
    const entityId = ev.detail?.printer_3d_dialog;
    if (entityId) openDialog(entityId);
  });

  console.info(`%c 3D PRINTER %c ${VERSION} `, "background:#03a9f4;color:#fff;border-radius:3px 0 0 3px", "background:#555;color:#fff;border-radius:0 3px 3px 0");
})();
