(function () {
    var S = window.Stats;
    document.querySelectorAll('[data-widget="sample-size"]').forEach(function (root) {
        root.innerHTML =
            '<form class="widget__form">' +
            '<label class="widget__field"><span>Тип метрики</span><select name="kind"><option value="conversion">Конверсия (доля)</option><option value="mean">Среднее (чек, время)</option></select></label>' +
            S.field("Текущая конверсия, %", "baseline", "5") +
            S.field("Текущее среднее", "mean", "1000") +
            S.field("Стандартное отклонение", "sd", "1500") +
            S.field("MDE, относительный, %", "mde", "5") +
            S.field("Уровень значимости α", "alpha", "0.05") +
            S.field("Мощность 1 − β", "power", "0.8") +
            S.field("Пользователей в день на весь тест", "traffic", "10000") +
            '</form><div class="widget__result" aria-live="polite"></div>';
        var form = root.querySelector("form");
        var result = root.querySelector(".widget__result");

        function toggle() {
            var conversion = form.elements.kind.value === "conversion";
            form.elements.baseline.closest("label").hidden = !conversion;
            form.elements.mean.closest("label").hidden = conversion;
            form.elements.sd.closest("label").hidden = conversion;
        }

        function stat(value, label) {
            return '<div class="widget__stat"><b>' + value + '</b><span>' + label + '</span></div>';
        }

        function update() {
            toggle();
            var alpha = S.read(form, "alpha");
            var power = S.read(form, "power");
            var mde = S.read(form, "mde") / 100;
            var traffic = S.read(form, "traffic");
            if (!(alpha > 0 && alpha < 1 && power > 0 && power < 1 && mde > 0)) {
                result.textContent = "Проверьте параметры: α и мощность от 0 до 1, MDE больше нуля.";
                return;
            }
            var zAlpha = S.normInv(1 - alpha / 2);
            var zBeta = S.normInv(power);
            var n;
            if (form.elements.kind.value === "conversion") {
                var p1 = S.read(form, "baseline") / 100;
                var p2 = p1 * (1 + mde);
                if (!(p1 > 0 && p2 < 1)) {
                    result.textContent = "Конверсия должна быть больше 0%, а с учётом эффекта — меньше 100%.";
                    return;
                }
                var pooled = (p1 + p2) / 2;
                n = Math.pow(zAlpha * Math.sqrt(2 * pooled * (1 - pooled)) + zBeta * Math.sqrt(p1 * (1 - p1) + p2 * (1 - p2)), 2) / Math.pow(p2 - p1, 2);
            } else {
                var mean = S.read(form, "mean");
                var sd = S.read(form, "sd");
                var delta = mean * mde;
                if (!(sd > 0 && delta > 0)) {
                    result.textContent = "Нужны положительные среднее и стандартное отклонение.";
                    return;
                }
                n = 2 * Math.pow(zAlpha + zBeta, 2) * sd * sd / (delta * delta);
            }
            n = Math.ceil(n);
            var days = traffic > 0 ? Math.ceil(2 * n / traffic) : 0;
            result.innerHTML =
                stat(S.format(n), "пользователей в каждой группе") +
                stat(S.format(2 * n), "всего в тесте A/B") +
                (days ? stat(S.format(days), days < 7 ? "дн. — но держите тест минимум неделю" : "дн. при текущем трафике") : "");
        }

        form.addEventListener("input", update);
        form.addEventListener("submit", function (event) { event.preventDefault(); });
        update();
    });
})();
