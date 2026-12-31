(function () {
  try {
    var t = localStorage.getItem("gp-theme");
    var dark = t === "dark" || ((!t || t === "system") && window.matchMedia("(prefers-color-scheme: dark)").matches);
    document.documentElement.classList.toggle("dark", dark);
  } catch (e) { /* storage blocked: fall back to the stylesheet default */ }
})();
