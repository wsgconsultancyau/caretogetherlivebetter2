/* Draws Chart.js charts from configs built in Python (components/charts.py).
   Same behaviour as mk() in the HTML: an existing chart on that canvas is destroyed first.
   Chart.js itself is assets/vendor/chart.umd.js (v4.4.1, the version the HTML loads). */
window.ctlbCharts = window.ctlbCharts || {};
window.ctlbChart = function (cid, cfg) {
  var old = window.ctlbCharts[cid];
  if (old) { old.destroy(); delete window.ctlbCharts[cid]; }
  var el = document.getElementById(cid);
  if (!el || !cfg || typeof Chart === "undefined") return;
  cfg = JSON.parse(JSON.stringify(cfg));
  if (cfg.options && cfg.options._lineLegend) {
    delete cfg.options._lineLegend;
    cfg.options.plugins.legend.labels.generateLabels = function (ch) {
      return Chart.defaults.plugins.legend.labels.generateLabels(ch).map(function (l) {
        return Object.assign({}, l, {pointStyle: "line", lineWidth: 3, lineDash: ch.data.datasets[l.datasetIndex].borderDash || []});
      });
    };
  }
  window.ctlbCharts[cid] = new Chart(el, cfg);
};
