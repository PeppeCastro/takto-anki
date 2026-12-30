(function() {
  try {
    document.querySelectorAll("tr").forEach(function(r) {
      var cells = r.querySelectorAll("td");
      if (cells.length < 2) return;
      var label = (cells[0].textContent || "").trim().toLowerCase();
      var valCell = cells[1];
      var val = (valCell.textContent || "").trim();
      var isZero = /^0+$/.test(val);
      if (/^(new|nuov)/.test(label)) {
        valCell.classList.add("tkt-ov-num", "tkt-ov-new");
        valCell.classList.toggle("tkt-is-zero", isZero);
      } else if (/^(learn|apprend)/.test(label)) {
        valCell.classList.add("tkt-ov-num", "tkt-ov-learn");
        valCell.classList.toggle("tkt-is-zero", isZero);
      } else if (/^(to review|review|ripass|scad)/.test(label)) {
        valCell.classList.add("tkt-ov-num", "tkt-ov-due");
        valCell.classList.toggle("tkt-is-zero", isZero);
      }
    });
  } catch (e) {}
})();
