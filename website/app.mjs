import {
  labels,
  budgets,
  aligned,
  topChoice,
  makePack,
  selectCases,
  toy,
} from "./logic.mjs";
const $ = (id) => document.getElementById(id),
  esc = (value) =>
    String(value).replace(
      /[&<>"']/g,
      (c) =>
        ({
          "&": "&amp;",
          "<": "&lt;",
          ">": "&gt;",
          '"': "&quot;",
          "'": "&#39;",
        })[c],
    );
const pct = (v, d = 1) => (v * 100).toFixed(d) + "%",
  pp = (v) => (v > 0 ? "+" : "") + (v * 100).toFixed(2) + " pp";
let site,
  index = [],
  filtered = [],
  selected = "Mercury_7082758",
  current = null,
  position = 0,
  timer = null,
  nonce = 0,
  pack = null,
  swapped = false;
const cache = new Map(),
  reduced = matchMedia("(prefers-reduced-motion: reduce)");
function preference(key, value) {
  try {
    if (value === undefined) return localStorage.getItem("answer-orbit-" + key);
    localStorage.setItem("answer-orbit-" + key, value);
  } catch {}
  return null;
}
let motion = preference("motion") !== "off" && !reduced.matches;
function theme() {
  const dark = document.documentElement.dataset.theme === "dark";
  document.documentElement.dataset.theme = dark ? "light" : "dark";
  preference("theme", dark ? "light" : "dark");
  $("theme").textContent = dark ? "Dark theme" : "Light theme";
  $("theme").setAttribute("aria-pressed", String(!dark));
  if (current) casePlot();
  if (site) costPlot();
}
function syncMotion() {
  document.documentElement.dataset.motion = motion ? "on" : "off";
  $("motion").textContent = motion ? "Motion on" : "Motion off";
  $("motion").setAttribute("aria-pressed", String(!motion));
  if (!motion) stop();
  if (!timer)
    $("play").textContent =
      motion && !reduced.matches ? "Play 24 orders" : "Step through orders";
  preference("motion", motion ? "on" : "off");
}
function stop() {
  if (timer) clearInterval(timer);
  timer = null;
  if ($("play")) {
    $("play").textContent =
      motion && !reduced.matches ? "Play 24 orders" : "Step through orders";
    $("play").setAttribute("aria-pressed", "false");
  }
}
function table(headers, rows, caption) {
  return (
    '<div class="table-scroll"><table><caption>' +
    esc(caption) +
    "</caption><thead><tr>" +
    headers.map((h) => '<th scope="col">' + esc(h) + "</th>").join("") +
    "</tr></thead><tbody>" +
    rows
      .map(
        (row) =>
          "<tr>" +
          row
            .map((c, i) =>
              i
                ? "<td>" + esc(c) + "</td>"
                : '<th scope="row">' + esc(c) + "</th>",
            )
            .join("") +
          "</tr>",
      )
      .join("") +
    "</tbody></table></div>"
  );
}
function download(name, value) {
  const url = URL.createObjectURL(
      new Blob([JSON.stringify(value, null, 2) + "\n"], {
        type: "application/json",
      }),
    ),
    a = document.createElement("a");
  a.href = url;
  a.download = name;
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
async function json(url) {
  const response = await fetch(url, { cache: "no-cache" });
  if (!response.ok) throw Error("Saved resource returned " + response.status);
  return response.json();
}
function filters() {
  return {
    split: $("split").value,
    queue: $("queue").value,
    search: $("search").value,
  };
}
function filter() {
  stop();
  filtered = selectCases(index, filters());
  $("case-count").textContent =
    filtered.length + " of " + index.length + " questions match";
  $("empty").hidden = filtered.length > 0;
  $("case-panel").hidden = !filtered.length;
  if (!filtered.length) {
    nonce++;
    current = null;
    selected = null;
    $("case-select").replaceChildren();
    return;
  }
  $("case-select").innerHTML = filtered
    .map(
      (row) =>
        '<option value="' +
        esc(row.id) +
        '">' +
        esc(row.id + " · " + row.question.slice(0, 90)) +
        "</option>",
    )
    .join("");
  if (!filtered.some((row) => row.id === selected))
    selected =
      filtered.find((row) => row.id === "Mercury_7082758")?.id ||
      filtered[0].id;
  $("case-select").value = selected;
  choose(selected);
}
async function choose(id) {
  stop();
  selected = id;
  position = 0;
  current = null;
  for (const id of [
    "download-case",
    "play",
    "previous-order",
    "next-order",
    "reset-order",
    "order-slider",
  ])
    $(id).disabled = true;
  for (const id of ["current-answer", "gold-answer", "aggregate-answer"])
    $(id).textContent = "";
  $("case-consistency").replaceChildren();
  $("case-plot").replaceChildren();
  $("raw").textContent = "";
  $("method-case-table").replaceChildren();
  const request = ++nonce;
  $("case-panel").setAttribute("aria-busy", "true");
  $("case-heading").textContent = "Loading saved question…";
  $("case-question").textContent = "";
  $("choice-tracks").replaceChildren();
  $("order-grid").replaceChildren();
  $("case-meta").textContent = id;
  $("case-select").value = id;
  try {
    const source = index.find((row) => row.id === id);
    const data = cache.has(id)
      ? cache.get(id)
      : await json("cases/" + source.file);
    if (request !== nonce) return;
    if (
      data.id !== id ||
      data.records.length !== 24 ||
      data.choices.length !== 4
    )
      throw Error("Incomplete saved case");
    cache.set(id, data);
    current = data;
    $("case-heading").textContent =
      data.question.length <= 140 ? data.question : "Inspect this question";
    $("case-question").textContent =
      data.question.length <= 140 ? "" : data.question;
    $("case-meta").textContent =
      (data.split === "test" ? "Held-out test" : "Development") +
      " · ARC-Challenge · " +
      data.id +
      " · original source labels " +
      data.original_labels.join(", ");
    for (const id of ["play", "reset-order", "order-slider"])
      $(id).disabled = false;
    renderOrder();
    casePlot();
    caseConsistency();
    const ix = filtered.findIndex((row) => row.id === id);
    $("previous-case").disabled = ix === 0;
    $("next-case").disabled = ix === filtered.length - 1;
    $("download-case").disabled = false;
  } catch (error) {
    if (request !== nonce) return;
    current = null;
    $("case-heading").textContent = "Saved question could not be loaded";
    $("case-question").textContent =
      "Choose another question or retry this selection.";
    $("download-case").disabled = true;
    const retry = document.createElement("button");
    retry.textContent = "Retry this question";
    retry.addEventListener("click", () => choose(id));
    $("choice-tracks").replaceChildren(retry);
  } finally {
    if (request === nonce) $("case-panel").setAttribute("aria-busy", "false");
  }
}
function renderOrder() {
  if (!current) return;
  const oldValues = [...$("choice-tracks").querySelectorAll(".meter-fill")].map(
    (el) => Number(el.style.getPropertyValue("--value")),
  );
  const record = current.records[position],
    values = aligned(record),
    top = topChoice(values);
  $("order-number").textContent = position + 1 + " / 24";
  $("order-slider").value = position;
  $("order-slider").setAttribute(
    "aria-valuetext",
    "Order " + (position + 1) + " of 24",
  );
  $("previous-order").disabled = position === 0;
  $("next-order").disabled = position === 23;
  $("choice-tracks").innerHTML = current.choices
    .map(
      (text, identity) =>
        '<div class="choice-track ' +
        (identity === top ? "top-choice" : "") +
        '"><div class="choice-identity"><span class="identity-number" aria-label="Original choice ' +
        (identity + 1) +
        '" role="group">' +
        (identity + 1) +
        "</span><div><small>Original choice " +
        (identity + 1) +
        (identity === top ? " · top answer" : "") +
        "</small><p>" +
        esc(text) +
        '</p></div></div><div class="choice-measure"><span class="position-name" aria-label="Current position ' +
        "ABCD"[record.order.indexOf(identity)] +
        '" role="group">' +
        "ABCD"[record.order.indexOf(identity)] +
        '</span><div class="meter" aria-hidden="true"><div class="meter-fill" style="--value:' +
        values[identity] +
        '"></div></div><strong>' +
        pct(values[identity]) +
        "</strong></div></div>",
    )
    .join("");
  if (motion && !reduced.matches && oldValues.length === 4) {
    [...$("choice-tracks").querySelectorAll(".meter-fill")].forEach((el, i) =>
      el.animate(
        [
          { transform: "scaleX(" + oldValues[i] + ")" },
          { transform: "scaleX(" + values[i] + ")" },
        ],
        { duration: 260, easing: "cubic-bezier(.2,.8,.2,1)" },
      ),
    );
    [...$("choice-tracks").querySelectorAll(".position-name")].forEach((el) =>
      el.animate(
        [
          { opacity: 0.35, transform: "translateY(6px)" },
          { opacity: 1, transform: "translateY(0)" },
        ],
        { duration: 220 },
      ),
    );
  }
  $("current-answer").textContent = "This order: choice " + (top + 1);
  $("gold-answer").textContent =
    "Source answer key: choice " + (current.gold + 1);
  $("aggregate-answer").textContent =
    "Worst-order rule: choice " +
    (current.summary.predictions.worst_margin + 1);
  $("raw").textContent = JSON.stringify(
    { scope: "Saved native measurement; no live inference", ...record },
    null,
    2,
  );
  $("method-case-table").innerHTML = table(
    ["Method", "Selected identity", "Correct"],
    Object.keys(labels).map((method) => [
      labels[method],
      "Choice " + (current.summary.predictions[method] + 1),
      current.summary.correct[method] ? "Yes" : "No",
    ]),
    "All fixed method choices on this question",
  );
  $("order-grid").innerHTML = current.records
    .map(
      (row, i) =>
        '<button type="button" data-order="' +
        i +
        '" aria-pressed="' +
        (i === position) +
        '" aria-label="Order ' +
        (i + 1) +
        ", original choices " +
        row.order.map((v) => v + 1).join(" ") +
        ", top choice " +
        (current.summary.per_order_predictions[i] + 1) +
        '">' +
        (i + 1) +
        "<small>" +
        row.order.map((v) => v + 1).join(" ") +
        "</small></button>",
    )
    .join("");
}
function step(value) {
  stop();
  position = Math.max(0, Math.min(23, value));
  const focus = document.activeElement?.dataset.order;
  renderOrder();
  if (focus !== undefined)
    $("order-grid")
      .querySelector('[data-order="' + position + '"]')
      ?.focus({ preventScroll: true });
}
function play() {
  if (timer) {
    stop();
    return;
  }
  if (!current) return;
  if (!motion || reduced.matches) {
    step(position === 23 ? 0 : position + 1);
    return;
  }
  if (position === 23) position = 0;
  $("play").textContent = "Pause playback";
  $("play").setAttribute("aria-pressed", "true");
  timer = setInterval(() => {
    position++;
    renderOrder();
    if (position >= 23) stop();
  }, 900);
}
function colors() {
  const dark = document.documentElement.dataset.theme === "dark";
  return dark
    ? ["#a6c7e0", "#efb4a8", "#c1d5b4", "#e1d0a3"]
    : ["#305e83", "#8b463c", "#536c47", "#756033"];
}
function casePlot() {
  if (!current) return;
  const c = colors();
  let svg =
    '<svg viewBox="0 0 640 280" role="img" aria-label="Choice probabilities across all 24 saved orders, zero to 100 percent"><g fill="none" stroke="#91a4ad">';
  for (let y = 0; y <= 100; y += 25)
    svg += '<path d="M48 ' + (230 - y * 2) + 'H620" opacity=".4"/>';
  svg +=
    '</g><g fill="currentColor" font-size="12"><text x="8" y="32">100%</text><text x="20" y="234">0%</text><text x="48" y="258">Order 1</text><text x="560" y="258">Order 24</text></g>';
  for (let identity = 0; identity < 4; identity++) {
    const points = current.records.map((row, i) => [
      48 + (i * 572) / 23,
      230 - aligned(row)[identity] * 200,
    ]);
    svg +=
      '<polyline fill="none" stroke="' +
      c[identity] +
      '" stroke-width="2" points="' +
      points.map((p) => p.join(",")).join(" ") +
      '"/>' +
      points
        .map(
          ([x, y]) =>
            '<circle cx="' +
            x +
            '" cy="' +
            y +
            '" r="2.5" fill="' +
            c[identity] +
            '"/>',
        )
        .join("");
  }
  svg +=
    '</svg><p class="small">' +
    c
      .map(
        (color, i) =>
          '<span style="color:' + color + '">Choice ' + (i + 1) + "</span>",
      )
      .join(" · ") +
    "</p><details><summary>Read every order probability</summary>" +
    table(
      ["Order", "Choice 1", "Choice 2", "Choice 3", "Choice 4"],
      current.records.map((r, i) => [
        i + 1,
        ...aligned(r).map((v) => pct(v, 3)),
      ]),
      "Four-way normalized probabilities, mapped to original identities",
    ) +
    "</details>";
  $("case-plot").innerHTML = svg;
}
function caseConsistency() {
  const audit = current.summary.order_audit,
    pairs = current.summary.pair_audit;
  $("case-consistency").innerHTML = [
    [
      "Exact answer matches original",
      audit.exact_answer_matches_original + " / 24",
    ],
    [
      "Correctness matches original",
      audit.correctness_matches_original + " / 24",
    ],
    [
      "Both wrong, different answer",
      audit.both_wrong_but_answer_changed + " / 24",
    ],
    ["Correct orders", audit.order_correct + " / 24"],
    ["Top-choice entropy", pairs.top_choice_entropy_bits.toFixed(3) + " bits"],
  ]
    .map(
      ([label, value]) =>
        '<div class="comparison-row"><span>' +
        label +
        "</span><strong>" +
        value +
        "</strong></div>",
    )
    .join("");
}
function costPlot() {
  if (!site) return;
  const c = colors();
  let svg =
    '<svg viewBox="0 0 600 330" role="img" aria-label="Held-out accuracy versus required model forwards, zero to 100 percent"><g fill="none" stroke="#91a4ad">';
  for (let y = 0; y <= 100; y += 25)
    svg += '<path d="M55 ' + (270 - y * 2.2) + 'H560" opacity=".5"/>';
  svg +=
    '</g><g fill="currentColor" font-size="12"><text x="10" y="54">100%</text><text x="24" y="274">0%</text><text x="55" y="294">1 call</text><text x="160" y="294">4 calls</text><text x="485" y="294">24 calls</text></g>';
  const positions = { 1: 75, 4: 185, 24: 520 };
  Object.entries(site.correct_counts.test).forEach(([method, n], i) => {
    const x = positions[budgets[method]],
      y = 270 - (n / 160) * 220;
    svg +=
      '<circle cx="' +
      x +
      '" cy="' +
      y +
      '" r="' +
      (method === "worst_margin" ? 7 : 4) +
      '" fill="' +
      (method === "worst_margin" ? c[1] : c[0]) +
      '" stroke="' +
      (method === "worst_margin" ? c[1] : c[0]) +
      '"><title>' +
      esc(labels[method] + ": " + n + "/160 at " + budgets[method] + " calls") +
      "</title></circle>";
  });
  svg += "</svg>";
  $("cost-plot").innerHTML = svg;
}
function results() {
  const primary = site.primary;
  $("gain").textContent = pp(primary.gain);
  $("primary-status").textContent = primary.target_met
    ? "The prespecified target was met."
    : "The prespecified target was missed.";
  $("interval").textContent =
    "95% paired interval: " +
    pp(primary.interval95[0]) +
    " to " +
    pp(primary.interval95[1]);
  $("primary-copy").textContent =
    "Worst-order margin versus " +
    primary.strongest_controls.map((m) => labels[m]).join(" / ") +
    ", the strongest fixed control" +
    (primary.strongest_controls.length > 1 ? "s" : "") +
    " on this test subset.";
  $("method-chart").innerHTML = Object.entries(site.correct_counts.test)
    .map(
      ([method, n]) =>
        '<div class="method-row ' +
        (method === "worst_margin" ? "proposed" : "") +
        '"><div class="method-label"><span>' +
        labels[method] +
        "</span><span>" +
        n +
        "/160 · " +
        pct(n / 160) +
        '</span></div><div class="method-bar" aria-hidden="true"><span style="--value:' +
        n / 160 +
        '"></span></div></div>',
    )
    .join("");
  $("method-table").innerHTML = table(
    ["Method", "Development", "Test", "Calls / question"],
    Object.keys(labels).map((m) => [
      labels[m],
      site.correct_counts.development[m] + "/80",
      site.correct_counts.test[m] + "/160",
      budgets[m],
    ]),
    "All fixed aggregators; development is diagnostic, with no method tuning",
  );
  const a = site.pair_totals;
  $("agreement").innerHTML = [
    ["Exact answer agreement", a.exact_answer_agreement],
    ["Correctness agreement", a.correctness_agreement],
    ["Both wrong, different answer", a.both_wrong_different_answer],
  ]
    .map(
      ([name, count]) =>
        '<div class="comparison-row"><span>' +
        name +
        "</span><strong>" +
        pct(count / a.denominator) +
        '</strong></div><p class="small">' +
        count +
        " / " +
        a.denominator +
        " order pairs</p>",
    )
    .join("");
  $("transition").innerHTML =
    '<div class="matrix">' +
    [
      ["Both correct", "both_correct"],
      ["Wrong → correct", "wrong_to_correct"],
      ["Correct → wrong", "correct_to_wrong"],
      ["Both wrong", "both_wrong"],
    ]
      .map(
        ([name, key]) =>
          "<div><span>" +
          name +
          "</span><strong>" +
          site.transitions[key] +
          "</strong></div>",
      )
      .join("") +
    "</div>";
  $("published-table").innerHTML = table(
    [
      "Published comparison",
      "Both wrong",
      "Wrong → right",
      "Right → wrong",
      "Both right",
    ],
    [
      ["Fidelity", ...site.published.fidelity.transitions.flat()],
      ["Resistance", ...site.published.resistance.transitions.flat()],
    ],
    "Published binary-vector transitions; left vector is clean typo, right is clean vanilla or contaminated typo",
  );
  $("validation-note").textContent =
    "The sealed run contains " +
    site.costs.source_calls +
    " source calls and " +
    site.costs.recheck_calls +
    " independent source repeats. Two retained authored preflight passes add " +
    site.costs.fixture_calls +
    " calls. Total native forward API calls: " +
    site.costs.total_calls +
    ". Shared-machine timing is observational.";
  costPlot();
}
function toyRender() {
  const value = toy(swapped);
  $("toy").innerHTML =
    table(
      ["Question", "System one", "System two"],
      value.first.map((v, i) => [
        "Fictional question " + (i + 1),
        v ? "Correct" : "Wrong",
        value.second[i] ? "Correct" : "Wrong",
      ]),
      "Both systems have 50% accuracy",
    ) +
    '<div class="comparison-row"><span>Question-wise correctness matches</span><strong>' +
    value.correctnessMatches +
    " / 2</strong></div>";
  $("swap-toy").setAttribute("aria-pressed", String(swapped));
}
function bind() {
  const on = (id, event, fn) =>
    $(id)?.addEventListener(event, (value) => {
      if ($("ui-content")?.isContentEditable) return;
      fn(value);
    });
  on("theme", "click", theme);
  on("motion", "click", () => {
    motion = !motion;
    syncMotion();
  });
  on("hero-replay", "click", () => {
    if (!motion || reduced.matches) return;
    document
      .querySelectorAll(".hero-traveler animateMotion")
      .forEach((animation, i) => animation.beginElementAt(i * 0.12));
  });
  on("search", "input", filter);
  on("split", "change", filter);
  on("queue", "change", filter);
  on("clear", "click", () => {
    $("search").value = "";
    $("queue").value = "all";
    $("split").value = "test";
    filter();
  });
  on("case-select", "change", () => choose($("case-select").value));
  on("previous-case", "click", () =>
    choose(filtered[filtered.findIndex((r) => r.id === selected) - 1].id),
  );
  on("next-case", "click", () =>
    choose(filtered[filtered.findIndex((r) => r.id === selected) + 1].id),
  );
  on("download-case", "click", () => {
    if (current) download("answer-orbit-" + current.id + ".json", current);
  });
  on("previous-order", "click", () => step(position - 1));
  on("next-order", "click", () => step(position + 1));
  on("reset-order", "click", () => step(0));
  on("play", "click", play);
  on("order-slider", "input", () => step(Number($("order-slider").value)));
  on("order-grid", "click", (event) => {
    const button = event.target.closest("[data-order]");
    if (button) step(Number(button.dataset.order));
  });
  on("swap-toy", "click", () => {
    swapped = !swapped;
    toyRender();
  });
  on("pack-form", "submit", (event) => {
    event.preventDefault();
    try {
      pack = makePack(
        $("pack-question").value,
        [0, 1, 2, 3].map((i) => $("pack-" + i).value),
      );
      $("pack-status").textContent =
        "24 structural orders built. No model was called.";
      $("pack-download").disabled = false;
      $("pack-preview").innerHTML = table(
        ["Order", "Position A", "B", "C", "D"],
        pack.orders
          .slice(0, 4)
          .map((r, i) => [i + 1, ...r.order.map((v) => "Choice " + (v + 1))]),
        "First four of 24 identity mappings",
      );
    } catch (error) {
      pack = null;
      $("pack-download").disabled = true;
      $("pack-status").textContent = error.message;
      $("pack-preview").replaceChildren();
    }
  });
  for (const field of ["pack-question", "pack-0", "pack-1", "pack-2", "pack-3"])
    on(field, "input", () => {
      pack = null;
      $("pack-download").disabled = true;
      $("pack-status").textContent =
        "Text changed. Build the 24 orders again before exporting.";
    });
  on("pack-download", "click", () => {
    if (pack) download("answer-orbit-structural-pack.json", pack);
  });
  on("retry", "click", load);
  toyRender();
  syncMotion();
  if (
    preference("theme") === "dark" &&
    document.documentElement.dataset.theme !== "dark"
  )
    theme();
}
async function load() {
  try {
    $("load-error").hidden = true;
    $("load-state").hidden = false;
    const [summary, items] = await Promise.all([
      json("site.json"),
      json("cases/index.json"),
    ]);
    if (
      summary.schema !== "answer-orbit/site-v1" ||
      items.length !== 240 ||
      !summary.validation.passed
    )
      throw Error("Incomplete validated study");
    site = summary;
    index = items;
    results();
    filter();
    $("load-state").hidden = true;
  } catch (error) {
    $("load-state").hidden = true;
    $("load-error").hidden = false;
  }
}
document.addEventListener("visibilitychange", () => {
  if (document.hidden) stop();
});
document.addEventListener("focusin", (event) => {
  if (timer && event.target.id !== "play") stop();
});
reduced.addEventListener("change", () => {
  if (reduced.matches) {
    motion = false;
    syncMotion();
  }
});
document.addEventListener("ui-content-restored", () => {
  stop();
  bind();
  if (site) {
    results();
    filter();
  }
});
document.addEventListener("click", (event) => {
  if (event.target.closest("#edit-btn")) stop();
});
bind();
load();
