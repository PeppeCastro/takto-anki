(function() {
  function applyShadow(root) {
    var css = window.__taktoShadowCss || "";
    if (!root || !css) return;
    try {
      var nodes = root.querySelectorAll("*");
      for (var i = 0; i < nodes.length; i++) {
        var sr = nodes[i].shadowRoot;
        if (!sr) continue;
        var st = sr.getElementById("takto-shadow-style");
        if (!st) {
          st = document.createElement("style");
          st.id = "takto-shadow-style";
          sr.appendChild(st);
        }
        if (st.textContent !== css) st.textContent = css;
        applyShadow(sr);
      }
    } catch (e) {}
  }
  applyShadow(document);
  if (!window.__taktoShadowObs && document.documentElement) {
    window.__taktoShadowObs = new MutationObserver(function() {
      if (window.__taktoShadowTimer) clearTimeout(window.__taktoShadowTimer);
      window.__taktoShadowTimer = setTimeout(function() { applyShadow(document); }, 90);
    });
    window.__taktoShadowObs.observe(document.documentElement, { childList: true, subtree: true });
  }
})();
