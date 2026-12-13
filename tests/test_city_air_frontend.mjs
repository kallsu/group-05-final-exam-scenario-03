import test from "node:test";
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { fileURLToPath } from "node:url";
import air from "../frontend-web/scripts/city/features/air.js";
import { valueLabel, feedback, airSummary } from "../frontend-web/scripts/city/ui.js";

const script = fileURLToPath(new URL("./air_samples.py", import.meta.url));
const python = process.env.PYTHON || (process.platform === "win32" ? "py" : "python3");
const prefix = python === "py" ? ["-3"] : [];
const data = JSON.parse(execFileSync(python, [...prefix, script, "--json"], {
  encoding: "utf8", env: { ...process.env, PYTHONDONTWRITEBYTECODE: "1" }
}));

test("AC-08 recommendation, pending command and confirmed display stay distinct", () => {
  const row = data.direct.ready.locations["LOC-01"].readings.air;
  assert.equal(valueLabel(row), "160 AQI");
  assert.match(air.detail(row), /warning recommended/i);
  const states = ["ready", "pending", "confirmed"].map(stage =>
    feedback(air.action, data.direct[stage].locations["LOC-01"].commands));
  assert.deepEqual(states, ["No command sent", "Pending device report", "Confirmed · warning"]);
  assert.equal(data.direct.pending.displays["LOC-01"], "clear");
  assert.equal(data.direct.confirmed.displays["LOC-01"], "warning");
});

test("AC-09 card agrees with the stored status, including exactly 150 AQI", () => {
  const results = data.boundary.map(s => s.locations["LOC-01"].readings.air);
  assert.deepEqual(results.map(valueLabel), ["149 AQI", "150 AQI", "160 AQI"]);
  assert.deepEqual(results.map(r => /warning recommended/i.test(air.detail(r))), [false, true, true]);
  assert.match(air.detail(null), /waiting/i);
  assert.match(air.detail({ status: "unknown" }), /unavailable/i);
});

test("AC-17 overview contains the same two locations and values as the SQL lookup", () => {
  const items = data.timing.manual.map(r => [r.location, data.timing.locations[r.location].readings.air]);
  assert.equal(airSummary(items), "LOC-01 · 160 AQI · poor air   |   LOC-02 · 40 AQI · normal");
  assert.deepEqual(items.map(([loc, r]) => [loc, r.event_id, r.value]),
    data.timing.manual.map(r => [r.location, r.event_id, r.value]));
});

test("the actual dashboard button sends the right action and displays the matching report", async () => {
  class Element {
    constructor() { this.children = []; this.events = {}; this.textContent = ""; this.value = ""; }
    append(...children) { this.children.push(...children); }
    addEventListener(name, fn) { (this.events[name] ??= []).push(fn); }
    async fire(name) { for (const fn of this.events[name] || []) await fn(); }
  }
  const ids = Object.fromEntries(["location", "token", "status", "error", "overview", "cards", "refresh"]
    .map(k => [k, new Element()]));
  ids.location.value = "LOC-01"; ids.token.value = "offline-test-value";
  const before = { doc: globalThis.document, fetch: globalThis.fetch, timer: globalThis.setInterval, warn: console.warn };
  let current = data.direct.ready, posted = null;
  const ok = (status, obj) => ({ status, ok: true, json: async () => obj });
  async function waitFor(check) {
    for (let i = 0; i < 100; i++) {
      if (check()) return;
      await new Promise(resolve => setImmediate(resolve));
    }
    assert.fail("Dashboard did not reach the expected state");
  }
  try {
    globalThis.document = { getElementById: id => ids[id], createElement: () => new Element() };
    globalThis.setInterval = () => 0;
    // Teammates' optional cards can be absent in the air-only working copy.
    console.warn = (s, ...rest) => { if (s !== "City feature unavailable:") before.warn(s, ...rest); };
    globalThis.fetch = async (path, options) => {
      const match = /^\/api\/v1\/city\/locations\/(LOC-0[12])(\/commands)?$/.exec(path);
      assert.ok(match, path);
      if (match[2]) {
        assert.equal(options.method, "POST"); assert.equal(match[1], "LOC-01");
        assert.equal(options.headers.Authorization, "Bearer offline-test-value");
        posted = JSON.parse(options.body); current = data.direct.pending;
        return ok(202, { status: "accepted", command_id: "air-operator-08" });
      }
      return ok(200, current.locations[match[1]]);
    };
    await import("../frontend-web/scripts/city/main.js");
    await waitFor(() => ids.status.textContent.includes("latest stored readings"));
    const card = ids.cards.children.find(c => c.id === "card-air");
    assert.ok(card);
    const [, value, detail, source, message, button] = card.children;
    assert.equal(value.textContent, "160 AQI"); assert.match(detail.textContent, /recommended/);
    assert.equal(source.textContent, "Source event · s03-event-04");
    assert.equal(message.textContent, "No command sent");
    await button.fire("click");
    assert.deepEqual(posted, { command: "show poor-air warning" });
    assert.equal(message.textContent, "Pending device report");
    current = data.direct.confirmed; await ids.refresh.fire("click");
    assert.equal(message.textContent, "Confirmed · warning");
    current = data.timing; ids.location.value = "LOC-02"; await ids.location.fire("change");
    await waitFor(() => value.textContent === "40 AQI");
    assert.equal(source.textContent, "Source event · s03-cost-31");
    assert.match(ids.overview.textContent, /LOC-01 · 160 AQI.*LOC-02 · 40 AQI/);
  } finally {
    if (before.doc === undefined) delete globalThis.document; else globalThis.document = before.doc;
    globalThis.fetch = before.fetch; globalThis.setInterval = before.timer; console.warn = before.warn;
  }
});
