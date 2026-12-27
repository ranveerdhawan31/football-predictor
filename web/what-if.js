// Matches the visitor can decide, and what their picks change.


function decidable(home, away, { note, why } = {}) {
  const match = season.matches[season.index.get(matchKey(home, away))];
  if (!match) return null;
  const picked = chosen[matchKey(home, away)];
  const options = [
    ["home", fullName(home), colour(home)],
    ["draw", "Draw", "#cfcfcf"],
    ["away", fullName(away), colour(away)],
  ];
  const bar = el(
    "div",
    {
      class: "decide" + (picked ? " chosen" : ""),
      role: "group",
      "aria-label": `${fullName(home)} against ${fullName(away)}`,
    },
    ...options.map(([outcome, label, paint], i) => {
      const share = match.runsWith[i].length / season.runs,
        button = el(
          "button",
          {
            "aria-pressed": String(picked === outcome),
            title: outcome === "draw" ? "Make it a draw" : `Make ${label} win`,
            onclick: () => pick(home, away, outcome),
          },
          el("span", {}, percent(share)),
          label,
        );
      Object.assign(button.style, tint(paint, 1), { flexGrow: Math.max(share, 0.12) * 100 });
      return button;
    }),
  );
  let sentence = null;
  if (why) {
    const team = data.teams.find(t => t.name === why.team);
    const after = outcome =>
      chance(now(team, season.play({ ...chosen, [matchKey(home, away)]: outcome }))[why.race]);
    sentence = el(
      "p",
      {},
      `${possessive(fullName(why.team))} ${RACE_NAMES[why.race]}: ${after("home")} if ${fullName(home)} win, ${after("away")} if ${fullName(away)} win.`,
    );
  }
  return el(
    "div",
    { class: "match" },
    el(
      "div",
      { class: "line" },
      el("b", {}, `${fullName(home)} v ${fullName(away)}`),
      note ? el("span", {}, note) : null,
    ),
    bar,
    sentence,
  );
}

function pick(home, away, outcome) {
  const key = matchKey(home, away);
  if (chosen[key] === outcome) delete chosen[key];
  else chosen[key] = outcome;
  changed = Object.keys(chosen).length ? season.play(chosen) : null;
  const focused = document.activeElement?.title,
    area = document.activeElement?.closest("#next, #decisive, .detail");
  const where = area && (area.id || "detail");
  showMatches();
  fillTable();
  showChanged();
  if (openTeam) {
    const again = openTeam;
    openTeam = null;
    toggleTeam(again);
  }
  // The buttons were redrawn, so give the keyboard its place back.
  const scope = where === "detail" ? document.querySelector(".detail") : where && $(where);
  if (scope && focused)
    [...scope.querySelectorAll(".decide button")]
      .find(b => b.title === focused)
      ?.focus({ preventScroll: true });
}

function showMatches() {
  if (!data.left.length) {
    $("what-if").hidden = true;
    return;
  } // the season is over
  const waiting = data.next
    .map(m => {
      const when = new Date(m.kickoff),
        started = when <= new Date();
      return decidable(m.home, m.away, {
        note: started
          ? "Kicked off"
          : when.toLocaleString([], {
              weekday: "short",
              day: "numeric",
              month: "short",
              hour: "numeric",
              minute: "2-digit",
            }),
      });
    })
    .filter(Boolean);
  $("next").replaceChildren(
    ...(waiting.length
      ? waiting
      : [
          el(
            "p",
            {},
            "The next round appears once its odds are out, usually on Tuesday or Friday. Until then, try the matches that matter most, or open a team.",
          ),
        ]),
  );

  // One match for each race: the one that moves some team's chance the most.
  const contenders = { title: 4, topFour: 8, relegated: 8 };
  $("decisive").replaceChildren(
    ...Object.keys(RACES).map(r => {
      const teams = [...data.teams].sort((a, b) => b[r] - a[r]).slice(0, contenders[r]);
      const top = teams.flatMap(t => season.biggestMatches(t.name, r, 1)).sort((a, b) => b.size - a.size)[0];
      return top ? decidable(top.home, top.away, { why: top }) : "";
    }),
  );
}

function showHeadline() {
  const best = data.teams.reduce((a, b) => (now(b).title > now(a).title ? b : a)),
    name = fullName(best.name);
  if (!data.left.length) {
    $("finding").textContent = `${name} won the ${data.season} league`;
    return;
  }
  const count = Math.round(now(best).title * data.runs).toLocaleString("en"),
    runs = data.runs.toLocaleString("en");
  $("finding").textContent =
    `${changed ? "With your changes, " : ""}${name} win the league in ${count} of ${runs} seasons`;
}

function showChanged() {
  showHeadline();
  $("changed").hidden = !changed;
  if (!changed) return;
  const picks = Object.entries(chosen).map(([key, outcome]) => {
    const [home, away] = key.split("|").map(fullName);
    return outcome === "draw"
      ? `${home} and ${away} draw`
      : outcome === "home"
        ? `${home} beat ${away}`
        : `${away} win at ${home}`;
  });
  const moves = data.teams
    .flatMap(team => Object.keys(RACES).map(r => ({ team: team.name, r, from: team[r], to: now(team)[r] })))
    .sort((a, b) => Math.abs(b.to - b.from) - Math.abs(a.to - a.from))
    .slice(0, 2)
    .filter(m => Math.round(m.from * 100) !== Math.round(m.to * 100));
  $("picks").textContent =
    picks.length > 2 ? `You changed ${picks.length} results.` : `If ${picks.join(" and ")}:`;
  $("moves").textContent = moves.length
    ? moves
        .map(
          m => `${possessive(fullName(m.team))} ${RACE_NAMES[m.r]} ${chance(m.from)} \u2192 ${chance(m.to)}`,
        )
        .join(", ")
    : "The table barely changes.";
}
