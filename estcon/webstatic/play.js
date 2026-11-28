// EC 2.0 web play: sign in, then a terminal on a WebSocket. Public domain (Unlicense).
(function () {
  "use strict";
  var form = document.getElementById("form"), err = document.getElementById("err");
  var ws = null, term = null, signedIn = false, mode = "login";
  form.querySelectorAll("button").forEach(function (b) {
    b.addEventListener("click", function () { mode = b.getAttribute("data-mode"); });
  });
  function wsUrl() {
    var p = location.pathname.replace(/[^/]*$/, "");
    return (location.protocol === "https:" ? "wss://" : "ws://") + location.host + p + "ws";
  }
  function send(msg) {
    if (ws && ws.readyState === 1) { ws.send(JSON.stringify(msg)); return; }
    ws = new WebSocket(wsUrl());
    ws.binaryType = "arraybuffer";
    ws.onopen = function () { ws.send(JSON.stringify(msg)); };
    ws.onmessage = onMessage;
    ws.onclose = onClose;
  }
  function onMessage(ev) {
    if (!signedIn) {
      var m = JSON.parse(typeof ev.data === "string" ? ev.data : new TextDecoder().decode(ev.data));
      if (!m.ok) { err.textContent = m.error || "Could not sign in."; return; }
      signedIn = true;
      startTerm(m.name);
      return;
    }
    term.write(typeof ev.data === "string" ? ev.data : new Uint8Array(ev.data));
  }
  function onClose() {
    if (!signedIn) { err.textContent = err.textContent || "Could not reach the game. Please try again."; ws = null; return; }
    document.getElementById("status").innerHTML =
      "You are signed out. Your empire is saved. <a href=\"\">Reload the page</a> to play again.";
    if (term) term.write("\r\n\x1b[33m[Disconnected]\x1b[0m\r\n");
  }
  function startTerm(name) {
    document.getElementById("signin").hidden = true;
    document.getElementById("game").hidden = false;
    var small = window.innerWidth < 700;
    term = new Terminal({ cols: 80, rows: 25, fontSize: small ? 10 : 16, convertEol: false,
      cursorBlink: true, scrollback: 2000,
      fontFamily: "'DejaVu Sans Mono', Menlo, Consolas, 'Liberation Mono', monospace" });
    term.open(document.getElementById("term"));
    term.onData(function (d) { if (ws && ws.readyState === 1) ws.send(d); });
    term.focus();
    document.getElementById("game").scrollIntoView();
  }
  form.addEventListener("submit", function (e) {
    e.preventDefault();
    err.textContent = "";
    var name = document.getElementById("name").value.trim(), pin = document.getElementById("pin").value;
    send({ mode: mode, name: name, pin: pin });
  });
})();
