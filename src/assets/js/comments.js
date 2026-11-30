(function () {
    var thread = document.getElementById("disqus_thread");
    if (!thread || !thread.dataset.shortname) return;
    var started = false;

    function start() {
        if (started) return;
        started = true;
        window.disqus_config = function () {
            this.page.url = thread.dataset.url;
            this.page.identifier = thread.dataset.identifier;
        };
        var script = document.createElement("script");
        script.src = "https://" + thread.dataset.shortname + ".disqus.com/embed.js";
        script.setAttribute("data-timestamp", String(Date.now()));
        document.body.appendChild(script);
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
