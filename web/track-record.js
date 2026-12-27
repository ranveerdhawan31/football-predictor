// How good is it really? Past seasons, single matches, this season, and Opta.


function plainTable(id, head, rows, ours) {
  $(id).replaceChildren(
    el("thead", {}, el("tr", {}, ...head.map(h => el("th", { scope: "col" }, h)))),
    el(
      "tbody",
      {},
      ...rows.map((r, i) => el("tr", { class: i === ours ? "ours" : "" }, ...r.map(c => el("td", {}, c)))),
    ),
  );
}

const seasonName = code => `20${code.slice(0, 2)}/${code.slice(2)}`;

function showHalfwayTest() {
  const t = data.seasonTest,
    miss = x => Math.abs(x.forecast - x.real);
  const chart = diagonalChart($("halfway"), {
    low: 10,
    high: 110,
    step: 20,
    format: v => Math.round(v),
    xLabel: "Points we forecast at halfway",
    yLabel: "Points they really got",
  });
  const worst = t.each.reduce((a, b) => (miss(b) > miss(a) ? b : a));
  for (const x of t.each) {
    const dot = svg("circle", {
      cx: chart.x(x.forecast),
      cy: chart.y(x.real),
      r: x === worst ? 6 : 4,
      fill: x === worst ? colour(x.team) : "#000",
      "fill-opacity": x === worst ? 1 : 0.38,
    });
    dot.append(
      svg(
        "title",
        {},
        `${fullName(x.team)} ${seasonName(x.season)}: forecast ${Math.round(x.forecast)}, got ${x.real}`,
      ),
    );
    chart.add(dot);
  }
  // The label sits outside the crowd of dots, joined by a line.
  const x = chart.x(worst.forecast),
    y = chart.y(worst.real),
    above = worst.real > worst.forecast,
    end = y + (above ? -62 : 62);
  chart.add(
    svg("line", { x1: x, x2: x, y1: y, y2: end, stroke: "#000" }),
    svg(
      "text",
      { x, y: end + (above ? -24 : 16), "text-anchor": "middle", class: "strong" },
      fullName(worst.team),
    ),
    svg(
      "text",
      { x, y: end + (above ? -8 : 32), "text-anchor": "middle", class: "strong" },
      `${seasonName(worst.season)}, the worst miss`,
    ),
  );
  $("halfway").setAttribute(
    "aria-label",
    `${t.teams} forecasts against real points. The average miss is ${t.miss.toFixed(1)} points.`,
  );
  $("halfway-caption").textContent =
    `Each dot is one team in one of ${t.seasons} past seasons. On the line means exactly right.`;
  $("halfway-title").textContent = `Halfway through a season, it misses by ${t.miss.toFixed(1)} points`;
  $("halfway-text").replaceChildren(
    el(
      "p",
      {},
      `We stopped ${t.seasons} past seasons halfway, hid the rest, and forecast the final table. Assuming every team simply keeps its pace misses by ${t.samePaceMiss.toFixed(1)}.`,
    ),
    el(
      "p",
      {},
      `Five of those seasons also helped choose the model's settings, which could flatter it. On the other ${t.unseenSeasons} it misses by ${t.unseenMiss.toFixed(1)}, against ${t.unseenSamePaceMiss.toFixed(1)}.`,
    ),
    el(
      "p",
      {},
      `It gives a range too. Real points landed inside the "8 out of 10" range ${percent(t.insideRange)} of the time.`,
    ),
    el(
      "p",
      {},
      `It isn't magic. Its favourite won the title in ${t.champions} of ${t.seasons} seasons, and just picking the team on top at halfway got ${t.leadersWhoWon}. Its worst miss was ${fullName(worst.team)} in ${seasonName(worst.season)}: ${Math.round(worst.forecast)} forecast, ${worst.real} real.`,
    ),
  );
}

