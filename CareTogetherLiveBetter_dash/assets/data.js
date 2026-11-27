/* Data and sources: native form and file inputs (the HTML's obsForm.onsubmit, fWear/fRes.onchange, sWear/sRes.onclick).
   Values are read here and handed to Dash with set_props; pages/data.py does the rest. */
(function () {
  const put = (id, data) => window.dash_clientside && window.dash_clientside.set_props(id, {data: data});
  let n = 0;
  document.addEventListener("submit", function (e) {
    if (!e.target || e.target.id !== "obsForm") return;
    e.preventDefault();
    const $ = id => document.getElementById(id);
    const o = {id: "u" + Date.now(), resident_id: $("oRes").value, date: $("oDate").value, type: $("oType").value,
               role: $("oRole").value, temp: $("oTemp").value, note: $("oNote").value.trim()};
    $("oNote").value = ""; $("oTemp").value = "";
    put("obs-submit", {obs: o, n: ++n});
  });
  document.addEventListener("change", function (e) {
    const t = e.target;
    if (!t || (t.id !== "fWear" && t.id !== "fRes")) return;
    const f = t.files && t.files[0]; if (!f) return;
    const rd = new FileReader();
    rd.onload = () => put("upload", {kind: t.id === "fWear" ? "wear" : "res", text: rd.result, name: f.name, n: ++n});
    rd.readAsText(f);
  });
  document.addEventListener("click", function (e) {
    const b = e.target.closest && e.target.closest("#sWear, #sRes"); if (!b) return;
    const wear = b.id === "sWear", f = document.getElementById(wear ? "fWear" : "fRes");
    if (f) f.value = "";
    put("upload", {kind: wear ? "wear" : "res", text: null, name: "Sample data", n: ++n});
  });
})();
