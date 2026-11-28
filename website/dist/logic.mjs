export const labels = {
  original: "Original order",
  cyclic_mean: "Four-cycle mean",
  mean_probability: "Probability mean",
  mean_log_probability: "Geometric mean",
  plurality: "Plurality vote",
  mean_margin: "Mean margin",
  median_log_probability: "Median log probability",
  worst_margin: "Worst-order margin",
};
export const budgets = {
  original: 1,
  cyclic_mean: 4,
  mean_probability: 24,
  mean_log_probability: 24,
  plurality: 24,
  mean_margin: 24,
  median_log_probability: 24,
  worst_margin: 24,
};
export function orders(items) {
  if (!items.length) return [[]];
  return items.flatMap((item, i) =>
    orders(items.filter((_, j) => j !== i)).map((rest) => [item, ...rest]),
  );
}
export const allOrders = orders([0, 1, 2, 3]);
export function probabilities(logits) {
  if (logits.length !== 4 || logits.some((v) => !Number.isFinite(v)))
    throw Error("Four finite logits required");
  const top = Math.max(...logits),
    exps = logits.map((v) => Math.exp(v - top)),
    sum = exps.reduce((a, b) => a + b, 0);
  return exps.map((v) => v / sum);
}
export function aligned(record) {
  const p = probabilities(record.logits);
  if (
    new Set(record.order).size !== 4 ||
    record.order.some((v) => !Number.isInteger(v) || v < 0 || v > 3)
  )
    throw Error("Invalid original choice identities");
  return [0, 1, 2, 3].map((i) => p[record.order.indexOf(i)]);
}
export function topChoice(values) {
  return values.reduce((best, v, i) => (v > values[best] ? i : best), 0);
}
export function makePack(question, choices) {
  if (
    typeof question !== "string" ||
    !question.trim() ||
    choices.length !== 4 ||
    choices.some((c) => typeof c !== "string" || !c.trim())
  )
    throw Error("Add a question and four nonempty choices.");
  const clean = choices.map((c) => c.trim());
  if (
    new Set(clean.map((c) => c.toLowerCase().replace(/\s+/g, " "))).size !== 4
  )
    throw Error("Give each choice different text.");
  const special = /<\|[^>]*\|>|\[INST\]|\[\/INST\]/i;
  if (special.test(question) || clean.some((c) => special.test(c)))
    throw Error("Remove model control markers before creating the pack.");
  return {
    schema: "answer-orbit/structural-pack-v1",
    question: question.trim(),
    choices: clean.map((text, identity) => ({ identity, text })),
    orders: allOrders.map((order) => ({
      order,
      positions: order.map((identity, position) => ({
        position: "ABCD"[position],
        identity,
        text: clean[identity],
      })),
    })),
    scope:
      "Structural identity mapping only; no model execution, source-label inference or semantic-equivalence certificate.",
  };
}
export function selectCases(
  index,
  { split = "test", queue = "all", search = "" },
) {
  const term = search.trim().toLowerCase();
  return index.filter(
    (row) =>
      (split === "all" || row.split === split) &&
      (queue === "all" ||
        (queue === "unstable" && row.exact_matches < 24) ||
        (queue === "fixed" && row.exact_matches === 24) ||
        (queue === "different" && row.proposed !== row.mean)) &&
      (row.id + " " + row.question).toLowerCase().includes(term),
  );
}
export function toy(swapped) {
  return {
    first: [1, 0],
    second: swapped ? [0, 1] : [1, 0],
    accuracy: [0.5, 0.5],
    correctnessMatches: swapped ? 0 : 2,
    n: 2,
  };
}
