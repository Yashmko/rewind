const $ = (s) => document.querySelector(s);
const screenEl = $("#screen"),
  dialog = $("dialog"),
  modal = $("#modal");
const icons = {
  help: "M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0M9 9a3 3 0 1 1 4 3c-1 .5-1 1-1 2M12 17h.01",
  box: "M12 2l10 5.5v10L12 23 2 17.5v-10ZM2 7.5l10 5.6 10-5.6M12 13v10M7 5l10 5.5",
  shield: "M12 2l9 4v5c0 6-5 10-9 11-4-1-9-5-9-11V6ZM8 12l3 3 5-6",
  arrow: "M3 12h17m-7-7 7 7-7 7",
  up: "M5 19 19 5M6 5h13v13",
  play: "M6 4v16l13-8z",
  history: "M3 6v6h6M3 12a9 9 0 1 1 2 6m7-11v5l3 2",
  photo:
    "M5 3h14q2 0 2 2v14q0 2-2 2H5q-2 0-2-2V5q0-2 2-2ZM3 17l6-6 5 5 3-3 4 4M16 8a1.5 1.5 0 1 0-3 0 1.5 1.5 0 1 0 3 0",
  file: "M5 2h9l5 5v15H5zM13 2v6h6M9 12h6m-6 4h6",
  phone: "M7 2h10q2 0 2 2v16q0 2-2 2H7q-2 0-2-2V4q0-2 2-2ZM11 18h2",
  lock: "M5 10h14v11H5zM8 10V7a4 4 0 1 1 8 0v3M12 15v2",
  right: "M9 5l7 7-7 7",
};
const svg = (k) =>
  `<svg aria-hidden="true" width="19" height="19" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.85" stroke-linecap="round" stroke-linejoin="round"><path d="${icons[k]}"/></svg>`;
