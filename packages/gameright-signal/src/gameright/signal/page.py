"""The deployment's own page (GR #1556).

The serve answers ``/`` (and ``/page``) with this page: a
small, self-contained viewer that reads the deployment's own
``/state`` and renders the chain it serves — the journal's
standing, the desks and the workers standing under them, and
the latest movement with its lines. It is the page the guided
setup's walk ends on (``docs/signal-setup-guide.md``): a new
operator's chain, rendered by their own deployment, with no
house surface and no other install in the path.

The page carries no deployment fact of its own — no endpoint
URL, no desk population, no timezone: everything it shows it
fetches from the record the serve composes, relative to its
own origin, so the same page serves any deployment as it
stands. It polls the bounded initial state on a slow cadence;
the diagnostic surface a house grows over a standing chain
(the repo's ``site/signaling``) is a different, larger thing,
and this page does not pretend to be it.
"""

from __future__ import annotations

PAGE_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Signal — this deployment's chain</title>
<style>
  body { font-family: system-ui, sans-serif; margin: 2rem auto;
         max-width: 44rem; padding: 0 1rem; line-height: 1.45; }
  h1 { font-size: 1.4rem; margin-bottom: 0.2rem; }
  h2 { font-size: 1.05rem; margin-top: 1.8rem; }
  #health { color: #555; margin-top: 0; }
  .desk { margin: 0.9rem 0; }
  .desk h3 { font-size: 1rem; margin: 0 0 0.3rem; }
  .worker { margin: 0.25rem 0 0.25rem 1rem; }
  .worker .line { font-style: italic; }
  .quiet { color: #777; }
  ul { padding-left: 1.2rem; }
  li { margin: 0.3rem 0; }
  .when { color: #777; font-size: 0.85em; }
</style>
</head>
<body>
<h1>Signal</h1>
<p id="health">reading the journal&hellip;</p>
<h2>Desks and workers</h2>
<div id="desks"><p class="quiet">nothing read yet</p></div>
<h2>Latest movement</h2>
<ul id="movement"><li class="quiet">nothing read yet</li></ul>
<script>
"use strict";
function esc(s) {
  return String(s == null ? "" : s).replace(/[&<>"']/g, function (c) {
    return {"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;",
            "'": "&#39;"}[c];
  });
}
function when(ts) {
  if (!ts) return "";
  var ms = typeof ts === "number" ? ts * 1000 : Date.parse(ts);
  if (isNaN(ms)) return "";
  return new Date(ms).toLocaleTimeString([], {hour: "2-digit",
                                              minute: "2-digit"});
}
function workerLine(rec, w) {
  if (w.openItem && rec.items && rec.items[w.openItem]) {
    var item = rec.items[w.openItem];
    if (item.line) return item.line;
  }
  var cycles = w.lifecycles || {};
  var best = null;
  Object.keys(cycles).forEach(function (k) {
    var lc = cycles[k];
    if (lc && lc.line && (!best || (lc.at || 0) > (best.at || 0))) best = lc;
  });
  return best ? best.line : "";
}
function render(rec) {
  var journal = rec.journal || {};
  var counts = rec.counts || {};
  var total = journal.total != null ? journal.total
              : (rec.windowEvents || 0);
  document.getElementById("health").textContent =
    total + " events in the journal · " +
    (counts.workers || 0) + " worker(s) standing · " +
    (counts.desks || 0) + " desk(s)";
  var desksEl = document.getElementById("desks");
  var workers = rec.workers || {};
  var desks = rec.desks || {};
  var html = "";
  Object.keys(desks).sort().forEach(function (name) {
    var keys = desks[name].workers || [];
    var standing = keys.map(function (k) { return workers[k]; })
                       .filter(function (w) { return w && w.open; });
    if (!standing.length) return;
    html += '<div class="desk"><h3>' + esc(name) + "</h3>";
    standing.forEach(function (w) {
      var line = workerLine(rec, w);
      html += '<p class="worker">' + esc(w.name) +
        (line ? ' — <span class="line">' + esc(line) + "</span>" : "") +
        "</p>";
    });
    html += "</div>";
  });
  desksEl.innerHTML = html ||
    '<p class="quiet">no worker stands open right now</p>';
  var items = Object.keys(rec.items || {}).map(function (k) {
    return rec.items[k];
  }).filter(function (it) { return it && it.latest; });
  items.sort(function (a, b) {
    return (b.latest.occurred_at || 0) - (a.latest.occurred_at || 0);
  });
  var moveEl = document.getElementById("movement");
  if (!items.length) {
    moveEl.innerHTML = '<li class="quiet">no movement recorded yet</li>';
    return;
  }
  moveEl.innerHTML = items.slice(0, 12).map(function (it) {
    var head = (it.repo ? it.repo.split("/").pop() : "") +
      (it.number ? "#" + it.number : "");
    var text = it.line || it.title || it.latest.type || "";
    return "<li>" + esc(head) + " — " + esc(text) +
      ' <span class="when">' + esc(when(it.latest.occurred_at)) +
      "</span></li>";
  }).join("");
}
function read() {
  fetch("/state?initial=1", {cache: "no-store"})
    .then(function (r) { return r.json(); })
    .then(render)
    .catch(function () {
      document.getElementById("health").textContent =
        "the journal does not answer right now";
    });
}
read();
setInterval(read, 15000);
</script>
</body>
</html>
"""
