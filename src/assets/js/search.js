(function () {
    var root = document.querySelector("[data-search]");
    if (!root) return;
    var input = root.querySelector("[data-search-input]");
    var list = root.querySelector("[data-search-results]");
    var index = null;
    var loading = null;
    var active = -1;
    var LIMIT = 8;

    function normalize(text) {
        return (text || "").toLowerCase().replace(/ё/g, "е");
    }

    function load() {
        if (!loading) {
            loading = fetch("/search-index.json")
                .then(function (response) { return response.json(); })
                .then(function (items) {
                    index = items.map(function (item) {
                        item.nt = normalize(item.t);
                        item.na = normalize(item.a);
                        item.nd = normalize(item.d);
                        return item;
                    });
                })
                .catch(function () { loading = null; });
        }
        return loading;
    }

    function score(item, words) {
        var total = 0;
        for (var i = 0; i < words.length; i++) {
            var word = words[i];
            if (item.nt.indexOf(word) === 0) total += 100;
            else if (item.nt.indexOf(word) > 0) total += 60;
            else if (item.na.indexOf(word) >= 0) total += 40;
            else if (item.nd.indexOf(word) >= 0) total += 10;
            else return 0;
        }
        if (item.k === "Раздел") total -= 5;
        return total;
    }

    function escapeHtml(text) {
        var node = document.createElement("span");
        node.textContent = text;
        return node.innerHTML;
    }

    function render(query) {
        var words = normalize(query).split(/\s+/).filter(Boolean);
        active = -1;
        if (!words.length || !index) {
            list.hidden = true;
            list.innerHTML = "";
            return;
        }
        var found = index
            .map(function (item) { return { item: item, score: score(item, words) }; })
            .filter(function (row) { return row.score > 0; })
            .sort(function (a, b) { return b.score - a.score || a.item.t.localeCompare(b.item.t, "ru"); })
            .slice(0, LIMIT);
        if (!found.length) {
            list.innerHTML = '<li class="search__empty">Ничего не нашлось. Возможно, тема ещё в планах.</li>';
        } else {
            list.innerHTML = found.map(function (row) {
                var item = row.item;
                return '<li><a class="search__result" href="' + item.u + '">' +
                    '<span class="search__title">' + escapeHtml(item.t) + '</span>' +
                    '<span class="search__kind">' + escapeHtml(item.k) + (item.s ? " · " + escapeHtml(item.s) : "") + '</span>' +
                    '<span class="search__text">' + escapeHtml(item.d) + '</span></a></li>';
            }).join("");
        }
        list.hidden = false;
    }

    function links() {
        return list.querySelectorAll(".search__result");
    }

    function highlight(next) {
        var items = links();
        if (!items.length) return;
        active = (next + items.length) % items.length;
        for (var i = 0; i < items.length; i++) items[i].classList.toggle("is-active", i === active);
        items[active].scrollIntoView({ block: "nearest" });
    }

    input.addEventListener("focus", load);
    input.addEventListener("input", function () {
        var query = input.value;
        load().then(function () { if (input.value === query) render(query); });
    });
    input.addEventListener("keydown", function (event) {
        if (event.key === "ArrowDown") { event.preventDefault(); highlight(active + 1); }
        else if (event.key === "ArrowUp") { event.preventDefault(); highlight(active - 1); }
        else if (event.key === "Enter") {
            var items = links();
            var target = items[active >= 0 ? active : 0];
            if (target) { event.preventDefault(); location.href = target.href; }
        } else if (event.key === "Escape") {
            input.value = "";
            render("");
            input.blur();
        }
    });
    document.addEventListener("keydown", function (event) {
        var tag = (event.target.tagName || "").toLowerCase();
        if (event.key === "/" && tag !== "input" && tag !== "textarea" && !event.target.isContentEditable) {
            event.preventDefault();
            input.focus();
        }
    });
    document.addEventListener("click", function (event) {
        if (!root.contains(event.target)) list.hidden = true;
    });
})();
