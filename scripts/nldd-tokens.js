#!/usr/bin/env node

/**
 * Genereert assets/css/nldd-primitives.css uit het NLDD Designsysteem.
 *
 * Neemt de kleurschalen en de typografieschaal (font-size, line-height)
 * over die de site gebruikt en voegt een eigen
 * neutral-schaal toe: dezelfde lichtheid en tint als het grijs van NLDD's
 * standaardthema (lintblauw-neutral),
 * maar met meer verzadiging aan de donkere kant, zodat de donkere
 * achtergrond blauw blijft in plaats van grijs.
 *
 * Gebruik: just nldd
 */

import { readFileSync, writeFileSync } from "node:fs";
import { join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const ROOT = resolve(import.meta.dirname, "..");
// theme-base bevat de typografie en de huisstijlkleuren; de schalen hebben een eigen export
const VARIABLES = fileURLToPath(import.meta.resolve("@nldd/design-system/styles/theme-base"));
const PALETTES = ["accent", "neutral"].map((name) =>
  fileURLToPath(import.meta.resolve(`@nldd/design-system/styles/colors/${name}`)),
);
const OUTPUT = join(ROOT, "assets", "css", "nldd-primitives.css");

// Schalen die één op één worden overgenomen
const SCALES = ["lintblauw-neutral", "lintblauw", "oranje", "groen", "rood", "violet", "donkergeel"];

// Functionele aliassen, zelfde koppeling als in NLDD's theme-base.css
const ALIASES = { accent: "lintblauw", success: "groen", warning: "oranje", critical: "rood", mark: "donkergeel" };

// Neutral: lintblauw-neutral met minimaal deze chroma zodra de lichtheid onder
// de grens zit. Boven de grens blijft die schaal ongewijzigd, zodat
// papierwit en lichte tekst neutraal blijven.
const NEUTRAL_BASE = "lintblauw-neutral";
const NEUTRAL_MIN_CHROMA = 0.042;
const NEUTRAL_LIGHTNESS_LIMIT = 0.56;

function parsePalettes(css) {
  const scales = {};
  const re = /--primitives-color-([a-z-]+)-(\d+):\s*([^;]+);/g;
  for (const [, scale, step, value] of css.matchAll(re)) {
    (scales[scale] ??= {})[Number(step)] = value.trim();
  }
  return scales;
}

// Exacte huisstijlkleuren (niet themagevoelig), zoals NLDD ze meelevert
function parseReferences(css) {
  const refs = {};
  const re = /--primitives-color-reference-([a-z]+):\s*([^;]+);/g;
  for (const [, name, value] of css.matchAll(re)) {
    if (SCALES.includes(name)) refs[name] = value.trim();
  }
  return refs;
}

// Typografieschaal: font-size- en line-height-stappen, niet themagevoelig
function parseTypography(css) {
  const typography = [];
  const re = /--primitives-(font-size-\d+|line-height-[a-z]+):\s*([^;]+);/g;
  for (const [, name, value] of css.matchAll(re)) typography.push([name, value.trim()]);
  return typography;
}

function boostChroma(value) {
  return value.replace(/oklch\(([\d.]+)\s+([\d.]+)\s+([\d.]+)\)/g, (m, l, c, h) => {
    const L = Number(l);
    const C = Number(c);
    if (L > NEUTRAL_LIGHTNESS_LIMIT || C === 0 || C >= NEUTRAL_MIN_CHROMA) return m;
    return `oklch(${l} ${NEUTRAL_MIN_CHROMA.toFixed(3)} ${h})`;
  });
}

function buildCSS(scales, references = {}, typography = []) {
  const lines = [
    "/* Gegenereerd door scripts/nldd-tokens.js uit @nldd/design-system.",
    "   Niet handmatig bewerken: draai `just nldd`. */",
    "",
    ":root {",
    "  /* exacte huisstijlkleuren, niet themagevoelig */",
  ];
  for (const [name, value] of Object.entries(references)) {
    lines.push(`  --primitives-color-reference-${name}: ${value};`);
  }
  lines.push("");
  for (const scale of SCALES) {
    const steps = scales[scale];
    if (!steps) throw new Error(`Schaal "${scale}" niet gevonden in ${PALETTES.join(" of ")}`);
    lines.push(`  /* ${scale} */`);
    for (const step of Object.keys(steps).map(Number).sort((a, b) => a - b)) {
      lines.push(`  --primitives-color-${scale}-${step}: ${steps[step]};`);
    }
    lines.push("");
  }
  lines.push(`  /* neutral: ${NEUTRAL_BASE} met chroma >= ${NEUTRAL_MIN_CHROMA} onder lichtheid ${NEUTRAL_LIGHTNESS_LIMIT} */`);
  const base = scales[NEUTRAL_BASE];
  for (const step of Object.keys(base).map(Number).sort((a, b) => a - b)) {
    lines.push(`  --primitives-color-neutral-${step}: ${boostChroma(base[step])};`);
  }
  lines.push("");
  lines.push("  /* functionele aliassen zoals in NLDD */");
  for (const [alias, scale] of Object.entries(ALIASES)) {
    for (const step of Object.keys(scales[scale]).map(Number).sort((a, b) => a - b)) {
      lines.push(`  --primitives-color-${alias}-${step}: var(--primitives-color-${scale}-${step});`);
    }
  }
  if (typography.length) {
    lines.push("");
    lines.push("  /* typografie */");
    for (const [name, value] of typography) lines.push(`  --primitives-${name}: ${value};`);
  }
  lines.push("}", "");
  return lines.join("\n");
}

// Pad -> inhoud, zodat de test kan vergelijken zonder te schrijven
function generate() {
  const variables = readFileSync(VARIABLES, "utf-8");
  const scales = parsePalettes(PALETTES.map((path) => readFileSync(path, "utf-8")).join("\n"));
  return { [OUTPUT]: buildCSS(scales, parseReferences(variables), parseTypography(variables)) };
}

export { parsePalettes, parseReferences, parseTypography, boostChroma, buildCSS, generate };

const isCLI = process.argv[1] && resolve(process.argv[1]) === resolve(import.meta.dirname, "nldd-tokens.js");

if (isCLI) {
  for (const [path, content] of Object.entries(generate())) {
    writeFileSync(path, content);
    console.log(`Geschreven: ${path}`);
  }
}
