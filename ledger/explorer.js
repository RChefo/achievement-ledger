(() => {
  "use strict";
  const $ = id => document.getElementById(id);
  const {dates, groups} = JSON.parse($("records").textContent);
  const num = n => n.toLocaleString("en-US");
  const signed = n => (n > 0 ? "+" : "") + num(n);
  const last = dates.length - 1;
  let page = 0;
  const size = 10;
  const comparable = (a, b) => a.count !== null && b.count !== null && a.unit === b.unit;

  function graph(rows) {
    const plot = $("plot");
    const extent = $("extent");
    plot.replaceChildren();
    extent.replaceChildren();
    const peak = rows.reduce((max, r) => Math.max(max, r.count || 0), 1);
    if (rows.every(r => r.count === null)) {
      plot.textContent = "No activity counts in this archive. Check the visible tiers below.";
      return;
    }
    const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    svg.setAttribute("viewBox", "0 0 620 164");
    svg.setAttribute("aria-hidden", "true");
    function shape(tag, attrs) {
      const item = document.createElementNS(svg.namespaceURI, tag);
      for (const [name, value] of Object.entries(attrs)) item.setAttribute(name, value);
      svg.append(item);
      return item;
    }
    const x = i => last ? 12 + 596 * i / last : 310;
    const y = n => 147 - 132 * n / peak;
    for (let i = 0; i <= 3; i++) {
      shape("line", {x1: 12, x2: 608, y1: 15 + 44 * i, y2: 15 + 44 * i});
    }
    let paths = "";
    rows.forEach((row, i) => {
      if (row.count === null) return;
      const join = i && comparable(row, rows[i - 1]);
      paths += (join ? " L " : " M ") + x(i) + " " + y(row.count);
    });
    shape("path", {d: paths});
    rows.forEach((row, i) => {
      if (row.count === null) return;
      const changed = i > 0 && rows[i - 1].tier !== row.tier;
      if (!changed && rows.length > 80 && i !== 0 && i !== last &&
          comparable(row, rows[i - 1]) && comparable(row, rows[i + 1])) return;
      const point = shape("circle", {cx: x(i), cy: y(row.count),
        r: changed ? 6.5 : 4, class: changed ? "changed" : "reading"});
      const hint = document.createElementNS(svg.namespaceURI, "title");
      hint.textContent = dates[i] + " UTC · " + num(row.count) + " · " + (row.tier || "Not visible");
      point.append(hint);
    });
    plot.append(svg);
    for (const i of last ? [0, last] : [0]) {
      const label = document.createElement("span");
      label.textContent = dates[i].slice(0, 10) === dates[0].slice(0, 10) &&
        dates[last].slice(0, 10) === dates[0].slice(0, 10)
        ? dates[i].slice(11) : dates[i].slice(0, 10);
      extent.append(label);
    }
  }

  function draw() {
    const {readings, targets} = groups[$("badge").selectedIndex];
    const recent = readings[last];
    const unit = recent.unit;
    const sameScope = readings.every(r => unit === r.unit || r.count === null);
    $("metric").textContent = !unit ? "Activity unavailable" : sameScope ? unit : "Activity · mixed scopes";
    $("total").textContent = recent.count === null ? "—" : num(recent.count);
    $("delta").textContent = !sameScope ? "Scope changed" : last && comparable(readings[0], recent)
      ? signed(recent.count - readings[0].count) + " since first reading" : "No endpoint comparison";
    $("tier").textContent = recent.tier || "Not visible";
    $("targets").hidden = !Object.keys(targets).length;
    const list = document.querySelector("dl");
    list.replaceChildren();
    for (const [tier, value] of Object.entries(targets)) {
      const pair = document.createElement("div");
      for (const [tag, text] of [["dt", tier], ["dd", num(value)]]) {
        const item = document.createElement(tag);
        item.textContent = text;
        pair.append(item);
      }
      if (tier === recent.tier) pair.setAttribute("aria-current", "step");
      list.append(pair);
    }
    graph(readings);
    showTable();
  }

  function showTable() {
    const {readings} = groups[$("badge").selectedIndex];
    const body = document.querySelector("tbody");
    body.replaceChildren();
    const positions = dates.map((_, i) => i).reverse().filter(i => !$("changes").checked ||
      (i > 0 && readings[i].tier !== readings[i - 1].tier));
    const total = positions.length;
    const pages = Math.ceil(total / size);
    $("count").textContent = total ? num(total) + (total === 1 ? " reading" : " readings") +
      " · Newest first" : "No tier or visibility changes in this archive.";
    $("page").textContent = (page + 1) + " / " + pages;
    document.querySelector("nav").hidden = pages < 2;
    $("newer").disabled = page === 0;
    $("older").disabled = page + 1 >= pages;
    const mixed = readings.some(r => r.unit !== readings[last].unit);
    for (const i of positions.slice(page * size, (page + 1) * size)) {
      const row = readings[i], before = readings[i - 1];
      const line = body.insertRow();
      let tier = row.tier || "Not visible";
      if (before && before.tier !== row.tier) {
        tier = (before.tier || "Not visible") + " → " + tier;
        line.className = "event";
      }
      const movement = !before ? "Baseline" : comparable(row, before)
        ? signed(row.count - before.count) : "—";
      const activity = row.count === null ? "—" : num(row.count) + (mixed ? " " + row.unit : "");
      for (const text of [dates[i], tier, activity, movement]) line.insertCell().textContent = text;
    }
  }

  $("summary").textContent = dates.length + (last ? " readings" : " reading") + " · UTC";
  for (const group of groups) $("badge").add(new Option(group.name));
  $("badge").addEventListener("change", () => { page = 0; draw(); });
  $("changes").addEventListener("change", () => { page = 0; showTable(); });
  $("older").addEventListener("click", () => { page++; showTable(); });
  $("newer").addEventListener("click", () => { page--; showTable(); });
  draw();
})();
