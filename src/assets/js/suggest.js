(function () {
    var body = document.querySelector(".article__body");
    var report = document.querySelector(".js-report");
    if (!body || !report || !window.getSelection) return;

    var limit = 1500;
    var button = document.createElement("a");
    button.className = "suggest";
    button.target = "_blank";
    button.rel = "noopener noreferrer";
    button.textContent = "Предложить правку";
    button.hidden = true;
    document.body.appendChild(button);

    var timer = 0;

    function quoted(text) {
        var clean = text.replace(/\s+\n/g, "\n").trim();
        if (clean.length > limit) clean = clean.slice(0, limit) + "…";
        return clean.split("\n").map(function (line) { return "> " + line; }).join("\n") + "\n\n";
    }

    function hide() {
        button.hidden = true;
    }

    function update() {
        var selection = window.getSelection();
        if (!selection || selection.isCollapsed || !selection.rangeCount) return hide();
        var range = selection.getRangeAt(0);
        if (!body.contains(range.commonAncestorContainer)) return hide();
        var text = selection.toString();
        if (text.trim().length < 3) return hide();

        var url = new URL(report.href);
        url.searchParams.set("problem", quoted(text));
        button.href = url.toString();

        var rect = range.getBoundingClientRect();
        button.hidden = false;
        var width = button.offsetWidth;
        var left = rect.left + rect.width / 2 - width / 2;
        left = Math.max(8, Math.min(left, document.documentElement.clientWidth - width - 8));
        button.style.left = left + window.scrollX + "px";
        button.style.top = rect.bottom + window.scrollY + 10 + "px";
    }

    document.addEventListener("selectionchange", function () {
        clearTimeout(timer);
        timer = setTimeout(update, 250);
    });
    button.addEventListener("click", function () {
        setTimeout(hide, 0);
    });
    window.addEventListener("resize", hide);
})();
