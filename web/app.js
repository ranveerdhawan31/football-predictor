const $ = id => document.getElementById(id);
const RACES = { title: "Win the league", topFour: "Top four", relegated: "Relegated" };
const RACE_NAMES = { title: "title chance", topFour: "top-four chance", relegated: "relegation chance" };

let data, season;
let chosen = {};       // results the visitor picked: {"Arsenal|Chelsea": "draw"}
let changed = null;    // the replayed season, or null when nothing is picked
let race = "title";    // which chance a phone shows
let openTeam = null;

function el(tag, attributes = {}, ...children) {
  const e = document.createElement(tag);
  for (const [name, value] of Object.entries(attributes)) {
    if (name === "class") e.className = value;
    else if (name.startsWith("on")) e.addEventListener(name.slice(2), value);
    else e.setAttribute(name, value);
  }
  e.append(...children.filter(c => c !== null && c !== undefined));
  return e;
}

// 0.004 -> "<1%", because 0% would say it never happened.
function chance(v) {
  if (v === 0) return "0%";
  if (v < 0.005) return "<1%";
  if (v > 0.995 && v < 1) return ">99%";
  return percent(v);
}
const ordinal = n => n + (n % 100 > 10 && n % 100 < 14 ? "th" : ["th", "st", "nd", "rd"][n % 10] || "th");
const matchKey = (home, away) => home + "|" + away;
const possessive = name => name + (name.endsWith("s") ? "'" : "'s");

// Mix a club colour with white, and pick black or white text that can be read on it.
function tint(hex, strength) {
  const rgb = [1, 3, 5].map(i => 255 + (parseInt(hex.slice(i, i + 2), 16) - 255) * strength);
  const [r, g, b] = rgb.map(c => (c /= 255) <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4);
  const light = 0.2126 * r + 0.7152 * g + 0.0722 * b;
  return { background: `rgb(${rgb.map(Math.round)})`, color: light > 0.179 ? "#000" : "#fff" };
}

// The published forecast, plus whatever the visitor's picks changed.
function now(team) {
  if (!changed) return team;
  const before = season.base.teams[team.name], after = changed.teams[team.name];
  const shift = (value, a, b) => Math.min(1, Math.max(0, value + b - a));
  const result = { points: team.points + after.points - before.points, places: team.places.map((p, i) => shift(p, before.places[i], after.places[i])) };
  for (const r in RACES) result[r] = shift(team[r], before[r], after[r]);
  return result;
}

/* ---------- The forecast table ---------- */

function buildTable() {
  const numbers = Array.from({ length: data.teams.length }, (_, i) => el("span", {}, String(i + 1)));
  $("forecast").tHead.replaceChildren(el("tr", {},
    el("th", { class: "rank", scope: "col", "aria-label": "Rank" }, "#"), el("th", { class: "team", scope: "col" }, "Team"), el("th", { class: "now", scope: "col" }, "Points now"),
    el("th", { class: "places-cell", scope: "col" }, el("div", { class: "zones" }, el("span", {}, "Top four"), el("span", {}, "Finishing place"), el("span", {}, "Relegated")), el("div", { class: "places head" }, ...numbers)),
    el("th", { class: "points", scope: "col" }, "Forecast points"), ...Object.entries(RACES).map(([r, name]) => el("th", { class: "race", scope: "col" }, name))));

  $("forecast").tBodies[0].replaceChildren(...data.teams.map((team, i) => {
    const arrow = svg("svg", { viewBox: "0 0 10 10", "aria-hidden": "true" });
    arrow.append(svg("path", { d: "M2 0l6 5-6 5z" }));
    const row = el("tr", { class: "row", id: "row-" + i },
      el("td", { class: "rank faint" }, String(i + 1)),
      el("td", { class: "team" }, el("button", { class: "open", "aria-expanded": "false", onclick: () => toggleTeam(team.name) }, arrow, fullName(team.name))),
      el("td", { class: "now faint" }, String(team.now)),
      el("td", { class: "places-cell" }, el("div", { class: "places", role: "img" }, ...team.places.map(() => el("span")))),
      el("td", { class: "points big" }), ...Object.keys(RACES).map(r => el("td", { class: "race big", "data-race": r })));
    return row;
  }));
}

