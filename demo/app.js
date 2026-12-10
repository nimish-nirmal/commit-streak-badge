import { demoStats, todayInTimezone, validateUsername } from "../src/js/streak.js";
import { renderCard, renderError } from "../src/js/svg.js";
import { COLOR_KEYS } from "../src/js/themes.js";

const HOSTED_BASE = "https://nimish-nirmal.github.io/commit-streak-badge/cards";
const CHECKBOX_IDS = [
  "hide_border",
  "hide_total_contributions",
  "hide_current_streak",
  "hide_longest_streak",
  "disable_animations",
  "short_numbers",
];

const controls = document.getElementById("controls");
const preview = document.getElementById("preview");
const usernameInput = document.getElementById("username");
const themeSelect = document.getElementById("theme");
const modeSelect = document.getElementById("mode");
const excludeDaysInput = document.getElementById("exclude_days");
const dateFormatInput = document.getElementById("date_format");
const timezoneInput = document.getElementById("timezone");
const backgroundInput = document.getElementById("background");
const cardWidthInput = document.getElementById("card_width");
const cardHeightInput = document.getElementById("card_height");
const snippetMd = document.getElementById("snippet-md");
const snippetHtml = document.getElementById("snippet-html");
const copyButton = document.getElementById("copy-btn");
const colorContainer = document.getElementById("color-overrides");

const colorInputs = new Map();
let themeData = null;

function buildColorInputs() {
  for (const key of COLOR_KEYS) {
    if (key === "background") continue; // dedicated input above
    const field = document.createElement("div");
    field.className = "field";
    const label = document.createElement("label");
    label.htmlFor = `color-${key}`;
    label.textContent = key;
    const input = document.createElement("input");
    input.type = "text";
    input.id = `color-${key}`;
    input.name = key;
    input.placeholder = "FF0000 or color name";
    input.autocomplete = "off";
    input.spellcheck = false;
    field.append(label, input);
    colorContainer.appendChild(field);
    colorInputs.set(key, input);
  }
}

function cleanColor(value) {
  return String(value || "").trim().replace(/#/g, "");
}

function sanitizedUser() {
  const cleaned = usernameInput.value.trim().replace(/[^A-Za-z0-9-]/g, "").slice(0, 39);
  return validateUsername(cleaned) ? cleaned : "username";
}

function collectParams() {
  const params = {};
  if (themeSelect.value) params.theme = themeSelect.value;
  if (modeSelect.value && modeSelect.value !== "daily") params.mode = modeSelect.value;
  const excludeDays = excludeDaysInput.value.trim();
  if (excludeDays) params.exclude_days = excludeDays;
  const dateFormat = dateFormatInput.value.trim();
  if (dateFormat) params.date_format = dateFormat;
  const timezone = timezoneInput.value.trim();
  if (timezone) params.timezone = timezone;
  const background = cleanColor(backgroundInput.value);
  if (background) params.background = background;
  for (const [key, input] of colorInputs) {
    const value = cleanColor(input.value);
    if (value) params[key] = value;
  }
  for (const id of CHECKBOX_IDS) {
    const el = document.getElementById(id);
    if (el && el.checked) params[id] = "true";
  }
  if (cardWidthInput.value.trim() !== "") params.card_width = cardWidthInput.value.trim();
  if (cardHeightInput.value.trim() !== "") params.card_height = cardHeightInput.value.trim();
  return params;
}

function updateSnippet(params) {
  const user = sanitizedUser();
  const snippetParams = { ...params };
  if (snippetParams.theme === "default") delete snippetParams.theme;
  const query = new URLSearchParams(snippetParams).toString();
  const cardUrl = `${HOSTED_BASE}/${user}.svg${query ? `?${query}` : ""}`;
  snippetMd.textContent = `[![GitHub Streak](${cardUrl})](https://github.com/${user})`;
  snippetHtml.textContent = `<img src="${cardUrl}" alt="GitHub Streak">`;
}

function update() {
  const params = collectParams();
  updateSnippet(params);
  if (!themeData) return;

  const allHidden =
    params.hide_total_contributions === "true" &&
    params.hide_current_streak === "true" &&
    params.hide_longest_streak === "true";
  if (allHidden) {
    preview.innerHTML = renderError("At least one section must be visible.", params, themeData);
    return;
  }

  try {
    const mode = modeSelect.value === "weekly" ? "weekly" : "daily";
    const today = todayInTimezone(timezoneInput.value.trim(), new Date());
    const stats = demoStats(today, { mode, excludeDays: excludeDaysInput.value.trim() });
    preview.innerHTML = renderCard(stats, params, themeData, Number(today.slice(0, 4)));
  } catch (err) {
    const message = err instanceof RangeError ? "Invalid timezone." : "Unable to render preview.";
    preview.innerHTML = renderError(message, params, themeData);
  }
}

function populateThemes(data) {
  const names = Object.keys(data.themes || {});
  const rest = names.filter((name) => name !== "default").sort();
  const ordered = names.includes("default") ? ["default", ...rest] : rest;
  themeSelect.textContent = "";
  for (const name of ordered) {
    const option = document.createElement("option");
    option.value = name;
    option.textContent = name;
    themeSelect.appendChild(option);
  }
  if (ordered.includes("default")) themeSelect.value = "default";
}

async function loadThemes() {
  try {
    const response = await fetch("../src/themes.json");
    if (!response.ok) throw new Error(`HTTP ${response.status}`);
    themeData = await response.json();
    populateThemes(themeData);
    update();
  } catch {
    themeData = null;
    preview.textContent = "";
    const notice = document.createElement("p");
    notice.className = "notice";
    notice.setAttribute("role", "alert");
    notice.textContent =
      "Could not load ../src/themes.json. Serve this demo over http(s) (for example python3 -m http.server) instead of opening it as a file.";
    preview.appendChild(notice);
  }
}

async function copySnippet() {
  const text = snippetMd.textContent;
  try {
    await navigator.clipboard.writeText(text);
  } catch {
    const textarea = document.createElement("textarea");
    textarea.value = text;
    textarea.setAttribute("readonly", "");
    textarea.style.position = "absolute";
    textarea.style.left = "-9999px";
    document.body.appendChild(textarea);
    textarea.select();
    try {
      document.execCommand("copy");
    } catch {
      // clipboard unavailable; snippet remains visible for manual copy
    }
    textarea.remove();
  }
  copyButton.textContent = "Copied!";
  setTimeout(() => {
    copyButton.textContent = "Copy markdown";
  }, 2000);
}

buildColorInputs();
controls.addEventListener("input", update);
controls.addEventListener("change", update);
copyButton.addEventListener("click", copySnippet);
updateSnippet(collectParams());
loadThemes();
