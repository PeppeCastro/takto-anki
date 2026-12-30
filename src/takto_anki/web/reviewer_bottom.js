(function() {
  function layoutCenter() {
    var mid = document.getElementById("middle");
    if (!mid || !mid.parentElement) return;
    var tr = mid.parentElement;
    if (tr.tagName !== "TR") return;
    tr.classList.add("tkt-rb-row");
    var cells = [];
    for (var i = 0; i < tr.children.length; i++) {
      if (tr.children[i].tagName === "TD") cells.push(tr.children[i]);
    }
    var midIdx = cells.indexOf(mid);
    if (midIdx >= 0) {
      mid.classList.add("tkt-rb-center");
      if (midIdx > 0) cells[midIdx - 1].classList.add("tkt-rb-left");
      if (midIdx < cells.length - 1) cells[midIdx + 1].classList.add("tkt-rb-right");
    }
  }
  function classifyButtons() {
    layoutCenter();
    var btns = document.querySelectorAll("button");
    var easeBtns = [];
    btns.forEach(function(b) {
      if ((b.getAttribute("onclick") || "").toLowerCase().indexOf("ease") !== -1) easeBtns.push(b);
    });
    btns.forEach(function(b) {
      b.classList.remove("tkt-btn-fail", "tkt-btn-hard", "tkt-btn-pass", "tkt-btn-easy", "tkt-btn-answer", "tkt-btn-ghost");
      var id = (b.id || "").toLowerCase();
      var txt = (b.textContent || "").trim().toLowerCase();
      var oc = (b.getAttribute("onclick") || "").toLowerCase();
      if (id === "ansbut" || /show\s+answer|mostra\s+risposta/.test(txt) || oc.indexOf("ans") !== -1) {
        b.classList.add("tkt-btn-answer");
      } else if (/^(fail|again|ripeti|sbagliat)/.test(txt)) {
        b.classList.add("tkt-btn-fail");
      } else if (/^(hard|difficile)/.test(txt)) {
        b.classList.add("tkt-btn-hard");
      } else if (/^(pass|good|bene|ok|giust)/.test(txt)) {
        b.classList.add("tkt-btn-pass");
      } else if (/^(easy|facile)/.test(txt)) {
        b.classList.add("tkt-btn-easy");
      } else if (oc.indexOf("ease1") !== -1) {
        b.classList.add("tkt-btn-fail");
      } else if (oc.indexOf("ease2") !== -1) {
        b.classList.add(easeBtns.length === 2 ? "tkt-btn-pass" : "tkt-btn-hard");
      } else if (oc.indexOf("ease3") !== -1) {
        b.classList.add("tkt-btn-pass");
      } else if (oc.indexOf("ease4") !== -1) {
        b.classList.add("tkt-btn-easy");
      } else if (/edit|modifica|more|altro|flag|audio/.test(oc) || /^(edit|modifica|more|altro)/.test(txt)) {
        b.classList.add("tkt-btn-ghost");
      }
    });
  }
  try {
    classifyButtons();
    if (!window.__taktoRbObs && document.body) {
      window.__taktoRbObs = new MutationObserver(function() { classifyButtons(); });
      window.__taktoRbObs.observe(document.body, { childList: true, subtree: true });
    }
  } catch (e) {}
})();
