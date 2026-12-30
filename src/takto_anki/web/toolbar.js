(function() {
  try {
    function clearBox(el) {
      if (!el || !el.style) return;
      el.style.setProperty("background", "transparent", "important");
      el.style.setProperty("background-color", "transparent", "important");
      el.style.setProperty("background-image", "none", "important");
      el.style.setProperty("border", "none", "important");
      el.style.setProperty("box-shadow", "none", "important");
    }
    document.querySelectorAll("#header, #header table, #header tbody, #header tr, #header td, .tdcenter, div.hitem, span.hitem, center").forEach(clearBox);

    var links = Array.prototype.slice.call(
      document.querySelectorAll("a.hitem, button.hitem, .hitem > a, .hitem > button")
    );
    var st = (window.__taktoState || "").toLowerCase();
    links.forEach(function(el) {
      var txt = (el.textContent || "").trim().toLowerCase();
      var oc = (el.getAttribute("onclick") || "").toLowerCase();
      el.classList.remove("tkt-active", "tkt-sync", "tkt-sync-pending");
      if (txt === "sync" || el.id === "sync" || oc.indexOf("sync") !== -1) {
        el.classList.add("tkt-sync");
        var cls = (el.className || "").toLowerCase();
        if (/\b(normal-sync|full-sync|sync-pending|sync-needed)\b/.test(cls)) {
          el.classList.add("tkt-sync-pending");
        }
      } else if ((st === "deckbrowser" || st === "overview") && (txt === "decks" || txt === "mazzi")) {
        el.classList.add("tkt-active");
      }
    });

    if (links.length >= 2) {
      document.querySelectorAll(".tkt-tb-row").forEach(function(n) { n.classList.remove("tkt-tb-row"); });
      var p = links[0].parentElement;
      while (p && p !== document.body) {
        var count = 0;
        for (var i = 0; i < links.length; i++) {
          if (p.contains(links[i])) count++;
        }
        if (count === links.length) {
          p.classList.add("tkt-tb-row");
          break;
        }
        p = p.parentElement;
      }
    }
  } catch (e) {}
})();
