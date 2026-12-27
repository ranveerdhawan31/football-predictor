// Explains the method, then starts the page.


function showSteps() {
  const best = [...data.teams]
    .sort((a, b) => a.ratingRank - b.ratingRank)
    .slice(0, 3)
    .map(t => fullName(t.name));
  $("step-rate").textContent =
    `Every result moves a team's rating, and beating a strong team moves it more. Shots on target count too. It has learned from ${data.learnedFrom.toLocaleString("en")} matches since 2016. Strongest today: ${best[0]}, ${best[1]} and ${best[2]}.`;

  if (!data.left.length) return;
  const [home, away, homeGoals, awayGoals] =
    data.left.find(m => data.next[0] && m[0] === data.next[0].home && m[1] === data.next[0].away) ||
    data.left[0];
  $("step-goals").textContent =
    `The model predicts average goals from the two teams' ratings and shots. For ${fullName(home)} v ${fullName(away)} that's ${homeGoals.toFixed(1)} and ${awayGoals.toFixed(1)}, which gives a chance for every score, in %:`;
  const goalChance = (average, goals) => {
    let p = Math.exp(-average);
    for (let g = 1; g <= goals; g++) p *= average / g;
    return p;
  };
  const cells = [
    el("span", { class: "label" }, `Down: ${fullName(home)} goals. Across: ${fullName(away)}.`),
    el("span", { class: "axis" }),
    ...[0, 1, 2, 3, 4].map(g => el("span", { class: "axis" }, String(g))),
  ];
  for (let h = 0; h < 5; h++) {
    cells.push(el("span", { class: "axis" }, String(h)));
    for (let a = 0; a < 5; a++) {
      const p = goalChance(homeGoals, h) * goalChance(awayGoals, a),
        cell = el("span", {}, p >= 0.005 ? String(Math.round(p * 100)) : "");
      Object.assign(cell.style, tint(h > a ? colour(home) : h < a ? colour(away) : "#777777", 0.08 + p * 6));
      cells.push(cell);
    }
  }
  $("scores").replaceChildren(...cells);
}

function playOne() {
  const run = Math.floor(Math.random() * season.runs),
    { place, points } = changed || season.base,
    count = data.teams.length;
  const table = data.teams
    .map((t, i) => ({
      name: fullName(t.name),
      place: place[run * count + i],
      points: points[run * count + i],
    }))
    .sort((a, b) => a.place - b.place);
  $("one-season").replaceChildren(
    el(
      "p",
      {},
      el(
        "b",
        {},
        `Season ${(run + 1).toLocaleString("en")}: ${table[0].name} win it with ${table[0].points} points.`,
      ),
    ),
    el(
      "p",
      {},
      `Behind them: ${table
        .slice(1, 4)
        .map(t => `${t.name} (${t.points})`)
        .join(", ")}.`,
    ),
    el(
      "p",
      {},
      `Relegated: ${table
        .slice(-3)
        .map(t => `${t.name} (${t.points})`)
        .join(", ")}.`,
    ),
  );
}



function openFromAddress() {
  const wanted = decodeURIComponent(location.hash.slice(1)).replaceAll("-", " ").toLowerCase();
  const team = data.teams.find(t => fullName(t.name).toLowerCase() === wanted);
  if (team && openTeam !== team.name) toggleTeam(team.name, true);
}

async function start() {
  data = await (await fetch("data.json")).json();
  season = new Season(data.teams, data.left, data.runs);
  const over = data.left.length === 0;
  showHeadline();
  $("lead").textContent = over
    ? "The season is over, so there is nothing left to play. Open a team to see how its chances changed. The next forecast starts in August, once every team has played."
    : `That's what happens when a computer plays the rest of the ${data.season} Premier League ${data.runs.toLocaleString("en")} times. Each row shows where a team finished, and how often. The top four earn a place in Europe's biggest cup. The bottom three drop out of the league.`;
  $("fresh").textContent =
    `Scores up to ${new Date(data.lastMatch + "T12:00").toLocaleDateString("en", { day: "numeric", month: "long", year: "numeric" })}.`;
  buildRaces();
  buildTable();
  fillTable();
  showMatches();
  showHalfwayTest();
  showMatchTest();
  showLive();
  showOpta();
  showSteps();
  $("undo").addEventListener("click", () => {
    chosen = {};
    changed = null;
    showMatches();
    fillTable();
    showChanged();
    if (openTeam) {
      const t = openTeam;
      openTeam = null;
      toggleTeam(t);
    }
  });
  $("play-one").addEventListener("click", playOne);
  addEventListener("hashchange", openFromAddress);
  openFromAddress();
}

start().catch(error => {
  console.error(error);
  $("lead").textContent = "The forecast didn't load. Check your connection and refresh the page.";
});
