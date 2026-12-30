window.__taktoToggleFlip = function(e) {
  if (e && e.stopPropagation) e.stopPropagation();
  var card = document.getElementById("taktoFlipCard");
  if (!card) return;
  var showingBack = card.classList.contains("is-back");
  card.classList.toggle("is-back", !showingBack);
  card.classList.toggle("is-front", showingBack);
};
