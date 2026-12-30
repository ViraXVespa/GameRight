"""The deployment's own page (GR #1556).

The serve answers ``/`` (and ``/page``) with this page: a
small, self-contained viewer that reads the deployment's own
``/state`` and renders the chain it serves — the record's
standing, the desks and the workers standing under them, and
the latest movement with its lines. It is the page a new
operator's setup ends on (the shipped-surface account,
``design/signal-setup-shipped-surface.md``): a new operator's
chain, rendered by their own deployment, with no house
surface and no other install in the path.

The page carries no deployment fact of its own — no endpoint
URL, no desk population, no timezone: everything it shows it
fetches from the record the serve composes, relative to its
own origin, so the same page serves any deployment as it
stands. It stands on the wake form (GR #2687): the serve
holds its push channel (``/wake``), a wake wakes its re-read
of the standing state, and its slow-cadence read stands only
as the named fallback, on the one condition that the push
channel cannot stand or does not stand. The diagnostic
surface a house grows over a standing chain (the repo's
``site/signaling``) is a different, larger thing, and this
page does not pretend to be it.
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
<p id="health">reading the record&hellip;</p>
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
function workerLine(w) {
  return w.current_item || "";
}
function shapeFailure() {
  document.getElementById("health").textContent =
    "The serve answered in a shape this page does not read" +
    " — nothing here is current.";
  document.getElementById("desks").innerHTML =
    '<p class="quiet">not current</p>';
  document.getElementById("movement").innerHTML =
    '<li class="quiet">not current</li>';
}
function render(envelope) {
  var rec = envelope.state || {};
  var rows = rec.workers;
  if (!Array.isArray(rows)) { shapeFailure(); return; }
  var atWork = rows.filter(function (w) {
    return !!w.current_item;
  }).length;
  document.getElementById("health").textContent =
    rows.length + " worker(s) in the record · " +
    atWork + " at work";
  var desks = rows.filter(function (w) { return w.kind === "desk"; });
  desks.sort(function (a, b) {
    return String(a.name).localeCompare(String(b.name));
  });
  var html = "";
  desks.forEach(function (desk) {
    var mine = rows.filter(function (w) {
      return w.parent_id === desk.id;
    });
    html += '<div class="desk"><h3>' + esc(desk.name) + "</h3>";
    if (!mine.length) {
      html += '<p class="worker quiet">' +
        "no worker stands under this desk yet</p>";
    }
    mine.forEach(function (w) {
      var line = workerLine(w);
      html += '<p class="worker">' + esc(w.name) +
        (line ? ': <span class="line">' + esc(line) + "</span>" : "") +
        "</p>";
    });
    html += "</div>";
  });
  document.getElementById("desks").innerHTML = html ||
    '<p class="quiet">no desk stands in the record yet</p>';
  var movers = rows.filter(function (w) { return !!w.last_movement; });
  movers.sort(function (a, b) {
    return Date.parse(b.last_movement) - Date.parse(a.last_movement);
  });
  var moveEl = document.getElementById("movement");
  if (!movers.length) {
    moveEl.innerHTML = '<li class="quiet">no movement recorded yet</li>';
    return;
  }
  moveEl.innerHTML = movers.slice(0, 12).map(function (w) {
    var line = workerLine(w);
    return "<li>" + esc(w.desk_name) + " / " + esc(w.name) +
      (line ? " — " + esc(line) : "") +
      ' <span class="when">' + esc(when(w.last_movement)) + "</span></li>";
  }).join("");
}
function read() {
  fetch("/state", {cache: "no-store"})
    .then(function (r) { return r.json(); })
    .then(render)
    .catch(function () {
      document.getElementById("health").textContent =
        "the record does not answer right now";
    });
}
read();
// The wake form (GR #2687): the serve holds this page's
// push channel, and a wake on it wakes the re-read above.
// The slow-cadence read stands as the named fallback, on
// the one condition that the push channel cannot stand or
// does not stand: while the channel stands open, no
// interval read runs; where it errors or cannot be
// constructed, the interval stands until the channel
// reopens.
var fallbackPoll = null;
function startFallback() {
  if (fallbackPoll === null) {
    fallbackPoll = setInterval(read, 15000);
  }
}
function stopFallback() {
  if (fallbackPoll !== null) {
    clearInterval(fallbackPoll);
    fallbackPoll = null;
  }
}
var wakeChannel = null;
try {
  wakeChannel = new EventSource("/wake");
} catch (err) {
  wakeChannel = null;
}
if (wakeChannel === null) {
  startFallback();
} else {
  wakeChannel.addEventListener("wake", function () { read(); });
  wakeChannel.onopen = function () { stopFallback(); };
  wakeChannel.onerror = function () { startFallback(); };
}
</script>
</body>
</html>
"""
