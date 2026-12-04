(function () {
    var S = window.Stats;
    document.querySelectorAll('[data-widget="srm"]').forEach(function (root) {
        root.innerHTML =
            '<form class="widget__form">' +
            S.field("Пользователей в группах, через «;»", "observed", "50312; 49214", 'type="text" inputmode="numeric"') +
            S.field("Ожидаемые доли, через «;»", "expected", "50; 50", 'type="text" inputmode="numeric"') +
            S.field("Порог p-value", "threshold", "0.001") +
            '</form><div class="widget__result" aria-live="polite"></div>';
        var form = root.querySelector("form");
        var result = root.querySelector(".widget__result");

        function numbers(text) {
            return text.split(";").map(function (part) {
                return parseFloat(part.replace(/\s/g, "").replace(",", "."));
            }).filter(function (value) { return !isNaN(value); });
        }

        function stat(value, label) {
            return '<div class="widget__stat"><b>' + value + '</b><span>' + label + '</span></div>';
        }

        function update() {
            var observed = numbers(form.elements.observed.value);
            var shares = numbers(form.elements.expected.value);
            var threshold = S.read(form, "threshold");
            if (observed.length < 2 || observed.length !== shares.length) {
                result.textContent = "Нужно одинаковое число групп и долей, минимум две. Разделяйте значения точкой с запятой.";
                return;
            }
            var total = observed.reduce(function (a, b) { return a + b; }, 0);
            var shareTotal = shares.reduce(function (a, b) { return a + b; }, 0);
            var statistic = 0;
            var rows = observed.map(function (value, i) {
                var expected = total * shares[i] / shareTotal;
                statistic += Math.pow(value - expected, 2) / expected;
                return '<tr><td>' + String.fromCharCode(65 + i) + '</td><td>' + S.format(value) + '</td><td>' + S.format(expected) + '</td><td>' + S.format(100 * value / total, 2) + '%</td></tr>';
            });
            var p = S.chiSquareP(statistic, observed.length - 1);
            var broken = p < threshold;
            result.innerHTML =
                stat(S.format(statistic, 2), "статистика χ²") +
                stat(S.formatP(p), "p-value") +
                '<p class="widget__verdict ' + (broken ? "is-bad" : "is-good") + '">' +
                (broken
                    ? "⚠ Похоже на SRM: сплит сломан. Результатам теста верить нельзя, пока не найдёте причину."
                    : "✓ Признаков SRM нет: отклонение от ожидаемого сплита в пределах случайности.") +
                '</p><div class="table"><table><thead><tr><th>Группа</th><th>Факт</th><th>Ожидание</th><th>Доля</th></tr></thead><tbody>' +
                rows.join("") + '</tbody></table></div>';
        }

        form.addEventListener("input", update);
        form.addEventListener("submit", function (event) { event.preventDefault(); });
        update();
    });
})();