function fillTable() {
  data.teams.forEach((team, i) => {
    const t = now(team), row = $("row-" + i), places = row.querySelector(".places");
    [...places.children].forEach((cell, p) => {
      const value = t.places[p], zone = p < 4 || p > 16;
      cell.className = zone ? "zone" : "";
      Object.assign(cell.style, value >= 0.001 ? tint(colour(team.name), 0.1 + 0.9 * Math.sqrt(value)) : { background: "", color: "" });
      cell.textContent = value >= 0.005 ? Math.round(value * 100) : "";
    });
    const likely = t.places.indexOf(Math.max(...t.places));
    places.setAttribute("aria-label", `Most often finishes ${ordinal(likely + 1)}, in ${chance(t.places[likely])} of seasons`);
    row.querySelector(".points").textContent = Math.round(t.points);
    for (const cell of row.querySelectorAll(".race")) {
      const r = cell.dataset.race, move = Math.round(t[r] * 100) - Math.round(team[r] * 100);
      cell.classList.toggle("shown", r === race);
      cell.classList.toggle("faint", t[r] < 0.005);
      cell.replaceChildren(chance(t[r]), move ? el("span", { class: "move" }, (move > 0 ? "+" : "\u2212") + Math.abs(move)) : "");
    }
  });
}

function buildRaces() {
  $("races").replaceChildren(...Object.entries(RACES).map(([r, name]) => el("button", {
    "aria-pressed": String(r === race), onclick: () => { race = r; buildRaces(); fillTable(); },
  }, name)));
}

/* ---------- One team ---------- */

// The race this team is really in: the one that is least decided.
function mainRace(team) {
  const open = r => team[r] * (1 - team[r]);
  return Object.keys(RACES).reduce((a, b) => open(b) > open(a) ? b : a);
}

function whyList(team) {
  const strongest = n => n === 1 ? "the best" : `the ${ordinal(n)} best`;
  const hard = team.difficultyRank, count = data.teams.length;
  const schedule = hard === 1 ? "the hardest matches left of any team" : hard === count ? "the easiest matches left of any team"
    : hard <= count / 2 ? `the ${ordinal(hard)} hardest matches left` : `the ${ordinal(count + 1 - hard)} easiest matches left`;
  return el("ul", {},
    el("li", {}, `Results: ${strongest(team.ratingRank)} in the league, counting recent seasons.`),
    el("li", {}, `Shots on target: ${strongest(team.shotsRank)} at out-shooting opponents.`),
    team.left ? el("li", {}, `Schedule: ${team.left} to play, and ${schedule}.`) : null,
    team.left ? el("li", {}, `Final points: 8 times out of 10, between ${team.low} and ${team.high}.`) : null);
}

function lastResults(team) {
  const list = el("div", { class: "results" });
  for (const m of [...team.last].reverse()) {
    const atHome = m.home === team.name, [mine, theirs] = atHome ? m.score : [...m.score].reverse();
    list.append(el("b", {}, mine > theirs ? "Won" : mine < theirs ? "Lost" : "Drew"), el("span", {}, `${mine}\u2013${theirs}`), el("span", {}, `${atHome ? "at home to" : "away at"} ${fullName(atHome ? m.away : m.home)}`));
  }
  return list;
}

function teamDetail(team) {
  const r = mainRace(team), name = fullName(team.name);
  const points = [...team.history.map(h => ({ date: h.date, value: h[r] })), { date: data.lastMatch, value: team[r] }];
  const label = `${possessive(name)} ${RACE_NAMES[r]} this season`;
  const big = season.biggestMatches(team.name, r, 3);
  return el("tr", { class: "detail" }, el("td", { colspan: "8" }, el("div", { class: "detail-in" },
    el("div", {}, el("h2", {}, label), historyChart(points, colour(team.name), `${label}: from ${chance(points[0].value)} to ${chance(points.at(-1).value)}`),
      el("p", { class: "small" }, "What the model would have said after each round, using only what was known then.")),
    el("div", {}, el("h2", {}, "Why"), whyList(team), lastResults(team)),
    big.length ? el("div", {}, el("h2", {}, "Biggest matches left"), ...big.map(m => decidable(m.home, m.away, { why: m }))) : "")));
}