function showMatchTest() {
  const t = data.matchTest,
    share = v => (v * 100).toFixed(1) + "%";
  $("match-text").textContent =
    `On ${t.matches} matches from two seasons it had never seen, it comes close to the bookmakers but doesn't beat them. The penalty is high when you're sure and wrong, so lower is better.`;
  plainTable(
    "match-test",
    ["Method", "Picked the result", "Penalty"],
    [
      ["Always the home team", share(t.alwaysHome), "\u2013"],
      ["This model", share(t.model.right), t.model.penalty.toFixed(3)],
      ["Bookmakers", share(t.bookmakers.right), t.bookmakers.penalty.toFixed(3)],
    ],
    1,
  );

  const chart = diagonalChart($("honesty"), {
    low: 0,
    high: 1,
    step: 0.25,
    format: percent,
    xLabel: "Chance the model gave",
    yLabel: "How often it happened",
    size: 400,
  });
  for (const g of t.honesty)
    chart.add(
      svg("circle", {
        cx: chart.x(g.said),
        cy: chart.y(g.happened),
        r: 3 + Math.sqrt(g.count) / 4,
        fill: "#000",
      }),
    );
  const last = t.honesty.at(-1);
  $("honesty").setAttribute(
    "aria-label",
    t.honesty.map(g => `Said ${percent(g.said)}, happened ${percent(g.happened)}`).join(". "),
  );
  $("honesty-caption").textContent =
    `Bigger dots are more predictions. It may be too sure about big favourites: when it said about ${percent(last.said)}, it happened ${percent(last.happened)} of the time. That's only ${last.count} cases, so it could be luck.`;
}

function showLive() {
  const { matches, versions } = data.live,
    newest = "v2";
  const { played, model, bookmakers } = versions[newest] || { played: 0 };
  $("live-title").textContent = played
    ? `This season: ${model.right} of ${played} right, bookmakers ${bookmakers.right}`
    : "This season, match by match";
  const old = versions.v1;
  $("live-text").replaceChildren(
    "Each prediction is saved once, before kickoff. ",
    played
      ? played < 50
        ? `${played} matches are too few to judge, so check back. `
        : ""
      : "This version of the model has no finished matches yet. ",
    old
      ? `The older version got ${old.model.right} of ${old.played} right, and the bookmakers ${old.bookmakers.right}. `
      : "",
    "The first seven were played on the day this project went public, so only later ones can be proven from ",
    el(
      "a",
      { href: "https://github.com/ranveerdhawan31/football-predictor/commits/main/data/predictions.csv" },
      "the history",
    ),
    ".",
  );
  plainTable(
    "live",
    ["Chance given to what happened", "Model", "Bookmakers"],
    [...matches]
      .reverse()
      .slice(0, 10)
      .map(m => [
        `${fullName(m.home)} ${m.score.join("\u2013")} ${fullName(m.away)}`,
        percent(m.model) + (m.version === newest ? "" : " (old)"),
        percent(m.bookmakers),
      ]),
  );
}

function showOpta() {
  const day = new Date(data.opta.date + "T12:00").toLocaleDateString("en", { month: "long", day: "numeric" });
  const both = data.teams.filter(t => data.opta.teams[t.name]);
  const gap =
    both.reduce((sum, t) => sum + Math.abs(t.points - data.opta.teams[t.name].points), 0) / both.length;
  $("opta-text").replaceChildren(
    `Opta is a professional sports data company. Its forecast is `,
    el("a", { href: data.opta.source }, `from ${day}`),
    `, so newer results aren't in it. On final points, the two differ by ${gap.toFixed(1)} per team. We'll know in May who was closer.`,
  );
  plainTable(
    "opta",
    ["Chance to win the league", "This model", "Opta"],
    both
      .filter(t => data.opta.teams[t.name].title !== null)
      .map(t => [fullName(t.name), chance(t.title), chance(data.opta.teams[t.name].title)]),
  );
}
