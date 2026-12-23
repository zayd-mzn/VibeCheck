// Runs before first paint so a dark-mode visitor never sees a white flash.
(function () {
  var saved = null;
  try { saved = localStorage.getItem("vibecheck_theme"); } catch (e) {}
  var dark = saved ? saved === "dark" : matchMedia("(prefers-color-scheme: dark)").matches;
  document.documentElement.classList.toggle("dark", dark);
})();
