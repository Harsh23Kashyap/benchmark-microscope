(() => {
  "use strict";
  const budgets = [26, 52, 103];
  const taskNames = ["BoolQ", "IMDB", "TruthfulQA", "Wikifact"];
  const methods = [
    "random",
    "stratified",
    "pooled-cat",
    "task-cat",
    "weighted-cat",
    "coverage-cat",
  ];
  const state = {
    model: "",
    method: "coverage-cat",
    mixture: "uniform",
    budget: 103,
    seed: 20261128,
    provider: "all",
    search: "",
  };
  const motion = matchMedia("(prefers-reduced-motion: reduce)");
  let data;
  let cases;
  let sequences;
  let timer;
  let progress = 0;
  let observer;
  const get = (id) => document.getElementById(id);
  const escape = (value) =>
    String(value).replace(
      /[&<>"']/g,
      (character) =>
        ({
          "&": "&amp;",
          "<": "&lt;",
          ">": "&gt;",
          '"': "&quot;",
          "'": "&#39;",
        })[character],
    );
  const percent = (value) => `${(value * 100).toFixed(1)}%`;
  const points = (value) => `${(value * 100).toFixed(2)} pp`;
  const key = (model, seed, method, mixture, budget) =>
    JSON.stringify([model, seed, method, mixture, budget]);
  const current = () =>
    cases.get(
      key(state.model, state.seed, state.method, state.mixture, state.budget),
    );
  const sequence = () =>
    sequences
      .get(key(state.model, state.seed, state.method, state.mixture))
      .slice(0, state.budget);

  function syncFontScale() {
    const scale =
      parseFloat(
        document.documentElement.style.getPropertyValue("--font-scale"),
      ) || 1;
    document.body.dataset.largeType = String(scale >= 1.8);
  }

  function syncTheme() {
    const dark = document.documentElement.dataset.theme === "dark";
    const button = get("theme-toggle");
    if (button) {
      button.setAttribute("aria-pressed", String(dark));
      button.textContent = dark ? "Light theme" : "Dark theme";
    }
  }

  function setReady(ready) {
    get("run-controls").disabled = !ready;
    get("model-search").disabled = !ready;
    document
      .querySelectorAll("[data-provider], [data-model]")
      .forEach((button) => (button.disabled = !ready));
    get("replay-sampling").disabled = !ready;
    get("pause-sampling").disabled = true;
  }

  function filterModels() {
    const search = state.search.trim().toLowerCase();
    const visible = data.models.filter(
      (model) =>
        (state.provider === "all" || model.split("/")[0] === state.provider) &&
        model.toLowerCase().includes(search),
    );
    get("model-list").innerHTML = visible
      .map(
        (model) =>
          `<li><button type="button" data-model="${escape(model)}" aria-pressed="${model === state.model}">${escape(model.split("/")[1])}<small>${escape(model.split("/")[0])}</small></button></li>`,
      )
      .join("");
    get("model-count").textContent = `${visible.length} of 9 models`;
    get("empty-models").hidden = visible.length !== 0;
    document
      .querySelectorAll("[data-provider]")
      .forEach((button) =>
        button.setAttribute(
          "aria-pressed",
          String(button.dataset.provider === state.provider),
        ),
      );
  }

  function measurement(row) {
    const interval = row.interval;
    const intervalLine = interval
      ? `<span class="interval-line" style="--from:${interval[0] * 100}%;--to:${interval[1] * 100}%"></span>`
      : "";
    let note = interval
      ? `Approximate interval ${percent(interval[0])}–${percent(interval[1])}. The 256-item reference ${row.covered ? "falls inside" : "falls outside"} it.`
      : "No interval is supplied for this random control";
    if (
      interval &&
      !row.covered &&
      interval.some((bound) => percent(bound) === percent(row.reference))
    ) {
      note +=
        " Rounded boundary values can look equal; coverage uses the full saved precision.";
    }
    return `<dl class="measurement-values"><div><dt>Saved ${row.budget}-query estimate</dt><dd class="estimate">${percent(row.estimate)}</dd></div><div><dt><span class="reference-mark" aria-hidden="true"></span>256-item reference</dt><dd>${percent(row.reference)}</dd></div></dl><div class="score-ruler" role="img" aria-label="Estimated score ${percent(row.estimate)} and 256-item reference ${percent(row.reference)}">${intervalLine}<span class="reference-tick" style="--at:${row.reference * 100}%"></span><span class="estimate-dot" style="--at:${row.estimate * 100}%"></span></div><div class="ruler-ends" aria-hidden="true"><span>0%</span><span>100%</span></div><div class="measurement-foot"><span>Absolute score error</span><strong>${points(row.absolute_error)}</strong></div><p class="interval-note">${note}</p>`;
  }

  function matrix(asked) {
    const selected = new Set(asked);
    const answers = data.answers[state.model];
    return taskNames
      .map((name, task) => {
        let marks = "";
        for (let number = 0; number < 64; number++) {
          const item = task * 64 + number;
          const x = 5 + (number % 16) * 11;
          const y = 7 + Math.floor(number / 16) * 12;
          marks += `<rect x="${x - 2.5}" y="${y - 2.5}" width="5" height="5" fill="none" stroke="var(--border)" stroke-width=".8"/>`;
          if (selected.has(item)) {
            const shape = answers[item]
              ? `<rect x="${x - 3}" y="${y - 3}" width="6" height="6" fill="var(--ink)"/>`
              : `<path d="M${x - 3},${y - 3}l6,6m-6,0l6,-6" stroke="var(--ink)" stroke-width="1.4"/>`;
            marks += `<g class="question-mark" data-item="${item}">${shape}</g>`;
          }
        }
        const count = asked.filter(
          (item) => Math.floor(item / 64) === task,
        ).length;
        return `<div class="sampling-panel"><p class="sampling-panel-label"><span>${name}</span><span data-task-count="${task}">${count} / 64</span></p><svg class="sampling-svg" viewBox="0 0 176 50" role="img" aria-label="${name}: ${count} of 64 questions queried">${marks}</svg></div>`;
      })
      .join("");
  }

  function renderTaskTable(row) {
    get("task-summary").innerHTML = taskNames
      .map(
        (name, task) =>
          `<div><dt>${name}</dt><dd>${row.task_estimates[task] === null ? "50% fallback" : percent(row.task_estimates[task])}<small>${percent(row.task_reference[task])} reference</small></dd></div>`,
      )
      .join("");
    get("run-table").innerHTML = taskNames
      .map(
        (name, task) =>
          `<tr><th scope="row">${name}</th><td>${row.task_counts[task]} / 64</td><td>${row.task_estimates[task] === null ? "50% fallback: no queried item" : percent(row.task_estimates[task])}</td><td>${percent(row.task_reference[task])}</td><td>${points(row.task_errors[task])}</td></tr>`,
      )
      .join("");
  }

  function chart() {
    const rows = data.comparisons.filter(
      (row) => row.mixture === state.mixture,
    );
    const maximum = Math.max(
      5,
      Math.ceil(Math.max(...rows.map((row) => row.mae * 100)) / 5) * 5,
    );
    let shapes = [0, 120, 240]
      .map(
        (y) => `<path d="M0,${y}H600" stroke="var(--line)" stroke-width="1"/>`,
      )
      .join("");
    methods.forEach((method, number) => {
      const values = rows
        .filter((row) => row.method === method)
        .sort((a, b) => a.budget - b.budget);
      const coordinates = values.map((row) => [
        (600 * (row.budget - 26)) / 77,
        240 * (1 - (row.mae * 100) / maximum),
      ]);
      const accent = method === "coverage-cat";
      const selectedControl = method === data.primary.control;
      const color = accent
        ? "var(--accent)"
        : selectedControl
          ? "var(--ink)"
          : "var(--muted)";
      const dash =
        accent || selectedControl
          ? ""
          : ["3 4", "8 4", "2 3", "10 3 2 3", "6 3"][number % 5];
      shapes += `<polyline points="${coordinates.map((point) => point.join(",")).join(" ")}" fill="none" stroke="${color}" stroke-width="${accent || selectedControl ? 3 : 1.5}" stroke-dasharray="${dash}"/>`;
      shapes += coordinates
        .map(([x, y]) => `<circle cx="${x}" cy="${y}" r="3" fill="${color}"/>`)
        .join("");
    });
    get("comparison-plot").innerHTML =
      `<div class="chart-y-labels" aria-hidden="true"><span>${maximum}</span><span>${maximum / 2}</span><span>0</span></div><svg viewBox="0 0 600 240" preserveAspectRatio="none" role="img" aria-label="Mean absolute score error for six methods at 26, 52 and 103 queries. Read the values in the comparison table.">${shapes}</svg>`;
    const mixtureLabel =
      state.mixture === "uniform"
        ? "Uniform task priorities"
        : `${taskNames[Number(state.mixture.split("-")[1])]} contributes 70%`;
    get("comparison-mixture").textContent =
      `${mixtureLabel} · absolute score error in percentage points`;
    const selected = rows.filter((row) => row.budget === state.budget);
    get("comparison-table").innerHTML = selected
      .map(
        (row) =>
          `<tr><th scope="row">${escape(data.method_labels[row.method])}</th><td>${points(row.mae)}</td><td>${points(row.mean_worst_task_error)}</td><td>${row.interval_coverage === null ? "Not supplied" : percent(row.interval_coverage)}</td><td>${row.mean_spearman === null ? "Undefined" : row.mean_spearman.toFixed(3)}</td></tr>`,
      )
      .join("");
  }

  function cancelSampling() {
    clearInterval(timer);
    timer = undefined;
    get("pause-sampling").disabled = true;
    get("pause-sampling").textContent = "Pause";
  }

  function pauseSampling() {
    if (!timer) return;
    clearInterval(timer);
    timer = undefined;
    get("pause-sampling").textContent = "Resume";
    get("sampling-progress").textContent =
      `Paused at ${progress} / ${state.budget} queried marks. The displayed estimate is the saved terminal value.`;
  }

  function finishSampling() {
    cancelSampling();
    get("sampling-progress").textContent =
      `Replay complete: ${state.budget} / ${state.budget} queried marks. The estimate above is the saved ${state.budget}-query value.`;
  }

  function tickSampling() {
    const asked = sequence();
    const item = asked[progress];
    document.querySelector(`[data-item="${item}"]`).classList.remove("waiting");
    progress++;
    taskNames.forEach((_, task) => {
      const count = asked
        .slice(0, progress)
        .filter((value) => Math.floor(value / 64) === task).length;
      document.querySelector(`[data-task-count="${task}"]`).textContent =
        `${count} / 64`;
      document
        .querySelector(`[data-task-count="${task}"]`)
        .closest(".sampling-panel")
        .querySelector("svg")
        .setAttribute(
          "aria-label",
          `${taskNames[task]}: ${count} of 64 saved question marks shown`,
        );
    });
    if (progress >= asked.length) finishSampling();
  }

  function startSampling(resume = false) {
    if (motion.matches) {
      get("sampling-progress").textContent =
        `Static ${state.budget}-query snapshot shown because reduced motion is enabled`;
      return;
    }
    cancelSampling();
    if (!resume || progress >= state.budget) {
      progress = 0;
      document
        .querySelectorAll(".question-mark")
        .forEach((mark) => mark.classList.add("waiting"));
      document.querySelectorAll("[data-task-count]").forEach((label) => {
        label.textContent = "0 / 64";
        label
          .closest(".sampling-panel")
          .querySelector("svg")
          .setAttribute(
            "aria-label",
            `${taskNames[Number(label.dataset.taskCount)]}: 0 of 64 saved question marks shown`,
          );
      });
    }
    get("pause-sampling").disabled = false;
    get("sampling-progress").textContent =
      `Replaying the saved ${state.budget}-query sequence. The estimate above remains the terminal saved value.`;
    timer = setInterval(tickSampling, 40);
  }

  function render() {
    cancelSampling();
    const row = current();
    if (!row) throw new Error("The requested saved run is absent");
    get("selected-model").innerHTML =
      `<small>Selected held-out model</small>${escape(state.model)}`;
    get("measurement").innerHTML = measurement(row);
    get("sampling-panels").innerHTML = matrix(sequence());
    get("sampling-progress").textContent =
      `Saved ${state.budget}-query sequence`;
    get("method-description").textContent =
      data.method_descriptions[state.method];
    const focus = Number(state.mixture.split("-")[1]);
    get("mixture-description").textContent =
      state.mixture === "uniform"
        ? "Each task contributes 25% of the reference score"
        : `${taskNames[focus]} contributes 70%; each other task contributes 10%`;
    document
      .querySelectorAll('input[name="method"]')
      .forEach((input) => (input.checked = input.value === state.method));
    document
      .querySelectorAll("[data-mixture]")
      .forEach((button) =>
        button.setAttribute(
          "aria-pressed",
          String(button.dataset.mixture === state.mixture),
        ),
      );
    document
      .querySelectorAll("[data-model]")
      .forEach((button) =>
        button.setAttribute(
          "aria-pressed",
          String(button.dataset.model === state.model),
        ),
      );
    get("budget").value = budgets.indexOf(state.budget);
    get("budget").setAttribute(
      "aria-valuetext",
      `${state.budget} of 256 questions, ${percent(state.budget / 256)} of the selected bank`,
    );
    get("budget-output").textContent = `${state.budget} / 256`;
    get("seed").value = state.seed;
    get("bench-status").textContent =
      `Showing ${data.method_labels[state.method]}, ${state.budget} questions, ordering ${state.seed - 20261127}`;
    renderTaskTable(row);
    chart();
    if (observer) observer.disconnect();
    observer = new IntersectionObserver((entries) => {
      if (!entries[0].isIntersecting) pauseSampling();
    });
    observer.observe(document.querySelector(".sampling-figure"));
  }

  document.addEventListener("click", (event) => {
    const theme = event.target.closest("#theme-toggle");
    if (theme) {
      const next =
        document.documentElement.dataset.theme === "dark" ? "light" : "dark";
      document.documentElement.dataset.theme = next;
      try {
        localStorage.setItem("benchmark-microscope-theme", next);
      } catch {
        // Theme changes still work when browser storage is unavailable.
      }
      syncTheme();
      return;
    }
    if (event.target.closest("#retry-data")) {
      location.reload();
      return;
    }
    if (!data) return;
    const model = event.target.closest("[data-model]");
    const provider = event.target.closest("[data-provider]");
    const mixture = event.target.closest("[data-mixture]");
    if (model) {
      state.model = model.dataset.model;
      render();
    } else if (provider) {
      state.provider = provider.dataset.provider;
      filterModels();
    } else if (mixture) {
      state.mixture = mixture.dataset.mixture;
      render();
    } else if (event.target.closest("#reset-model-search")) {
      state.search = "";
      state.provider = "all";
      get("model-search").value = "";
      filterModels();
      get("model-search").focus();
    } else if (event.target.closest("#replay-sampling")) startSampling();
    else if (event.target.closest("#pause-sampling")) {
      if (timer) pauseSampling();
      else startSampling(true);
    }
  });

  document.addEventListener("input", (event) => {
    if (!data) return;
    if (event.target.id === "model-search") {
      state.search = event.target.value;
      filterModels();
    } else if (event.target.id === "budget") {
      state.budget = budgets[Number(event.target.value)];
      render();
    }
  });
  document.addEventListener("change", (event) => {
    if (!data) return;
    if (event.target.name === "method") {
      state.method = event.target.value;
      render();
    } else if (event.target.id === "seed") {
      state.seed = Number(event.target.value);
      render();
    }
  });
  document.addEventListener("visibilitychange", () => {
    if (document.hidden) pauseSampling();
  });
  document.addEventListener("ui-font-scale", syncFontScale);
  document.addEventListener("ui-content-restored", () => {
    syncFontScale();
    syncTheme();
    if (data) {
      setReady(true);
      get("model-search").value = state.search;
      filterModels();
      render();
    }
  });
  motion.addEventListener("change", () => {
    if (motion.matches && data) render();
  });
  try {
    document.documentElement.dataset.theme =
      localStorage.getItem("benchmark-microscope-theme") === "dark"
        ? "dark"
        : "light";
  } catch {
    document.documentElement.dataset.theme = "light";
  }
  syncFontScale();
  syncTheme();
  setReady(false);
  fetch("data.json")
    .then((response) => {
      if (!response.ok) throw new Error(`HTTP ${response.status}`);
      return response.json();
    })
    .then((payload) => {
      if (
        payload.models.length !== 9 ||
        payload.cases.length !== 2430 ||
        payload.trajectories.length !== 810
      )
        throw new Error("Saved-run coverage is incomplete");
      data = payload;
      state.model = data.models[0];
      cases = new Map(
        data.cases.map((row) => [
          key(row.model, row.seed, row.method, row.mixture, row.budget),
          row,
        ]),
      );
      sequences = new Map(
        data.trajectories.map((row) => [
          key(row.model, row.seed, row.method, row.mixture),
          row.asked,
        ]),
      );
      setReady(true);
      filterModels();
      render();
    })
    .catch(() => {
      get("data-error").hidden = false;
      get("bench-status").textContent =
        "The static findings remain available; saved-run controls could not load";
      setReady(false);
    });
})();