function toggleTeam(name, scroll) {
  document.querySelector(".detail")?.remove();
  document.querySelector(".open[aria-expanded=true]")?.setAttribute("aria-expanded", "false");
  openTeam = openTeam === name ? null : name;
  if (!openTeam) return;
  const i = data.teams.findIndex(t => t.name === openTeam), row = $("row-" + i);
  row.querySelector(".open").setAttribute("aria-expanded", "true");
  row.after(teamDetail(data.teams[i]));
  if (scroll) row.scrollIntoView();
}

/* ---------- Matches the visitor can decide ---------- */

function decidable(home, away, { note, why } = {}) {
  const match = season.matches[season.index.get(matchKey(home, away))];
  if (!match) return null;
  const picked = chosen[matchKey(home, away)];
  const options = [["home", fullName(home), colour(home)], ["draw", "Draw", "#cfcfcf"], ["away", fullName(away), colour(away)]];
  const bar = el("div", { class: "decide" + (picked ? " chosen" : ""), role: "group", "aria-label": `${fullName(home)} against ${fullName(away)}` }, ...options.map(([outcome, label, paint], i) => {
    const share = match.runsWith[i].length / season.runs, button = el("button", {
      "aria-pressed": String(picked === outcome), title: outcome === "draw" ? "Make it a draw" : `Make ${label} win`,
      onclick: () => pick(home, away, outcome),
    }, el("span", {}, percent(share)), label);
    Object.assign(button.style, tint(paint, 1), { flexGrow: Math.max(share, 0.12) * 100 });
    return button;
  }));
  const sentence = why && el("p", {}, `${possessive(fullName(why.team))} ${RACE_NAMES[why.race]}: ${chance(why.ifHome)} if ${fullName(home)} win, ${chance(why.ifAway)} if ${fullName(away)} win.`);
  return el("div", { class: "match" }, el("div", { class: "line" }, el("b", {}, `${fullName(home)} v ${fullName(away)}`), note ? el("span", {}, note) : null), bar, sentence);
}

function pick(home, away, outcome) {
  const key = matchKey(home, away);
  if (chosen[key] === outcome) delete chosen[key]; else chosen[key] = outcome;
  changed = Object.keys(chosen).length ? season.play(chosen) : null;
  const focused = document.activeElement?.title, area = document.activeElement?.closest("#next, #decisive, .detail");
  const where = area && (area.id || "detail");
  showMatches(); fillTable(); showChanged();
  if (openTeam) { const again = openTeam; openTeam = null; toggleTeam(again); }
  // The buttons were redrawn, so give the keyboard its place back.
  const scope = where === "detail" ? document.querySelector(".detail") : where && $(where);
  if (scope && focused) [...scope.querySelectorAll(".decide button")].find(b => b.title === focused)?.focus({ preventScroll: true });
}

function showMatches() {
  if (!data.left.length) { $("what-if").hidden = true; return; }  // the season is over
  const waiting = data.next.map(m => {
    const when = new Date(m.kickoff), started = when <= new Date();
    return decidable(m.home, m.away, { note: started ? "Kicked off" : when.toLocaleString([], { weekday: "short", day: "numeric", month: "short", hour: "numeric", minute: "2-digit" }) });
  }).filter(Boolean);
  $("next").replaceChildren(...(waiting.length ? waiting : [el("p", {}, "The next round appears once its odds are out, usually on Tuesday or Friday. Until then, try the matches that matter most, or open a team.")]));

  // One match for each race: the one that moves some team's chance the most.
  const contenders = { title: 4, topFour: 8, relegated: 8 };
  $("decisive").replaceChildren(...Object.keys(RACES).map(r => {
    const teams = [...data.teams].sort((a, b) => b[r] - a[r]).slice(0, contenders[r]);
    const top = teams.flatMap(t => season.biggestMatches(t.name, r, 1)).sort((a, b) => b.size - a.size)[0];
    return decidable(top.home, top.away, { why: top });
  }));
}

