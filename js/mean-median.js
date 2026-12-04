(function () {
    var S = window.Stats;
    var BASE = [62, 68, 70, 74, 75, 80, 84, 90, 96];
    var WIDTH = 640, HEIGHT = 160, PAD = 24;

    function median(values) {
        var sorted = values.slice().sort(function (a, b) { return a - b; });
        var mid = sorted.length / 2;
        return sorted.length % 2 ? sorted[Math.floor(mid)] : (sorted[mid - 1] + sorted[mid]) / 2;
    }

    document.querySelectorAll('[data-widget="mean-median"]').forEach(function (root) {
        root.innerHTML =
            '<form class="widget__form">' +
            '<label class="widget__field widget__field--wide"><span>Зарплата директора, тыс. ₽: <b data-out></b></span>' +
            '<input type="range" name="boss" min="100" max="3000" step="10" value="800"></label>' +
            '</form>' +
            '<div class="chart"><svg viewBox="0 0 ' + WIDTH + ' ' + HEIGHT + '" role="img" aria-label="Зарплаты десяти сотрудников, среднее и медиана"></svg>' +
            '<div class="chart__tip" hidden></div></div>' +
            '<div class="widget__result" aria-live="polite"></div>';
        var form = root.querySelector("form");
        var svg = root.querySelector("svg");
        var chart = root.querySelector(".chart");
        var tip = root.querySelector(".chart__tip");
        var out = root.querySelector("[data-out]");
        var result = root.querySelector(".widget__result");

        function stat(value, label) {
            return '<div class="widget__stat"><b>' + value + '</b><span>' + label + '</span></div>';
        }

        var width = WIDTH;

        function update() {
            width = Math.round(chart.clientWidth) || WIDTH;
            svg.setAttribute("viewBox", "0 0 " + width + " " + HEIGHT);
            var boss = S.read(form, "boss");
            out.textContent = S.format(boss);
            var values = BASE.concat([boss]);
            var mean = values.reduce(function (a, b) { return a + b; }, 0) / values.length;
            var med = median(values);
            var max = Math.max(boss, 200);
            var x = function (value) { return PAD + (width - 2 * PAD) * value / max; };
            var axisY = HEIGHT - 30;
            var parts = [];
            [0, 0.25, 0.5, 0.75, 1].forEach(function (share) {
                var tick = max * share;
                parts.push('<line class="chart__grid" x1="' + x(tick) + '" x2="' + x(tick) + '" y1="44" y2="' + axisY + '"/>');
                parts.push('<text class="chart__axis" x="' + x(tick) + '" y="' + (HEIGHT - 10) + '" text-anchor="middle">' + S.format(tick) + '</text>');
            });
            parts.push('<line class="chart__baseline" x1="' + PAD + '" x2="' + (width - PAD) + '" y1="' + axisY + '" y2="' + axisY + '"/>');
            [["median", med, "медиана", 34], ["mean", mean, "среднее", 16]].forEach(function (item) {
                var px = x(item[1]);
                var end = px > width - 140;
                parts.push('<line class="chart__ref chart__ref--' + item[0] + '" x1="' + px + '" x2="' + px + '" y1="' + (item[3] - 10) + '" y2="' + axisY + '"/>');
                parts.push('<text class="chart__label" x="' + (px + (end ? -6 : 6)) + '" y="' + item[3] + '" text-anchor="' + (end ? "end" : "start") + '">' +
                    item[2] + ' ' + S.format(item[1], 1) + '</text>');
            });
            values.forEach(function (value, i) {
                var boss = i === values.length - 1;
                var label = (boss ? "Директор" : "Сотрудник " + (i + 1)) + ": " + S.format(value) + " тыс. ₽";
                parts.push('<circle class="chart__dot' + (boss ? " chart__dot--accent" : "") + '" cx="' + x(value) + '" cy="' + (axisY - 14 - (i % 3) * 16) + '" r="6" data-tip="' + label + '"/>');
            });
            svg.innerHTML = parts.join("");
            var below = values.filter(function (value) { return value < mean; }).length;
            result.innerHTML =
                stat(S.format(mean, 1), "среднее, тыс. ₽") +
                stat(S.format(med, 1), "медиана, тыс. ₽") +
                stat(below + " из 10", "получают меньше среднего");
        }

        svg.addEventListener("pointermove", function (event) {
            var target = event.target.closest("[data-tip]");
            if (!target) {
                tip.hidden = true;
                return;
            }
            var box = chart.getBoundingClientRect();
            tip.textContent = target.getAttribute("data-tip");
            tip.style.left = (event.clientX - box.left + 12) + "px";
            tip.style.top = (event.clientY - box.top - 36) + "px";
            tip.hidden = false;
        });
        svg.addEventListener("pointerleave", function () { tip.hidden = true; });
        form.addEventListener("input", update);
        if ("ResizeObserver" in window) {
            new ResizeObserver(function () {
                if (Math.round(chart.clientWidth) !== width) update();
            }).observe(chart);
        }
        update();
    });
})();