function decorate() {
  document
    .querySelectorAll("[data-icon]")
    .forEach((el) => (el.innerHTML = svg(el.dataset.icon)));
}
const esc = (v) =>
  String(v ?? "").replace(
    /[&<>"']/g,
    (c) =>
      ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[
        c
      ],
  );
const size = (n) =>
  n >= 1048576
    ? (n / 1048576).toFixed(2) + " MB"
    : n >= 1024
      ? (n / 1024).toFixed(1) + " KB"
      : n + " B";
const button = (a, title, cls = "") =>
  `<button class="${cls}" data-action="${a}">${title}</button>`;
let token = localStorage.getItem("last") || "",
  version = 0,
  state,
  files = [],
  stack = ["0"],
  offset = 0;
function fail(e) {
  let el = $("#error");
  if (dialog.open) {
    el = $("#notice");
  }
  el.hidden = false;
  el.textContent =
    e.message || "Could not finish. Check that Rewind is running.";
  clearTimeout(el.timer);
  el.timer = setTimeout(() => (el.hidden = true), 8000);
}
async function api(action, data, download) {
  const res = await fetch("/api/" + action, {
    method: "POST",
    headers: {
      "X-Rewind": "1",
      "X-Job": token,
      ...(Array.isArray(data) ? { "Content-Type": "application/json" } : {}),
    },
    body: Array.isArray(data) ? JSON.stringify(data) : data,
  });
  if (!res.ok) {
    if (res.status === 404 && action === "status") {
      localStorage.removeItem("last");
      token = "";
      home();
    }
    throw Error(
      (await res.json().catch(() => ({}))).error ||
        "Request failed. Retry or reopen the rehearsal.",
    );
  }
  if (download) {
    const a = document.createElement("a");
    a.href = URL.createObjectURL(await res.blob());
    a.download = download;
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 60000);
    return;
  }
  return res.json();
}
function home() {
  version++;
  dialog.close();
  screenEl.innerHTML = $("#home").innerHTML;
  decorate();
  $(".resume").hidden = !token;
  screenEl.focus({ preventScroll: true });
  window.scrollTo(0, 0);
}
function show(title, body) {
  modal.innerHTML = `<h2 id="title">${title}</h2>${body}<p class="error" id="notice" hidden></p>`;
  if (!dialog.open) dialog.showModal();
}
const tips = `<details><summary>How do I get a reference?</summary><p class="hint">Before loss, run <code>python inventory.py originals reference.json</code> in the Rewind project. Keep this file separately. Only use a reference you trust.</p></details>`;
function local() {
  show(
    "Simulate Device Loss",
    `<p>Only your ZIPs and reference will be used. Originals stay untouched.</p>
  <form id="local"><label>Latest backup<input type="file" name="latest" accept=".zip" required></label>
  <label>Earlier backups · optional<input type="file" name="older" accept=".zip" multiple></label>
  <div id="order"></div><p class="hint">Up to six ZIPs, 128 MB combined by default. Earlier files are searched in the order shown.</p>
  <label>Trusted reference<input type="file" name="ref" accept=".json"></label>
  <p class="hint">Without a reference, only the latest ZIP is inspected. Completeness stays unknown and export is disabled.</p>${tips}
  <button class="primary">Simulate Device Loss ${svg("arrow")}</button></form>`,
  );
  $("#local").older.onchange = (e) =>
    ($("#order").textContent = Array.from(e.target.files, (f) => f.name).join(
      " → ",
    ));
}
async function box(reset = false) {
  if (reset) {
    stack = ["0"];
    offset = 0;
    files = [];
  }
  show("Connect Box", "<p>Checking the Sprite connector…</p>");
  const data = new FormData();
  data.set("folder", stack.at(-1));
  data.set("offset", offset);
  try {
    const r = await api("box", data);
    if (!dialog.open || $("#title").textContent !== "Connect Box") return;
    files = r.items;
    const options = (ext) =>
      files
        .filter((f) => f.type === "file" && f.name.toLowerCase().endsWith(ext))
        .map(
          (f) =>
            `<option value="${esc(f.id)}">${esc(f.name)} · ${size(f.size)}</option>`,
        )
        .join("");
    show(
      "Simulate Device Loss",
      `<p class="good">${esc(r.label)} · Folder ${esc(stack.at(-1))}</p>
    <div class="line">${stack.length > 1 ? button("parent", "Up a folder") : ""}${offset ? button("prev", "Previous") : ""}${r.more ? button("next", "Next page") : ""}</div>
    ${files.map((f, i) => (f.type === "folder" ? button("folder-" + i, svg("box") + esc(f.name), "plain") : "")).join("")}
    <p class="hint">Choose files on this page of the same folder. Only selected files are downloaded.</p>
    <form id="box"><label>Latest ZIP<select name="ids" required><option value="">Select a ZIP</option>${options(".zip")}</select></label>
    <label>Earlier ZIPs · optional<select name="ids" multiple>${options(".zip")}</select></label>
    <label>Trusted reference<select name="ref"><option value="">Limited inspection only</option>${options(".json")}</select></label>${tips}<button class="primary">Simulate Device Loss</button></form>`,
    );
  } catch (e) {
    if (dialog.open && $("#title").textContent === "Connect Box")
      show(
        "Box unavailable",
        `<p>${esc(e.message)}</p>${button("local", "Select a local backup", "primary")}`,
      );
  }
}
async function start(mode, data = new FormData()) {
  data.set("mode", mode);
  const v = ++version;
  if (!dialog.open)
    show("Simulate Device Loss", "<p>Opening the sample backups…</p>");
  const r = await api("start", data);
  token = r.token;
  localStorage.setItem("last", token);
  if (v !== version) return;
  dialog.close();
  await poll();
}
function timeline() {
  return `<details><summary>Recovery timeline</summary><ol class="events">${state.events.map((e) => `<li>${new Date(e.at).toLocaleTimeString()} · ${esc(e.message)}</li>`).join("")}</ol></details>`;
}
async function poll() {
  const v = ++version;
  const s = await api("status");
  if (v !== version) return;
  state = s;
  if (s.report) {
    results();
    return;
  }
  const end = ["PAUSED", "FAILED"].includes(s.state);
  screenEl.innerHTML = `<div class="page"><div class="eyebrow">Simulate Device Loss</div><h1>${end ? (s.state === "FAILED" ? "Rehearsal stopped" : "Rehearsal interrupted") : esc(s.message)}</h1>
  ${
    end
      ? `<p>${esc(s.message)}</p>`
      : `<section class="panel" role="status">Snapshot ${(s.index || 0) + 1} · ${esc(s.labels[s.index || 0])}<progress ${s.total ? `max="${s.total}" value="${s.position}"` : ""}></progress>
  ${s.examined || 0} examined · ${s.verified || 0} verified · ${s.expected ? s.expected - s.verified + " still needed" : "Inventory unknown"}</section>`
  }
  <div class="line">${s.state === "PAUSED" ? button("continue", "Resume rehearsal", "primary") : ""}${button("clear", end ? "Clear rehearsal" : "Cancel rehearsal")}</div>${timeline()}</div>`;
  if (!end)
    setTimeout(() => {
      if (v === version) poll().catch(fail);
    }, 250);
}
const pretty = (s) => s[0] + s.slice(1).toLowerCase();
const source = (i) => (i === 0 ? "Latest" : "Earlier " + i);
function results() {
  const r = state.report,
    n = r.rows.length,
    k = r.verified,
    latest = k - r.earlier,
    limited = !r.reference,
    done = !!r.exported,
    eligible = k && !done,
    pct = n ? Math.floor((100 * k) / n) : 0;
  const present = r.rows.filter((x) => x.observed).length;
  const renamed = r.rows.filter(
    (x) => x.source && !x.source.snapshot && x.expected.path !== x.source.path,
  ).length;
  const unknown = r.snapshots[0]?.error;
  const issues = r.snapshots
    .filter((x) => x.error)
    .map((x) => `<p class="error">${source(x.index)} · ${esc(x.error)}</p>`)
    .join("");
  screenEl.innerHTML = `<div class="page"><div class="between"><div class="eyebrow">${svg("shield")} Simulate Device Loss · ${esc(state.source)}</div>${button("home", "New rehearsal", "plain")}</div>
  <h1>${limited ? "Limited inspection" : done ? "Your recovery ZIP is ready" : n ? `${k} of ${n} file${n === 1 ? "" : "s"} would survive` : "Empty reference"}</h1>
  <p class="intro">${limited ? "No trusted reference. Completeness is unknown." : !n ? "No files were expected. Completeness cannot be assessed." : unknown ? "The latest backup could not be fully checked. Review snapshot evidence below." : `${present} expected path${present === 1 ? "" : "s"} found in the latest ZIP. ${latest} file${latest === 1 ? "" : "s"} restored from that backup.${renamed ? " Found " + renamed + " under other names." : ""}`}</p>
  ${issues}
  ${
    n
      ? `<div class="panel metrics"><div class="ring" style="--pct:${pct}%"><b>${pct}%</b></div><div><h2>${latest} → ${k} verified files</h2>
  <p>${r.earlier} rescued from earlier backups<br><span class="${n - k ? "bad" : "good"}">${n - k} unresolved</span> · ${r.examined} entries examined</p>
  ${done ? `<p>${r.exported.length} approved and verified in ZIP</p>` : ""}</div>
  ${done ? button("zip", "Download recovery ZIP", "primary") : eligible ? button("review", "Review recovery " + svg("arrow"), "primary") : ""}</div>`
      : ""
  }
  ${
    n
      ? `<section class="list"><div class="between"><h2>File findings</h2><small>Select a row for evidence</small></div>
  ${r.rows
    .map(
      (
        x,
        i,
      ) => `<div class="row">${eligible && x.source ? `<input type="checkbox" aria-label="Include ${esc(x.expected.path)}" value="${i}" checked>` : ""}
  <button class="plain" data-action="row-${i}"><span>${esc(x.expected.path)}<small>${size(x.expected.size)}${x.source && x.source.path !== x.expected.path ? " · Found as " + esc(x.source.path) : ""}${x.pairing ? '<small class="warn">' + esc(x.pairing) + "</small>" : ""}${done && r.exported.includes(x.expected.path) ? " · Exported" : ""}</small></span>
  <span class="${x.current === "VERIFIED" ? "" : "warn"}">${pretty(x.current)}<small>Latest path</small></span>
  <span class="${x.source ? "good" : "bad"}">${pretty(x.status)}<small>${x.source ? source(x.source.snapshot) : "Needs attention"}</small></span>${svg("right")}</button></div>`,
    )
    .join("")}</section>`
      : ""
  }
  ${r.extras.length || limited ? `<details ${limited ? "open" : ""}><summary>Other entries · ${r.extras.length}</summary>${r.extras.map((f) => `<p class="detail">${esc(f.path)} · ${size(f.size)} · ${pretty(f.status)} · ${source(f.snapshot)}<code>${esc(f.sha256)}</code></p>`).join("")}</details>` : ""}
  <details><summary>Snapshot evidence</summary>${r.snapshots.map((s) => `<p class="detail">${source(s.index)} · ${esc(r.labels[s.index])} · ${esc(s.error || s.files + " entries")}<code>${esc(s.sha256)}</code></p>`).join("")}</details>
  ${timeline()}
  <div class="between actions"><div class="line">${button("html", "HTML report") + button("json", "JSON evidence")}</div>${button("clear", "Clear rehearsal", "plain")}</div>
  <p class="hint">Save downloads before clearing. Rehearsals expire after one hour by default.</p></div>`;
  screenEl.focus();
  window.scrollTo(0, 0);
}
function inspect(i) {
  const r = state.report,
    x = r.rows[i];
  const block = (t, f) =>
    `<div class="detail"><b>${t}</b>${f ? `<p>${esc(f.path)} · ${size(f.size)}</p><code>${esc(f.sha256 || "No digest")}</code>` : "<p>No readable entry</p>"}</div>`;
  show(
    "File evidence",
    `<p>${x.current === "CHANGED" ? "The latest bytes differ. This may be a legitimate edit. " : ""}${x.source ? "The restored copy matched the reference on read-back." : "No verified copy. Try another trusted backup."}</p>
 ${block("Trusted reference", x.expected) + block("Latest path · " + pretty(x.current), x.observed)}
 ${x.source ? block("Restored from " + esc(r.labels[x.source.snapshot]), x.source) : ""}
 <p>${esc(x.media)} ${esc(x.pairing)} ${esc(x.warning)}</p>
 ${x.options.length > 1 ? `<details><summary>Matching entries found</summary>${x.options.map((y) => block(source(y.snapshot), y)).join("")}</details>` : ""}
 ${x.source ? button("close", "Back to results", "primary") : button("local", "Try another backup", "primary")}`,
  );
}
function chosen() {
  return Array.from(document.querySelectorAll(".row input:checked"), (el) =>
    Number(el.value),
  );
}
function review() {
  const items = chosen().map((i) => state.report.rows[i]);
  if (!items.length) throw Error("Choose at least one verified file.");
  show(
    "Approve recovery",
    `<p>${items.length} file${items.length === 1 ? "" : "s"} · ${size(items.reduce((n, x) => n + x.expected.size, 0))} before ZIP packaging</p><p>Destination · <b>recovery.zip</b> in your browser downloads. No backup will be changed.</p><div class="detail">${items.map((x) => esc(x.expected.path)).join("<br>")}</div>
 ${items.some((x) => x.expected.pair && items.filter((y) => y.expected.pair === x.expected.pair).length !== 2) ? '<p class="warn">Your selection includes an incomplete or ambiguous media pair.</p>' : ""}
 <p class="hint">Matching bytes do not guarantee safe or playable files. Check paired components before exporting.</p>${button("approve", "Approve and export", "primary")}`,
  );
}
async function act(a) {
  switch (a) {
    case "home":
      home();
      break;
    case "help":
      show(
        "How it works",
        `<p><b>1. Simulate Device Loss</b><br>Choose a local ZIP or connect Box on a Sprite. A sample uses synthetic data and the same recovery engine.</p><p><b>2. Rehearse</b><br>Rewind checks expected paths, finds matching bytes under other names, then searches older backups. It writes temporary copies and checks them again.</p><p><b>3. Recover</b><br>Inspect the evidence and approve only the files you want. Rewind checks the finished ZIP before download.</p>${tips}${button("local", "Select a local backup", "primary")}`,
      );
      break;
    case "close":
      dialog.close();
      break;
    case "local":
      local();
      break;
    case "box":
      await box(true);
      break;
    case "parent":
      stack.pop();
      offset = 0;
      await box();
      break;
    case "prev":
      offset -= 100;
      await box();
      break;
    case "next":
      offset += 100;
      await box();
      break;
    case "resume":
      await poll();
      break;
    case "continue":
      await api("resume");
      await poll();
      break;
    case "clear":
      version++;
      await api("discard");
      token = "";
      localStorage.removeItem("last");
      home();
      break;
    case "review":
      review();
      break;
    case "approve":
      await api("approve", chosen());
      dialog.close();
      await poll();
      break;
    case "zip":
    case "json":
    case "html":
      await api(a, null, (a === "zip" ? "recovery." : "report.") + a);
      break;
    default:
      if (a.startsWith("row-")) inspect(Number(a.slice(4)));
      else if (a.startsWith("folder-")) {
        stack.push(files[Number(a.slice(7))].id);
        offset = 0;
        await box();
      } else await start(a);
  }
}
document.addEventListener("click", async (e) => {
  const b = e.target.closest("[data-action]");
  if (!b) return;
  b.disabled = true;
  try {
    await act(b.dataset.action);
  } catch (e) {
    fail(e);
  } finally {
    b.disabled = false;
  }
});
document.addEventListener("submit", async (e) => {
  e.preventDefault();
  const f = e.target,
    b = f.querySelector("button");
  b.disabled = true;
  try {
    if (f.id === "box") {
      const data = new FormData(f);
      if (!data.get("ref")) data.delete("ref");
      await start("box", data);
    } else {
      const data = new FormData();
      for (const file of [...f.latest.files, ...f.older.files])
        data.append("zip", file);
      if (f.ref.files.length) data.set("ref", f.ref.files[0]);
      await start("local", data);
    }
  } catch (e) {
    fail(e);
  } finally {
    b.disabled = false;
  }
});
home();