function showChanged() {
  $("changed").hidden = !changed;
  if (!changed) return;
  const picks = Object.entries(chosen).map(([key, outcome]) => {
    const [home, away] = key.split("|").map(fullName);
    return outcome === "draw" ? `${home} and ${away} draw` : outcome === "home" ? `${home} beat ${away}` : `${away} win at ${home}`;
  });
  const moves = data.teams.flatMap(team => Object.keys(RACES).map(r => ({ team: team.name, r, from: team[r], to: now(team)[r] })))
    .sort((a, b) => Math.abs(b.to - b.from) - Math.abs(a.to - a.from)).slice(0, 2).filter(m => Math.round(m.from * 100) !== Math.round(m.to * 100));
  $("picks").textContent = picks.length > 2 ? `You changed ${picks.length} results.` : `If ${picks.join(" and ")}:`;
  $("moves").textContent = moves.length ? moves.map(m => `${possessive(fullName(m.team))} ${RACE_NAMES[m.r]} ${chance(m.from)} \u2192 ${chance(m.to)}`).join(", ") : "The table barely changes.";
}

/* ---------- Track record ---------- */

function plainTable(id, head, rows, ours) {
  $(id).replaceChildren(el("thead", {}, el("tr", {}, ...head.map(h => el("th", { scope: "col" }, h)))),
    el("tbody", {}, ...rows.map((r, i) => el("tr", { class: i === ours ? "ours" : "" }, ...r.map(c => el("td", {}, c))))));
}

const seasonName = code => `20${code.slice(0, 2)}/${code.slice(2)}`;

function showHalfwayTest() {
  const t = data.seasonTest, miss = x => Math.abs(x.forecast - x.real);
  const chart = diagonalChart($("halfway"), { low: 10, high: 110, step: 20, format: v => Math.round(v), xLabel: "Points we forecast at halfway", yLabel: "Points they really got" });
  const worst = t.each.reduce((a, b) => miss(b) > miss(a) ? b : a);
  for (const x of t.each) {
    const dot = svg("circle", { cx: chart.x(x.forecast), cy: chart.y(x.real), r: x === worst ? 6 : 4, fill: x === worst ? colour(x.team) : "#000", "fill-opacity": x === worst ? 1 : 0.38 });
    dot.append(svg("title", {}, `${fullName(x.team)} ${seasonName(x.season)}: forecast ${Math.round(x.forecast)}, got ${x.real}`));
    chart.add(dot);
  }
  // The label sits outside the crowd of dots, joined by a line.
  const x = chart.x(worst.forecast), y = chart.y(worst.real), above = worst.real > worst.forecast, end = y + (above ? -62 : 62);
  chart.add(svg("line", { x1: x, x2: x, y1: y, y2: end, stroke: "#000" }),
    svg("text", { x, y: end + (above ? -24 : 16), "text-anchor": "middle", class: "strong" }, fullName(worst.team)),
    svg("text", { x, y: end + (above ? -8 : 32), "text-anchor": "middle", class: "strong" }, `${seasonName(worst.season)}, the worst miss`));
  $("halfway").setAttribute("aria-label", `${t.teams} forecasts against real points. The average miss is ${t.miss.toFixed(1)} points.`);
  $("halfway-caption").textContent = `Each dot is one team in one of ${t.seasons} past seasons. On the line means exactly right.`;
  $("halfway-title").textContent = `Halfway through a season, it misses by ${t.miss.toFixed(1)} points`;
  $("halfway-text").replaceChildren(
    el("p", {}, `We stopped ${t.seasons} past seasons halfway, hid the rest, and forecast the final table. Assuming every team simply keeps its pace misses by ${t.samePaceMiss.toFixed(1)}.`),
    el("p", {}, `It gives a range too. Real points landed inside the "8 out of 10" range ${percent(t.insideRange)} of the time, so the ranges are honest.`),
    el("p", {}, `It isn't magic. Its favourite won the title in ${t.champions} of ${t.seasons} seasons, and just picking the team on top at halfway got ${t.leadersWhoWon}. Its worst miss was ${fullName(worst.team)} in ${seasonName(worst.season)}: ${Math.round(worst.forecast)} forecast, ${worst.real} real.`));
}

