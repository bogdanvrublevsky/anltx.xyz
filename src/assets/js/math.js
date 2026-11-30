(function () {
    var VERSION = "0.16.11";
    var BASE = "https://cdn.jsdelivr.net/npm/katex@" + VERSION + "/dist/";
    var nodes = document.querySelectorAll(".math");
    if (!nodes.length) return;

    var style = document.createElement("link");
    style.rel = "stylesheet";
    style.href = BASE + "katex.min.css";
    document.head.appendChild(style);

    var script = document.createElement("script");
    script.src = BASE + "katex.min.js";
    script.onload = function () {
        nodes.forEach(function (node) {
            window.katex.render(node.textContent, node, {
                displayMode: node.classList.contains("math--block"),
                throwOnError: false
            });
        });
    };
    document.head.appendChild(script);
})();
