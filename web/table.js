// The big table: every team, every finishing place. A team opens to show its story.


function buildTable() {
  const numbers = Array.from({ length: data.teams.length }, (_, i) => el("span", {}, String(i + 1)));
  $("forecast").tHead.replaceChildren(
    el(
      "tr",
      {},
      el("th", { class: "rank", scope: "col", "aria-label": "Rank" }, "#"),
      el("th", { class: "team", scope: "col" }, "Team"),
      el("th", { class: "now", scope: "col" }, "Points now"),
      el(
        "th",
        { class: "places-cell", scope: "col" },
        el(
          "div",
          { class: "zones" },
          el("span", {}, "Top four"),
          el("span", {}, "Finishing place"),
          el("span", {}, "Down"),
        ),
        el("div", { class: "places head" }, ...numbers),
      ),
      el("th", { class: "points", scope: "col" }, "Forecast points"),
      ...Object.entries(RACES).map(([r, name]) => el("th", { class: "race", scope: "col" }, name)),
    ),
  );

  $("forecast").tBodies[0].replaceChildren(
    ...data.teams.map((team, i) => {
      const arrow = svg("svg", { viewBox: "0 0 10 10", "aria-hidden": "true" });
      arrow.append(svg("path", { d: "M2 0l6 5-6 5z" }));
      const row = el(
        "tr",
        { class: "row", id: "row-" + i },
        el("td", { class: "rank faint" }, String(i + 1)),
        el(
          "td",
          { class: "team" },
          el(
            "button",
            { class: "open", "aria-expanded": "false", onclick: () => toggleTeam(team.name) },
            arrow,
            fullName(team.name),
          ),
        ),
        el("td", { class: "now faint" }, String(team.now)),
        el(
          "td",
          { class: "places-cell" },
          el("div", { class: "places", role: "img" }, ...team.places.map(() => el("span"))),
        ),
        el("td", { class: "points big" }),
        ...Object.keys(RACES).map(r => el("td", { class: "race big", "data-race": r })),
      );
      return row;
    }),
  );
}

function fillTable() {
  data.teams.forEach((team, i) => {
    const t = now(team),
      row = $("row-" + i),
      places = row.querySelector(".places");
    [...places.children].forEach((cell, p) => {
      const value = t.places[p],
        zone = p < 4 || p > 16;
      cell.className = zone ? "zone" : "";
      Object.assign(
        cell.style,
        value >= 0.001
          ? tint(colour(team.name), 0.1 + 0.9 * Math.sqrt(value))
          : { background: "", color: "" },
      );
      cell.textContent = value >= 0.005 ? Math.round(value * 100) : "";
    });
    const likely = t.places.indexOf(Math.max(...t.places));
    places.setAttribute(
      "aria-label",
      `Most often finishes ${ordinal(likely + 1)}, in ${chance(t.places[likely])} of seasons`,
    );
    row.querySelector(".points").textContent = Math.round(t.points);
    for (const cell of row.querySelectorAll(".race")) {
      const r = cell.dataset.race,
        move = Math.round(t[r] * 100) - Math.round(team[r] * 100);
      cell.classList.toggle("shown", r === race);
      cell.classList.toggle("faint", t[r] < 0.005);
      cell.replaceChildren(
        chance(t[r]),
        move ? el("span", { class: "move" }, (move > 0 ? "+" : "\u2212") + Math.abs(move)) : "",
      );
    }
  });
}

function buildRaces() {
  $("races").replaceChildren(
    ...Object.entries(RACES).map(([r, name]) =>
      el(
        "button",
        {
          "aria-pressed": String(r === race),
          onclick: () => {
            race = r;
            buildRaces();
            fillTable();
          },
        },
        name,
      ),
    ),
  );
}



// The race this team is really in: the one that is least decided.
function mainRace(team) {
  const open = r => team[r] * (1 - team[r]);
  return Object.keys(RACES).reduce((a, b) => (open(b) > open(a) ? b : a));
}

function whyList(team) {
  const strongest = n => (n === 1 ? "the best" : `the ${ordinal(n)} best`);
  const hard = team.scheduleRank,
    count = data.teams.length;
  const schedule =
    hard === 1
      ? "the hardest matches left of any team"
      : hard === count
        ? "the easiest matches left of any team"
        : hard <= count / 2
          ? `the ${ordinal(hard)} hardest matches left`
          : `the ${ordinal(count + 1 - hard)} easiest matches left`;
  return el(
    "ul",
    {},
    el("li", {}, `Results: ${strongest(team.ratingRank)} in the league, counting recent seasons.`),
    el("li", {}, `Shots on target: ${strongest(team.shotsRank)} at out-shooting opponents.`),
    team.left ? el("li", {}, `Schedule: ${team.left} to play, and ${schedule}.`) : null,
    team.left ? el("li", {}, `Final points: 8 times out of 10, between ${team.low} and ${team.high}.`) : null,
  );
}

function lastResults(team) {
  const list = el("div", { class: "results" });
  for (const m of [...team.last].reverse()) {
    const atHome = m.home === team.name,
      [mine, theirs] = atHome ? m.score : [...m.score].reverse();
    list.append(
      el("b", {}, mine > theirs ? "Won" : mine < theirs ? "Lost" : "Drew"),
      el("span", {}, `${mine}\u2013${theirs}`),
      el("span", {}, `${atHome ? "at home to" : "away at"} ${fullName(atHome ? m.away : m.home)}`),
    );
  }
  return list;
}

function teamDetail(team) {
  const r = mainRace(team),
    name = fullName(team.name);
  const points = [
    ...team.history.map(h => ({ date: h.date, value: h[r] })),
    { date: data.lastMatch, value: team[r] },
  ];
  const label = `${possessive(name)} ${RACE_NAMES[r]} this season`;
  const big = season.biggestMatches(team.name, r, 3);
  return el(
    "tr",
    { class: "detail" },
    el(
      "td",
      { colspan: "8" },
      el(
        "div",
        { class: "detail-in" },
        el(
          "div",
          {},
          el("h2", {}, label),
          historyChart(
            points,
            colour(team.name),
            `${label}: from ${chance(points[0].value)} to ${chance(points.at(-1).value)}`,
          ),
          el(
            "p",
            { class: "small" },
            "What the model would have said after each round, using only what was known then.",
          ),
        ),
        el("div", {}, el("h2", {}, "Why"), whyList(team), lastResults(team)),
        big.length
          ? el(
              "div",
              {},
              el("h2", {}, "Biggest matches left"),
              ...big.map(m => decidable(m.home, m.away, { why: m })),
            )
          : "",
      ),
    ),
  );
}

function toggleTeam(name, scroll) {
  document.querySelector(".detail")?.remove();
  document.querySelector(".open[aria-expanded=true]")?.setAttribute("aria-expanded", "false");
  openTeam = openTeam === name ? null : name;
  if (!openTeam) return;
  const i = data.teams.findIndex(t => t.name === openTeam),
    row = $("row-" + i);
  row.querySelector(".open").setAttribute("aria-expanded", "true");
  row.after(teamDetail(data.teams[i]));
  if (scroll) row.scrollIntoView();
}
