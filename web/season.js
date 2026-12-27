// Plays the rest of the season in the browser, so visitors can change a result and see what happens.
// Same method as predictor/season.py, and tests/test_browser.py checks that both agree.

const OUTCOMES = { home: 0, draw: 1, away: 2 };

// A small random number generator with a seed, so everyone sees the same numbers.
function seededRandom(seed) {
  return () => {
    seed = (seed + 0x6d2b79f5) | 0;
    let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

// Chance of 0 goals, 1 goal, 2 goals... added up, so one random number picks a goal count.
function goalSteps(average) {
  const steps = [];
  let chance = Math.exp(-average), total = chance;
  for (let goals = 1; goals <= 15; goals++) { steps.push(total); chance *= average / goals; total += chance; }
  steps.push(1);
  return steps;
}

class Season {
  // teams: [{name, now, difference, goals}], left: [[home, away, homeGoals, awayGoals]]
  constructor(teams, left, runs = 10000, seed = 1) {
    this.names = teams.map(t => t.name);
    this.runs = runs;
    const column = Object.fromEntries(this.names.map((n, i) => [n, i]));
    const random = seededRandom(seed);
    this.start = teams.map(t => [t.now, t.difference, t.goals]);

    this.matches = left.map(([home, away, homeAverage, awayAverage]) => {
      const homeSteps = goalSteps(homeAverage), awaySteps = goalSteps(awayAverage);
      const h = new Uint8Array(runs), a = new Uint8Array(runs), runsWith = [[], [], []];
      for (let r = 0; r < runs; r++) {
        const x = random(), y = random();
        while (x > homeSteps[h[r]]) h[r]++;
        while (y > awaySteps[a[r]]) a[r]++;
        runsWith[h[r] > a[r] ? 0 : h[r] === a[r] ? 1 : 2].push(r);
      }
      return { home, away, homeColumn: column[home], awayColumn: column[away], h, a, runsWith };
    });
    this.index = new Map(this.matches.map((m, i) => [m.home + "|" + m.away, i]));
    this.coin = Float32Array.from({ length: runs * teams.length }, random);
    this.base = this.play({});
  }

  // chosen: {"Arsenal|Chelsea": "draw"}. Returns each team's chances and average points.
  play(chosen) {
    const teams = this.names.length, runs = this.runs;
    const points = new Int16Array(runs * teams), difference = new Int16Array(runs * teams), goals = new Int16Array(runs * teams);
    for (let r = 0, k = 0; r < runs; r++) for (let t = 0; t < teams; t++, k++) [points[k], difference[k], goals[k]] = this.start[t];

    this.matches.forEach((m, i) => {
      const wanted = chosen[m.home + "|" + m.away];
      const pool = wanted && m.runsWith[OUTCOMES[wanted]];
      for (let r = 0; r < runs; r++) {
        // A chosen result keeps realistic scores, by borrowing one from a run that ended that way.
        let from = r;
        if (pool && pool.length) {
          const outcome = m.h[r] > m.a[r] ? 0 : m.h[r] === m.a[r] ? 1 : 2;
          if (outcome !== OUTCOMES[wanted]) from = pool[(r * 7919 + i) % pool.length];
        }
        const hg = m.h[from], ag = m.a[from], h = r * teams + m.homeColumn, a = r * teams + m.awayColumn;
        if (hg > ag) points[h] += 3; else if (hg < ag) points[a] += 3; else { points[h]++; points[a]++; }
        difference[h] += hg - ag; difference[a] += ag - hg; goals[h] += hg; goals[a] += ag;
      }
    });

    const place = new Uint8Array(runs * teams), key = new Float64Array(teams);
    for (let r = 0; r < runs; r++) {
      const row = r * teams;
      for (let t = 0; t < teams; t++) key[t] = points[row + t] * 1e6 + (difference[row + t] + 500) * 1e3 + goals[row + t] + this.coin[row + t] * 0.5;
      for (let t = 0; t < teams; t++) { let p = 1; for (let o = 0; o < teams; o++) if (key[o] > key[t]) p++; place[row + t] = p; }
    }
    return { place, points, teams: this.count(place, points) };
  }

  count(place, points) {
    const teams = this.names.length, result = {};
    this.names.forEach((name, t) => {
      const places = new Array(teams).fill(0);
      let total = 0;
      for (let r = 0; r < this.runs; r++) { places[place[r * teams + t] - 1]++; total += points[r * teams + t]; }
      const share = (from, to) => places.slice(from, to).reduce((a, b) => a + b, 0) / this.runs;
      result[name] = { points: total / this.runs, title: share(0, 1), topFour: share(0, 4), relegated: share(teams - 3, teams), places: places.map(n => n / this.runs) };
    });
    return result;
  }

  // How much one match moves one team's chance: after a home win, and after an away win.
  swing(match, name, race) {
    const teams = this.names.length, t = this.names.indexOf(name);
    const reached = { title: p => p === 1, topFour: p => p <= 4, relegated: p => p > teams - 3 }[race];
    const chance = runs => runs.filter(r => reached(this.base.place[r * teams + t])).length / Math.max(runs.length, 1);
    const ifHome = chance(match.runsWith[0]), ifAway = chance(match.runsWith[2]);
    return { home: match.home, away: match.away, team: name, race, ifHome, ifAway, size: Math.abs(ifHome - ifAway) };
  }

  // The matches that move this team's chance the most.
  biggestMatches(name, race, howMany) {
    return this.matches.map(m => this.swing(m, name, race)).sort((a, b) => b.size - a.size).slice(0, howMany);
  }
}

if (typeof module !== "undefined") module.exports = { Season };
