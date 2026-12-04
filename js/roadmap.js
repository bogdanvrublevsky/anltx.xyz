document.querySelectorAll("[data-tracks-root]").forEach(function (root) {
    var buttons = root.querySelectorAll("[data-track]");
    var panels = root.querySelectorAll("[data-panel]");
    var selected = null;

    function show(track) {
        if (track) {
            root.dataset.active = track;
        } else {
            delete root.dataset.active;
        }
    }

    function open(track) {
        panels.forEach(function (panel) {
            panel.hidden = panel.dataset.panel !== track;
        });
    }

    open(null);

    buttons.forEach(function (button) {
        var track = button.dataset.track;

        button.addEventListener("click", function () {
            selected = selected === track ? null : track;
            buttons.forEach(function (other) {
                other.setAttribute("aria-pressed", String(other.dataset.track === selected));
            });
            show(selected);
            open(selected);
        });
        button.addEventListener("mouseenter", function () {
            show(track);
        });
        button.addEventListener("mouseleave", function () {
            show(selected);
        });
    });
});

var PUSH_RADIUS = 120;
var PUSH_STRENGTH = 16;
var EASING = 0.12;
var calm = window.matchMedia("(prefers-reduced-motion: reduce)");

document.querySelectorAll(".cloud").forEach(function (cloud) {
    var tags = Array.prototype.slice.call(cloud.querySelectorAll(".cloud__tag")).map(function (element) {
        return { element: element, x: 0, y: 0 };
    });
    var pointer = null;
    var hovered = null;
    var running = false;

    function target(tag) {
        if (!pointer || tag.element === hovered || calm.matches) {
            return { x: 0, y: 0 };
        }
        var element = tag.element;
        var left = element.offsetLeft;
        var top = element.offsetTop;
        var right = left + element.offsetWidth;
        var bottom = top + element.offsetHeight;
        var gap = Math.hypot(Math.max(left - pointer.x, 0, pointer.x - right), Math.max(top - pointer.y, 0, pointer.y - bottom));
        var force = PUSH_STRENGTH * Math.pow(Math.max(0, 1 - gap / PUSH_RADIUS), 2);
        var dx = (left + right) / 2 - pointer.x;
        var dy = (top + bottom) / 2 - pointer.y;
        var length = Math.hypot(dx, dy);
        return length && force ? { x: dx / length * force, y: dy / length * force } : { x: 0, y: 0 };
    }

    function frame() {
        var moving = false;
        tags.forEach(function (tag) {
            var goal = target(tag);
            tag.x += (goal.x - tag.x) * EASING;
            tag.y += (goal.y - tag.y) * EASING;
            if (Math.abs(goal.x - tag.x) > 0.05 || Math.abs(goal.y - tag.y) > 0.05) {
                moving = true;
            } else {
                tag.x = goal.x;
                tag.y = goal.y;
            }
            tag.element.style.translate = tag.x || tag.y ? tag.x.toFixed(2) + "px " + tag.y.toFixed(2) + "px" : "";
        });
        running = moving;
        if (moving) {
            requestAnimationFrame(frame);
        }
    }

    function wake() {
        if (!running) {
            running = true;
            requestAnimationFrame(frame);
        }
    }

    cloud.addEventListener("pointermove", function (event) {
        var box = cloud.getBoundingClientRect();
        pointer = { x: event.clientX - box.left, y: event.clientY - box.top };
        hovered = event.target.closest(".cloud__tag");
        wake();
    });
    cloud.addEventListener("pointerleave", function () {
        pointer = null;
        hovered = null;
        wake();
    });
});