function showMatchTest() {
  const t = data.matchTest, share = v => (v * 100).toFixed(1) + "%";
  $("match-text").textContent = `On ${t.matches} matches from two seasons it had never seen, it comes close to the bookmakers but doesn't beat them. The penalty is high when you're sure and wrong, so lower is better.`;
  plainTable("match-test", ["Method", "Picked the result", "Penalty"], [["Always the home team", share(t.alwaysHome), "\u2013"], ["This model", share(t.model.right), t.model.penalty.toFixed(3)], ["Bookmakers", share(t.bookmakers.right), t.bookmakers.penalty.toFixed(3)]], 1);

  const chart = diagonalChart($("honesty"), { low: 0, high: 1, step: 0.25, format: percent, xLabel: "Chance the model gave", yLabel: "How often it happened", size: 400 });
  for (const g of t.honesty) chart.add(svg("circle", { cx: chart.x(g.said), cy: chart.y(g.happened), r: 3 + Math.sqrt(g.count) / 4, fill: "#000" }));
  const last = t.honesty.at(-1);
  $("honesty").setAttribute("aria-label", t.honesty.map(g => `Said ${percent(g.said)}, happened ${percent(g.happened)}`).join(". "));
  $("honesty-caption").textContent = `Bigger dots are more predictions. It's too sure about big favourites: when it said ${percent(last.said)}, it happened ${percent(last.happened)} of the time.`;
}

function showLive() {
  const { matches, played, model, bookmakers } = data.live;
  $("live-title").textContent = played ? `This season: ${model.right} of ${played} right, bookmakers ${bookmakers.right}` : "This season";
  $("live-text").textContent = `Each prediction is saved before kickoff and never changed.${played < 50 ? ` ${played} matches is far too few to judge, so check back.` : ""}`;
  const order = ["H", "D", "A"];
  plainTable("live", ["Chance given to what happened", "Model", "Bookmakers"], [...matches].reverse().slice(0, 10).map(m =>
    [`${fullName(m.home)} ${m.score.join("\u2013")} ${fullName(m.away)}`, percent(m.model[order.indexOf(m.result)]), percent(m.bookmakers[order.indexOf(m.result)])]));
}

function showOpta() {
  const day = new Date(data.opta.date + "T12:00").toLocaleDateString("en", { month: "long", day: "numeric" });
  const both = data.teams.filter(t => data.opta.teams[t.name]);
  const gap = both.reduce((sum, t) => sum + Math.abs(t.points - data.opta.teams[t.name].points), 0) / both.length;
  $("opta-text").replaceChildren(`Opta is a professional sports data company. Its forecast is `, el("a", { href: data.opta.source }, `from ${day}`), `, so newer results aren't in it. On final points, the two differ by ${gap.toFixed(1)} per team. We'll know in May who was closer.`);
  plainTable("opta", ["Chance to win the league", "This model", "Opta"], both.filter(t => data.opta.teams[t.name].title !== null).map(t => [fullName(t.name), chance(t.title), chance(data.opta.teams[t.name].title)]));
}

/* ---------- How it works ---------- */

