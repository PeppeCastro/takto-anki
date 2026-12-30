(function() {
  try {
    var rows = document.querySelectorAll("tr.deck");
    rows.forEach(function(r) { r.classList.remove("tkt-last-deck"); });
    if (rows.length > 0) rows[rows.length - 1].classList.add("tkt-last-deck");
    var candidates = document.querySelectorAll("p, div, span");
    for (var i = 0; i < candidates.length; i++) {
      var el = candidates[i];
      if (el.children.length > 2) continue;
      var t = (el.textContent || "").trim();
      if (/^(studied|studiat)\s+\d+/i.test(t) || el.id === "studiedToday") {
        el.classList.add("tkt-studied-today");
      }
    }
  } catch (e) {}
})();
