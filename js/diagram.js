(function () {
    var VERSION = "10.9.1";
    if (!document.querySelector(".mermaid")) return;
    var script = document.createElement("script");
    script.src = "https://cdn.jsdelivr.net/npm/mermaid@" + VERSION + "/dist/mermaid.min.js";
    script.onload = function () {
        var dark = window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches;
        window.mermaid.initialize({ startOnLoad: false, theme: dark ? "dark" : "neutral", fontFamily: "inherit" });
        window.mermaid.run({ querySelector: ".mermaid" }).then(function () {
            document.querySelectorAll("pre.mermaid").forEach(function (block) {
                block.scrollLeft = (block.scrollWidth - block.clientWidth) / 2;
            });
        });
    };
    document.head.appendChild(script);
})();
