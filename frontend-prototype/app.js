"use strict";
const $ = id => document.getElementById(id);
const groups = ["Left", "Centre", "Right"];
const languagePicker = $("language");
const content = $("content");
let page = "brief";
let topic = "All";
let openStory = null;
let translated = false;
let saved;
try {
  const stored = JSON.parse(localStorage.getItem("margin-demo-saved") || "[]");
  saved = new Set(Array.isArray(stored) ? stored.filter(id => stories.some(s => s.id === id)) : []);
} catch { saved = new Set(); }

const languages = [...new Set(Object.values(outlets).map(o => o[1]))].sort();
for (const name of languages) languagePicker.add(new Option(name, name));

// All HTML below is built from the bundled editorial fixtures. Search input is only used for matching.
function counts(story) {
  return groups.map(group => story.reports.filter(([id]) => outlets[id][3] === group).length);
}
function coverage(story, full = false) {
  const numbers = counts(story);
  const label = groups.map((g,i) => g + " " + numbers[i]).join(", ");
  const pieces = numbers.map((n,i) => n ? '<span class="' + groups[i].toLowerCase() + '" style="flex:' + n + '"></span>' : "").join("");
  const bar = '<span role="img" aria-label="Sample outlet counts: ' + label + '" class="' + (full ? "bar" : "minibar") + '">' + pieces + '</span>';
  if (!full) return bar;
  return bar + '<div class="legend">' + groups.map((g,i) => '<span><i class="' + g.toLowerCase() + '"></i>' + g + ' · ' + numbers[i] + '</span>').join("") + '</div>';
}
function filteredStories() {
  return stories.filter(s => !languagePicker.value || s.reports.some(([id]) => outlets[id][1] === languagePicker.value));
}
function saveButton(story) {
  const pressed = saved.has(story.id);
  return '<button class="save" data-save="' + story.id + '" aria-pressed="' + pressed + '" aria-label="' + (pressed ? "Unsave " : "Save ") + story.title + '"><span class="book" aria-hidden="true"></span></button>';
}
function card(s) {
  return `<article class="card"><button class="cardimage" data-story="${s.id}" aria-label="Read ${s.title}"><img src="${s.image}" alt="${s.alt}" loading="lazy"></button>${saveButton(s)}<p class="kicker">${s.topic} · ${s.region}</p><h3><button class="titlelink" data-story="${s.id}">${s.title}</button></h3><div class="cardmeta">${coverage(s)} ${s.reports.length} sources · ${s.time}</div></article>`;
}
function hero(s) {
  const langs = new Set(s.reports.map(([id]) => outlets[id][1])).size;
  return `<button class="hero" data-story="${s.id}"><img src="${s.image}" alt="${s.alt}"><span class="herotag">Lead story</span><div class="herocopy"><p class="kicker">${s.topic} &nbsp;/&nbsp; ${s.region}</p><h2>${s.title}</h2><div class="herometa">${coverage(s)}<span>${s.reports.length} sources</span><span>·</span><span>${langs} languages</span></div></div></button>`;
}
function gaps(list) { return list.filter(s => counts(s).some(n => n === 0)); }
function rail(list) {
  const items = gaps(list).slice(0,2).map(s => {
    const numbers = counts(s), top = Math.max(...numbers);
    const label = groups[numbers.indexOf(top)];
    return `<button class="railitem" data-story="${s.id}"><p class="kicker">${s.region}</p><h3>${s.title}</h3><div class="railmix">${coverage(s)}<span>${Math.round(top / s.reports.length * 100)}% ${label.toLowerCase()} coverage</span></div></button>`;
  }).join("");
  return `<aside class="rail"><div class="railtop"><h2>Coverage gaps</h2><span class="radar" aria-hidden="true"></span></div><p class="railintro">Where the sample outlets differ in what they cover.</p>${items || '<p class="empty">No gaps in this language selection.</p>'}<button class="textbutton" data-page="gaps">Explore coverage gaps</button></aside>`;
}
function empty(message) { return '<p class="empty">' + message + ' <button class="textbutton" data-reset>Show the full briefing</button></p>'; }
function grid(list, message) {
  return list.length ? '<div class="cards">' + list.map(card).join("") + '</div>' : empty(message);
}
function render() {
  const list = filteredStories();
  $("savecount").textContent = saved.size ? " (" + saved.size + ")" : "";
  document.querySelectorAll("nav [data-page]").forEach(b => {
    if (page === b.dataset.page) b.setAttribute("aria-current","page"); else b.removeAttribute("aria-current");
  });
  const titles = {brief:"The Daily <em>Briefing</em>",gaps:"Coverage <em>Gaps</em>",saved:"Saved <em>Stories</em>"};
  $("pagetitle").innerHTML = titles[page];
  if (page === "saved") { content.innerHTML = grid(list.filter(s => saved.has(s.id)), "No saved stories in this selection. Use the bookmark on a story to keep it here."); return; }
  if (page === "gaps") { content.innerHTML = '<p class="summary">Stories with at least one unrepresented political leaning among the sample outlets.</p>' + grid(gaps(list), "No coverage gaps in this selection."); return; }
  if (!list.length) { content.innerHTML = empty("No stories match this language."); return; }
  const rest = list.slice(1);
  const topics = ["All", ...new Set(rest.map(s => s.topic))];
  const chips = topics.map(t => `<button class="chip" data-topic="${t}" aria-pressed="${t === topic}">${t}</button>`).join("");
  content.innerHTML = '<div class="leadgrid">' + hero(list[0]) + rail(list) + '</div>' + (rest.length ? '<section class="latest"><div class="sectionhead"><h2>Latest stories</h2><div class="chips" aria-label="Latest story topics">' + chips + '</div></div>' + grid(rest.filter(s => topic === "All" || s.topic === topic),"No recent stories for this topic.") + '</section>' : "");
}
function toggleSave(id) {
  if (saved.has(id)) saved.delete(id); else saved.add(id);
  try { localStorage.setItem("margin-demo-saved", JSON.stringify([...saved])); } catch { /* Saving remains available for this tab. */ }
  $("announce").textContent = saved.has(id) ? "Story saved" : "Story removed from saved stories";
  render();
  if ($("story-dialog").open) { drawStory(); $("detail").querySelector("[data-save]").focus(); }
  else (content.querySelector('[data-save="' + id + '"]') || document.querySelector('nav [aria-current]')).focus();
}
function drawStory() {
  const s = openStory;
  const rows = s.reports.map(([id, headline, translation]) => {
    const [outlet, lang, code, leaning] = outlets[id];
    return `<article class="report"><strong>${outlet}</strong><span class="meta">${lang} · ${leaning}</span><p lang="${translated && translation ? "en" : code}">${translated && translation ? translation : headline}</p></article>`;
  }).join("");
  $("detail").innerHTML = `<div class="dialoghead"><span class="kicker">${s.topic} / ${s.region}</span><button class="cross" data-close aria-label="Close story">×</button></div><h2 class="detailtitle" id="detail-title">${s.title}</h2><p class="summary">${s.summary}</p><div class="detailactions"><h3>Coverage by outlet · ${s.reports.length}</h3>${saveButton(s)}</div>${coverage(s,true)}<div class="smallhead"><h3>Compare headlines</h3><button class="switch" id="translate" aria-pressed="${translated}">${translated ? "Show original headlines" : "Read headlines in English"}</button></div><div class="reports">${rows}</div><p class="detailnote meta">Fictional reporting and political ratings. Images are illustrative.</p>`;
}
function showStory(id) {
  openStory = stories.find(s => s.id === id);
  if (!openStory) return;
  if ($("search-dialog").open) $("search-dialog").close();
  translated = false; drawStory(); $("story-dialog").showModal(); $("story-dialog").scrollTop = 0;
}
function searchText(s) {
  return [s.title,s.summary,s.region,s.place,s.topic,...s.reports.flatMap(([id,...headlines]) => [...outlets[id],...headlines])].join(" ").normalize("NFC").toLowerCase();
}
function results() {
  const terms = $("query").value.trim().normalize("NFC").toLowerCase().split(/\s+/u).filter(Boolean);
  const matches = stories.filter(s => terms.every(t => searchText(s).includes(t)));
  $("results").innerHTML = matches.length ? matches.map(s => `<button class="result" data-story="${s.id}"><span class="kicker">${s.region}</span><strong>${s.title}</strong><span class="meta">${s.reports.length} sample sources</span></button>`).join("") : '<p class="empty">No matches in this sample edition. Try a city, topic or headline.</p>';
}
function showSearch() { $("query").value = ""; results(); $("search-dialog").showModal(); $("query").focus(); }
document.addEventListener("click", e => {
  const b = e.target.closest("button");
  if (!b) return;
  if (b.hasAttribute("data-close")) { b.closest("dialog").close(); return; }
  if (b.dataset.story) { showStory(b.dataset.story); return; }
  if (b.dataset.save) { toggleSave(b.dataset.save); return; }
  if (b.dataset.page || b.hasAttribute("data-reset")) {
    page = b.dataset.page || "brief"; topic = "All";
    if (b.hasAttribute("data-reset")) languagePicker.value = "";
    render(); window.scrollTo(0,0); return;
  }
  if (b.dataset.topic) { topic = b.dataset.topic; render(); content.querySelector('[data-topic="' + topic + '"]').focus(); return; }
  if (b.id === "search-open") showSearch();
  if (b.id === "about") $("about-dialog").showModal();
  if (b.id === "translate") { translated = !translated; drawStory(); $("translate").focus(); }
});
for (const modal of document.querySelectorAll("dialog")) modal.addEventListener("click", e => {
  if (e.target !== modal) return;
  const rect = modal.getBoundingClientRect();
  if (e.clientX < rect.left || e.clientX > rect.right || e.clientY < rect.top || e.clientY > rect.bottom) modal.close();
});
languagePicker.addEventListener("change", () => { topic = "All"; render(); });
$("query").addEventListener("input", results);
document.addEventListener("keydown", e => {
  if (e.key === "/" && !e.ctrlKey && !e.metaKey && !document.querySelector("dialog[open]") && !["SELECT","INPUT","TEXTAREA"].includes(document.activeElement.tagName)) {
    e.preventDefault(); showSearch();
  }
});
render();
