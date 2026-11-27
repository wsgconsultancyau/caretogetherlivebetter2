/* Keyboard behaviour copied from the HTML (not styling, so style.css stays untouched).
   - Arrow keys move between the sidebar tabs and the Medical History side tabs (and focus the new tab).
   - Enter on a resident card ([data-open]) or a table row opens it, same as a click. */
document.addEventListener("keydown", function (e) {
  if (!e.target.closest) return;
  var tab = e.target.closest('.tabs [role="tab"], .mh-vtabs [role="tab"]');
  if (tab && ["ArrowRight", "ArrowLeft", "ArrowDown", "ArrowUp"].indexOf(e.key) >= 0) {
    var all = Array.prototype.slice.call(tab.parentNode.querySelectorAll('[role="tab"]'));
    var i = all.indexOf(tab), fwd = e.key === "ArrowRight" || e.key === "ArrowDown";
    var n = all[(i + (fwd ? 1 : all.length - 1)) % all.length];
    n.click(); n.focus(); e.preventDefault(); return;
  }
  var card = e.target.closest("[data-open]") || e.target.closest("tbody.click tr[tabindex]");
  if (card && e.key === "Enter") card.click();
});
