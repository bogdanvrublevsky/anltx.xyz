(function () {
    var buttons = document.querySelectorAll("[data-filter]");
    var terms = document.querySelectorAll(".term");
    var letters = document.querySelectorAll(".letter");

    function apply(category) {
        terms.forEach(function (term) {
            term.hidden = Boolean(category) && term.dataset.category !== category;
        });
        letters.forEach(function (letter) {
            letter.hidden = !letter.querySelector(".term:not([hidden])");
        });
        buttons.forEach(function (button) {
            button.classList.toggle("is-active", button.dataset.filter === category);
        });
    }

    buttons.forEach(function (button) {
        button.addEventListener("click", function () { apply(button.dataset.filter); });
    });

    if (location.hash) {
        var target = document.getElementById(decodeURIComponent(location.hash.slice(1)));
        if (target && target.classList.contains("term")) target.classList.add("is-target");
    }
})();
