// Shared state and small tools used by every other file.

const $ = id => document.getElementById(id);
const RACES = { title: "Win the league", topFour: "Top four", relegated: "Relegated" };
const RACE_NAMES = { title: "title chance", topFour: "top-four chance", relegated: "relegation chance" };

let data, season;
let chosen = {}; // results the visitor picked: {"Arsenal|Chelsea": "draw"}
let changed = null; // the replayed season, or null when nothing is picked
let race = "title"; // which chance a phone shows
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
  const [r, g, b] = rgb.map(c => ((c /= 255) <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4));
  const light = 0.2126 * r + 0.7152 * g + 0.0722 * b;
  return { background: `rgb(${rgb.map(Math.round)})`, color: light > 0.179 ? "#000" : "#fff" };
}

// The published forecast, plus whatever the visitor's picks changed.
function now(team, played = changed) {
  if (!played) return team;
  const before = season.base.teams[team.name],
    after = played.teams[team.name];
  const shift = (value, a, b) => Math.min(1, Math.max(0, value + b - a));
  const result = {
    points: team.points + after.points - before.points,
    places: team.places.map((p, i) => shift(p, before.places[i], after.places[i])),
  };
  for (const r in RACES) result[r] = shift(team[r], before[r], after[r]);
  return result;
}
