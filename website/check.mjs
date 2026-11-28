import assert from "node:assert/strict";
import fs from "node:fs";
import {
  aligned,
  allOrders,
  labels,
  budgets,
  makePack,
  selectCases,
  toy,
  topChoice,
} from "./logic.mjs";
const root = new URL("./dist/", import.meta.url),
  read = (name) => JSON.parse(fs.readFileSync(new URL(name, root), "utf8"));
const index = read("cases/index.json"),
  site = read("site.json");
assert.equal(index.length, 240);
assert.equal(new Set(index.map((r) => r.id)).size, 240);
assert.equal(allOrders.length, 24);
assert.equal(new Set(allOrders.map((r) => r.join(""))).size, 24);
const counts = {
  development: Object.fromEntries(Object.keys(labels).map((k) => [k, 0])),
  test: Object.fromEntries(Object.keys(labels).map((k) => [k, 0])),
};
let native = 0,
  changes = 0;
for (const item of index) {
  const actual = read("cases/" + item.file);
  assert.equal(actual.id, item.id);
  assert.equal(actual.records.length, 24);
  assert.equal(new Set(actual.records.map((r) => r.order.join(""))).size, 24);
  let matches = 0;
  for (const [i, record] of actual.records.entries()) {
    const p = aligned(record);
    assert.ok(Math.abs(p.reduce((a, b) => a + b, 0) - 1) < 1e-12);
    assert.equal(topChoice(p), actual.summary.per_order_predictions[i]);
    matches += Number(topChoice(p) === actual.summary.per_order_predictions[0]);
    native++;
  }
  assert.equal(matches, item.exact_matches);
  for (const method of Object.keys(labels)) {
    assert.equal(
      actual.summary.correct[method],
      Number(actual.summary.predictions[method] === actual.gold),
    );
    counts[actual.split][method] += actual.summary.correct[method];
  }
  changes += Number(matches < 24);
}
assert.deepEqual(counts, site.correct_counts);
assert.equal(native, 5760);
assert.equal(
  site.primary.gain,
  (counts.test.worst_margin -
    Math.max(...site.primary.controls.map((m) => counts.test[m]))) /
    160,
);
assert.equal(site.costs.total_calls, 5800);
assert.equal(selectCases(index, { split: "test" }).length, 160);
assert.equal(selectCases(index, { split: "development" }).length, 80);
assert.equal(
  selectCases(index, { split: "all", search: "impossible-source-id-xyz" })
    .length,
  0,
);
assert.equal(
  selectCases(index, { split: "all", queue: "unstable" }).length,
  changes,
);
assert.equal(budgets.original, 1);
assert.equal(budgets.cyclic_mean, 4);
assert.equal(budgets.worst_margin, 24);
const pack = makePack("Pick a shape", [
  "circle",
  "triangle",
  "square",
  "pentagon",
]);
assert.equal(pack.orders.length, 24);
for (const order of pack.orders)
  for (const position of order.positions)
    assert.equal(position.text, pack.choices[position.identity].text);
assert.throws(() => makePack("Question", ["a", " A ", "c", "d"]));
assert.throws(() => makePack("<|im_start|>", ["a", "b", "c", "d"]));
assert.equal(toy(false).correctnessMatches, 2);
assert.equal(toy(true).correctnessMatches, 0);
assert.deepEqual(toy(false).accuracy, toy(true).accuracy);
const html = fs.readFileSync(new URL("index.html", root), "utf8");
for (const id of [
  "ui-content",
  "ui-page-styles",
  "ui-edit-bar",
  "ui-editor-modal",
  "ui-toolbar",
])
  assert.ok(html.includes('id="' + id + '"'));
assert.ok(!html.includes("/* PAGE_STYLES */"));
assert.ok(!html.includes("<!-- EDITOR -->"));
assert.ok(!html.includes("<!-- HERO_SVG -->"));
assert.equal((html.match(/<h1\b/g) || []).length, 1);
assert.ok(!/\/Users\/|hf_[A-Za-z0-9]{20}|gh[pousr]_[A-Za-z0-9]{20}/.test(html));
console.log(
  JSON.stringify({
    passed: true,
    case_files: 240,
    per_order_native_rows: native,
    method_correctness_counts: 1920,
    pack_mappings: 96,
    scope:
      "Independent shipped probability/identity/counts checks, all filters and authored pack/illustration fixtures; no browser or spoken-reader claim.",
  }),
);
