const $ = (selector) => document.querySelector(selector);
let data;
let semester = "upper";
const semesterData = {};
function mathText(node, value) {
  const parts = String(value).split(/(\[\[frac:[^:\]]+:[^\]]+\]\])/g);
  for (const part of parts) {
    const match = part.match(/^\[\[frac:([^:]+):([^\]]+)\]\]$/);
    if (!match) { node.append(document.createTextNode(part)); continue; }
    const fraction = el("span", "fraction");
    fraction.setAttribute("aria-label", `${match[2]}分之${match[1]}`);
    fraction.append(el("span", "numerator", match[1]), el("span", "denominator", match[2]));
    node.append(fraction);
  }
  return node;
}
let gradeId = "p2";
let query = "";
let week = "";
let expanded = false;
const labels = { objectives: "教學目標", content: "教學內容與練習", resources: "教學資源", worksheets: "輔助工作紙", notes: "備註與價值教育", learningUnit: "學習單位", strand: "範疇" };

function el(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}
function grade() { return data.grades.find((item) => item.id === gradeId); }
function unitName(row) { return row.unit || "跨單元與延伸"; }
function lessonParts(text) {
  const match = text.match(/^第(\d+)課\s*(.*)$/s);
  return match ? { number: `LESSON ${match[1].padStart(2, "0")}`, title: match[2].replace(/\s+/g, " ") } : { number: "LESSON", title: text.replace(/\s+/g, " ") };
}
function detail(label, value, wide = false) {
  if (!value) return null;
  const box = el("div", `detail-group${wide ? " wide" : ""}`);
  box.append(el("p", "detail-label", label), mathText(el("p", "detail-text"), value));
  return box;
}
function lessonCard(row) {
  const card = el("details", "lesson-card");
  card.open = expanded;
  const top = el("summary");
  const { number, title } = lessonParts(row.lesson);
  top.append(el("span", "lesson-id", number), el("span", "lesson-title", title));
  top.append(el("span", "lesson-meta", `${row.week ? `第 ${row.week.trim()} 週 · ` : ""}${row.dateLabel || "日期未列"} · ${row.periods || "—"} 節`), el("span", "chevron"));
  const body = el("div", "lesson-body");
  const grid = el("div", "detail-grid");
  for (const [key, wide] of [["objectives", true], ["content", true], ["resources", false], ["worksheets", false], ["notes", true], ["learningUnit", false], ["strand", false]]) {
    const part = detail(labels[key], row[key], wide);
    if (part) grid.append(part);
  }
  body.append(grid, el("p", "source-location", `來源：${row.sourceLocation}${row.duplicates.length ? `；相同內容另見 ${row.duplicates.join("、")}` : ""}`));
  card.append(top, body);
  return card;
}
function noteCard(row) {
  const box = el("details", "note-card");
  const title = row.unit === "主題學習週" ? "主題學習週" : "單元補充／日程備註";
  box.append(el("summary", "", `${title}${row.week ? ` · 第 ${row.week.trim()} 週` : ""}${row.dateLabel ? ` · ${row.dateLabel}` : ""}`));
  const body = el("div", "note-body");
  const values = [["strand", "範疇"], ["learningUnit", "學習單位"], ["objectives", "教學目標"], ["periods", "節數"], ["content", "教學內容"], ["resources", "資源"], ["worksheets", "工作紙"], ["notes", "備註"]];
  for (const [key, label] of values) if (row[key]) body.append(el("p", "", `${label}：${row[key]}`));
  body.append(el("small", "source-location", `來源：${row.sourceLocation}`));
  box.append(body);
  return box;
}
function groupsFor(rows) {
  const groups = [];
  for (const row of rows) {
    const name = unitName(row);
    let group = groups.find((part) => part.name === name);
    if (!group) { group = { name, rows: [] }; groups.push(group); }
    group.rows.push(row);
  }
  return groups;
}
function normalizeSearch(value) { return value.toLocaleLowerCase("zh-Hant-HK").replace(/\s+/g, ""); }
function visibleRows() {
  return grade().rows.filter((row) => (!week || row.week.trim() === week) && (!query || normalizeSearch(Object.values(row).filter((x) => typeof x === "string").join(" ")).includes(normalizeSearch(query))));
}
function renderWeeks() {
  const select = $("#week");
  select.replaceChildren(el("option", "", "全部週次"));
  select.firstChild.value = "";
  const weeks = [...new Set(grade().rows.map((row) => row.week.trim()).filter((x) => /^\d+$/.test(x)))].sort((a, b) => Number(a) - Number(b));
  for (const n of weeks) { const option = el("option", "", `第 ${n} 週`); option.value = n; select.append(option); }
  if (weeks.includes(week)) select.value = week; else { week = ""; select.value = ""; }
}
function render() {
  const g = grade();
  $("#draft-notice").hidden = semester !== "lower";
  $("#semester-label").textContent = semester === "upper" ? "上學期" : "下學期・修訂草稿";
  const url = new URL(location.href); url.searchParams.set("semester", semester); url.searchParams.set("grade", gradeId); history.replaceState(null, "", url);
  const rows = visibleRows();
  const groups = groupsFor(rows);
  const nav = $("#unit-nav");
  const results = $("#results");
  nav.replaceChildren(); results.replaceChildren();
  $("#unit-count").textContent = String(groups.length).padStart(2, "0");
  $("#result-count").textContent = `顯示 ${rows.length} 列`;
  const lessonCount = rows.filter((row) => row.kind === "lesson").length;
  const noteCount = rows.length - lessonCount;
  const summary = $("#summary"); summary.replaceChildren();
  for (const [number, label] of [[groups.length, "單元／章節"], [lessonCount, "課次"], [noteCount, "補充列"]]) {
    const stat = el("div", "stat"); stat.append(el("strong", "", String(number).padStart(2, "0")), document.createTextNode(label)); summary.append(stat);
  }
  groups.forEach((group, index) => {
    const id = `unit-${index + 1}`;
    const section = el("section", "unit-section"); section.id = id;
    const head = el("div", "unit-head");
    head.append(el("span", "unit-number", String(index + 1).padStart(2, "0")), el("h3", "", group.name.replace(/\n/g, " ")), el("small", "", `${group.rows.filter((row) => row.kind === "lesson").length} 課`));
    section.append(head);
    group.rows.forEach((row) => section.append(row.kind === "lesson" ? lessonCard(row) : noteCard(row)));
    results.append(section);
    const button = el("button", "nav-item", group.name.replace(/\n/g, " "));
    button.type = "button"; button.addEventListener("click", () => section.scrollIntoView({ behavior: "smooth", block: "start" })); nav.append(button);
  });
  if (!rows.length) results.append(el("div", "empty", "找不到相關內容，請試試其他關鍵字或週次。"));
  $("#source-label").textContent = `資料來源：${g.source} · 2026–27 ${semester === "upper" ? "上學期" : "下學期（修訂草稿）"}`;
  renderReferences(g);
  $("#expand-all").textContent = expanded ? "收起全部" : "展開全部";
}
function renderReferences(g) {
  const list = $("#reference-list"); list.replaceChildren();
  g.references.forEach((ref, index) => {
    const details = el("details");
    details.append(el("summary", "", `${ref.title} · ${ref.sourceLocation}`));
    const content = el("div", "reference-content");
    ref.items.forEach(([key, value]) => { const line = el("div", "reference-item"); line.append(el("b", "", key), document.createTextNode(value)); content.append(line); });
    details.append(content); list.append(details);
  });
}
async function start() {
  try {
    const response = await fetch("data.json");
    if (!response.ok) throw new Error(`HTTP ${response.status}`);
    data = await response.json();
    semesterData.upper = data;
    const lowerResponse = await fetch("data-lower.json");
    if (!lowerResponse.ok) throw new Error(`HTTP ${lowerResponse.status}`);
    semesterData.lower = await lowerResponse.json();
    document.querySelectorAll('input[name="semester"]').forEach((radio) => radio.addEventListener("change", () => {
      semester = radio.value; data = semesterData[semester]; week = ""; query = ""; $("#search").value = ""; renderWeeks(); render();
    }));
    document.querySelectorAll('input[name="grade"]').forEach((radio) => radio.addEventListener("change", () => { gradeId = radio.value; week = ""; renderWeeks(); render(); }));
    $("#search").addEventListener("input", (event) => { query = event.target.value; render(); });
    $("#week").addEventListener("change", (event) => { week = event.target.value; render(); });
    $("#expand-all").addEventListener("click", () => { expanded = !expanded; document.querySelectorAll(".lesson-card").forEach((card) => { card.open = expanded; }); $("#expand-all").textContent = expanded ? "收起全部" : "展開全部"; });
    const params = new URLSearchParams(location.search);
    if (params.get("semester") === "lower") { semester = "lower"; data = semesterData.lower; document.querySelector('input[name="semester"][value="lower"]').checked = true; }
    if (params.get("grade") === "p6") { gradeId = "p6"; document.querySelector('input[value="p6"]').checked = true; }
    renderWeeks(); render();
  } catch (error) {
    $("#results").replaceChildren(el("div", "empty", "進度資料暫時無法載入，請稍後再試。"));
    console.error("Failed to load teaching progress", error);
  }
}
start();
