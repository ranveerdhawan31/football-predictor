// Plays the rest of the season in the browser, so visitors can change a result and see what happens.
// Same method as predictor/season.py, and tests/test_built_site.py checks that both agree.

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
  let chance = Math.exp(-average),
    total = chance;
  for (let goals = 1; goals <= 15; goals++) {
    steps.push(total);
    chance *= average / goals;
    total += chance;
  }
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

    this.matches = left.map(([home, away, homeAverage, awayAverage]) => {
      const homeSteps = goalSteps(homeAverage),
        awaySteps = goalSteps(awayAverage);
      const h = new Uint8Array(runs),
        a = new Uint8Array(runs),
        runsWith = [[], [], []];
      for (let r = 0; r < runs; r++) {
        const x = random(),
          y = random();
        while (x > homeSteps[h[r]]) h[r]++;
        while (y > awaySteps[a[r]]) a[r]++;
        runsWith[h[r] > a[r] ? 0 : h[r] === a[r] ? 1 : 2].push(r);
      }
      return { home, away, homeColumn: column[home], awayColumn: column[away], h, a, runsWith };
    });
    this.index = new Map(this.matches.map((m, i) => [m.home + "|" + m.away, i]));
    this.coin = Float32Array.from({ length: runs * teams.length }, random);

    // Points, goal difference and goals of every team in every run, before any change.
    const size = runs * teams.length;
    this.total = {
      points: new Int16Array(size),
      difference: new Int16Array(size),
      goals: new Int16Array(size),
    };
    teams.forEach((team, t) => {
      for (let k = t; k < size; k += teams.length) {
        this.total.points[k] = team.now;
        this.total.difference[k] = team.difference;
        this.total.goals[k] = team.goals;
      }
    });
    for (const m of this.matches)
      for (let r = 0; r < runs; r++) this.add(this.total, m, r, m.h[r], m.a[r], 1);
    this.base = this.finish(this.total);
  }

  // Add one score to one run. With sign -1 it takes the score away again.
  add({ points, difference, goals }, match, run, homeGoals, awayGoals, sign) {
    const h = run * this.names.length + match.homeColumn;
    const a = run * this.names.length + match.awayColumn;
    if (homeGoals > awayGoals) points[h] += 3 * sign;
    else if (homeGoals < awayGoals) points[a] += 3 * sign;
    else {
      points[h] += sign;
      points[a] += sign;
    }
    difference[h] += (homeGoals - awayGoals) * sign;
    difference[a] += (awayGoals - homeGoals) * sign;
    goals[h] += homeGoals * sign;
    goals[a] += awayGoals * sign;
  }

  // chosen: {"Arsenal|Chelsea": "draw"}. Plays every season again with those results.
  play(chosen) {
    const total = {
      points: this.total.points.slice(),
      difference: this.total.difference.slice(),
      goals: this.total.goals.slice(),
    };
    for (const [match, result] of Object.entries(chosen)) {
      const m = this.matches[this.index.get(match)],
        wanted = OUTCOMES[result],
        pool = m.runsWith[wanted];
      if (!pool.length) continue; // it never happened in any run, so there is no score to borrow
      m.runsWith.forEach((runs, outcome) => {
        if (outcome === wanted) return;
        for (const r of runs) {
          // Keep scores realistic by borrowing one from a run that did end this way.
          const other = pool[(r * 7919) % pool.length];
          this.add(total, m, r, m.h[r], m.a[r], -1);
          this.add(total, m, r, m.h[other], m.a[other], 1);
        }
      });
    }
    return this.finish(total);
  }

  // Rank every run: points, then goal difference, then goals, then a coin toss.
  finish({ points, difference, goals }) {
    const teams = this.names.length,
      place = new Uint8Array(points.length),
      key = new Float64Array(teams);
    for (let row = 0; row < points.length; row += teams) {
      for (let t = 0; t < teams; t++) {
        const k = row + t;
        key[t] = points[k] * 1e6 + (difference[k] + 500) * 1e3 + goals[k] + this.coin[k] * 0.5;
      }
      for (let t = 0; t < teams; t++) {
        let better = 0;
        for (let other = 0; other < teams; other++) if (key[other] > key[t]) better++;
        place[row + t] = better + 1;
      }
    }
    return { place, points, teams: this.count(place, points) };
  }

  count(place, points) {
    const teams = this.names.length,
      result = {};
    this.names.forEach((name, t) => {
      const places = new Array(teams).fill(0);
      let total = 0;
      for (let r = 0; r < this.runs; r++) {
        places[place[r * teams + t] - 1]++;
        total += points[r * teams + t];
      }
      const share = (from, to) => places.slice(from, to).reduce((a, b) => a + b, 0) / this.runs;
      result[name] = {
        points: total / this.runs,
        title: share(0, 1),
        topFour: share(0, 4),
        relegated: share(teams - 3, teams),
        places: places.map(n => n / this.runs),
      };
    });
    return result;
  }

  // The matches that move this team's chance the most, judged by the runs where each side won.
  biggestMatches(name, race, howMany) {
    const teams = this.names.length,
      t = this.names.indexOf(name);
    const reached = { title: p => p === 1, topFour: p => p <= 4, relegated: p => p > teams - 3 }[race];
    const chance = runs =>
      runs.filter(r => reached(this.base.place[r * teams + t])).length / Math.max(runs.length, 1);
    return this.matches
      .map(m => ({
        home: m.home,
        away: m.away,
        team: name,
        race,
        size: Math.abs(chance(m.runsWith[0]) - chance(m.runsWith[2])),
      }))
      .filter(m => m.size >= 0.01)
      .sort((a, b) => b.size - a.size)
      .slice(0, howMany);
  }
}

if (typeof module !== "undefined") module.exports = { Season };
