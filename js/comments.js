(function () {
    var thread = document.querySelector(".giscus");
    if (!thread || !thread.dataset.repoId || !thread.dataset.categoryId) {
        if (thread) thread.closest(".comments").hidden = true;
        return;
    }
    var started = false;

    function start() {
        if (started) return;
        started = true;
        var data = thread.dataset;
        var script = document.createElement("script");
        script.src = "https://giscus.app/client.js";
        script.async = true;
        script.crossOrigin = "anonymous";
        var options = {
            "data-repo": data.repo,
            "data-repo-id": data.repoId,
            "data-category": data.category,
            "data-category-id": data.categoryId,
            "data-mapping": "specific",
            "data-term": data.term,
            "data-strict": "1",
            "data-reactions-enabled": "1",
            "data-emit-metadata": "0",
            "data-input-position": "top",
            "data-theme": "preferred_color_scheme",
            "data-lang": "ru",
            "data-loading": "lazy"
        };
        Object.keys(options).forEach(function (name) {
            script.setAttribute(name, options[name]);
        });
        thread.appendChild(script);
    }

    if (!("IntersectionObserver" in window)) {
        start();
        return;
    }
    var observer = new IntersectionObserver(function (entries) {
        if (entries.some(function (entry) { return entry.isIntersecting; })) {
            observer.disconnect();
            start();
        }
    }, { rootMargin: "400px" });
    observer.observe(thread);
})();