function showSteps() {
  const best = [...data.teams].sort((a, b) => a.ratingRank - b.ratingRank).slice(0, 3).map(t => fullName(t.name));
  $("step-rate").textContent = `Every result moves a team's rating, and beating a strong team moves it more. Shots on target count too. It has learned from ${data.learnedFrom.toLocaleString("en")} matches since 2016. Strongest today: ${best[0]}, ${best[1]} and ${best[2]}.`;

  if (!data.left.length) return;
  const [home, away, homeGoals, awayGoals] = data.left.find(m => data.next[0] && m[0] === data.next[0].home && m[1] === data.next[0].away) || data.left[0];
  $("step-goals").textContent = `The model predicts average goals from the two teams' ratings and shots. For ${fullName(home)} v ${fullName(away)} that's ${homeGoals.toFixed(1)} and ${awayGoals.toFixed(1)}, which gives a chance for every score, in %:`;
  const goalChance = (average, goals) => { let p = Math.exp(-average); for (let g = 1; g <= goals; g++) p *= average / g; return p; };
  const cells = [el("span", { class: "label" }, `Down: ${fullName(home)} goals. Across: ${fullName(away)}.`), el("span", { class: "axis" }), ...[0, 1, 2, 3, 4].map(g => el("span", { class: "axis" }, String(g)))];
  for (let h = 0; h < 5; h++) {
    cells.push(el("span", { class: "axis" }, String(h)));
    for (let a = 0; a < 5; a++) {
      const p = goalChance(homeGoals, h) * goalChance(awayGoals, a), cell = el("span", {}, p >= 0.005 ? String(Math.round(p * 100)) : "");
      Object.assign(cell.style, tint(h > a ? colour(home) : h < a ? colour(away) : "#777777", 0.08 + p * 6));
      cells.push(cell);
    }
  }
  $("scores").replaceChildren(...cells);
}

function playOne() {
  const run = Math.floor(Math.random() * season.runs), { place, points } = changed || season.base, count = data.teams.length;
  const table = data.teams.map((t, i) => ({ name: fullName(t.name), place: place[run * count + i], points: points[run * count + i] })).sort((a, b) => a.place - b.place);
  $("one-season").replaceChildren(
    el("p", {}, el("b", {}, `Season ${(run + 1).toLocaleString("en")}: ${table[0].name} win it with ${table[0].points} points.`)),
    el("p", {}, `Behind them: ${table.slice(1, 4).map(t => `${t.name} (${t.points})`).join(", ")}.`),
    el("p", {}, `Relegated: ${table.slice(-3).map(t => `${t.name} (${t.points})`).join(", ")}.`));
}

/* ---------- Start ---------- */

function openFromAddress() {
  const wanted = decodeURIComponent(location.hash.slice(1)).replaceAll("-", " ").toLowerCase();
  const team = data.teams.find(t => fullName(t.name).toLowerCase() === wanted);
  if (team && openTeam !== team.name) toggleTeam(team.name, true);
}

async function start() {
  data = await (await fetch("data.json")).json();
  season = new Season(data.teams, data.left, data.runs);
  const favourite = data.teams.reduce((a, b) => b.title > a.title ? b : a);
  const over = data.left.length === 0;
  $("finding").textContent = over ? `${fullName(favourite.name)} won the ${data.season} league` : `${fullName(favourite.name)} win the league in ${Math.round(favourite.title * data.runs).toLocaleString("en")} of ${data.runs.toLocaleString("en")} seasons`;
  $("lead").textContent = over ? "The season is over, so there is nothing left to play. Open a team to see how its chances changed. The next forecast starts in August, once every team has played." : `That's what happens when a computer plays the rest of the ${data.season} Premier League ${data.runs.toLocaleString("en")} times. Each row shows where a team finished, and how often. The top four earn a place in Europe's biggest cup. The bottom three drop out of the league.`;
  $("fresh").textContent = `Scores up to ${new Date(data.lastMatch + "T12:00").toLocaleDateString("en", { day: "numeric", month: "long", year: "numeric" })}.`;
  buildRaces(); buildTable(); fillTable(); showMatches();
  showHalfwayTest(); showMatchTest(); showLive(); showOpta(); showSteps();
  $("undo").addEventListener("click", () => { chosen = {}; changed = null; showMatches(); fillTable(); showChanged(); if (openTeam) { const t = openTeam; openTeam = null; toggleTeam(t); } });
  $("play-one").addEventListener("click", playOne);
  addEventListener("hashchange", openFromAddress);
  openFromAddress();
}

start().catch(error => {
  console.error(error);
  $("lead").textContent = "The forecast didn't load. Check your connection and refresh the page.";
});
