/* Emergency map (drawEmgMap in the HTML): Leaflet 1.9.4 with the same tiles, pins, trails and circles.
   Python (models/emergency.py map_spec) decides what to draw; this file only draws it. */
(function () {
  let map = null, layer = null;
  const esc = s => String(s).replace(/[&<>"]/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;"}[c]));
  const HOME = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linejoin="round"><path d="M3 11l9-7 9 7v9H3z"/></svg>';
  window.ctlbEmgMap = function (spec) {
    const box = document.getElementById("emgMap");
    if (!box || !spec) return;
    if (typeof L === "undefined") {
      box.innerHTML = '<div class="offline">The street map needs an internet connection. Connect and refresh. The alert details below still work.</div>';
      return;
    }
    if (!map || map.getContainer() !== box) {
      map = L.map(box, {scrollWheelZoom: false});
      L.tileLayer("https://{s}.basemaps.cartocdn.com/rastertiles/voyager/{z}/{x}/{y}{r}.png", {subdomains: "abcd", maxZoom: 19,
        attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors &copy; <a href="https://carto.com/attributions">CARTO</a>'}).addTo(map);
      layer = L.layerGroup().addTo(map);
      window.ctlbEmgLeaflet = map;   // for the checks
    }
    map.invalidateSize(); layer.clearLayers();
    const v = spec.view;
    if (spec.hidden) { map.setView(v.center, v.zoom); return; }
    const pts = [];
    const pin = p => { pts.push([p.lat, p.lon]); const z = p.small ? 26 : 34;
      return L.marker([p.lat, p.lon], {icon: L.divIcon({className: "", html: `<div class="emg-pin${p.pulse ? " pulse" : ""}" style="background:${p.col};width:${z}px;height:${z}px;font-size:${p.small ? 10 : 12}px">${esc(p.txt)}</div>`,
        iconSize: [z, z], iconAnchor: p.small ? [-6, -6] : [17, 17]}), keyboard: false, zIndexOffset: p.small ? 1100 : 1000}).bindTooltip(p.tip).addTo(layer); };
    if (spec.all) {
      spec.pins.forEach(p => pin(p).on("click", () => window.dash_clientside.set_props("emg-sel", {data: {sel: p.alert, picked: true}})));
    } else {
      if (spec.home) { const h = spec.home; pts.push([h.lat, h.lon]);
        L.marker([h.lat, h.lon], {icon: L.divIcon({className: "", html: `<div class="emg-home">${HOME}</div>`, iconSize: [28, 28], iconAnchor: [14, 14]}), keyboard: false}).bindTooltip(h.label).addTo(layer);
        if (spec.zone) L.circle([spec.zone.lat, spec.zone.lon], {radius: spec.zone.r, color: spec.zone.col, weight: 2, dashArray: "6 6", fillOpacity: .06}).bindTooltip(`Safe zone (${spec.zone.r} m)`).addTo(layer); }
      spec.landmarks.forEach(l => { pts.push([l.lat, l.lon]);
        L.marker([l.lat, l.lon], {icon: L.divIcon({className: "", html: `<div class="emg-tag">${esc(l.label)}</div>`, iconSize: null, iconAnchor: [-8, 10]}), keyboard: false}).addTo(layer); });
      spec.trails.forEach(t => {
        if (t.pts.length > 1) L.polyline(t.pts, {color: t.col, weight: 4, opacity: .9, dashArray: t.dash}).addTo(layer);
        t.pts.forEach((p, i) => { pts.push(p); L.circleMarker(p, {radius: 4, color: "#fff", weight: 2, fillColor: t.col, fillOpacity: 1}).bindTooltip(t.tips[i]).addTo(layer); }); });
      if (spec.acc) L.circle([spec.acc.lat, spec.acc.lon], {radius: spec.acc.r, color: spec.acc.col, weight: 1, fillOpacity: .12}).addTo(layer);
      spec.pins.forEach(pin);
    }
    if (pts.length) map.fitBounds(pts, {padding: [spec.pad, spec.pad], maxZoom: spec.maxZoom}); else map.setView(v.center, v.zoom);
  };
})();
