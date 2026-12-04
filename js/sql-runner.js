(function () {
    var blocks = document.querySelectorAll("pre.code > code.language-sql");
    if (!blocks.length) return;

    var ENGINE = "/vendor/pglite/index.js";
    var DATA = "/dataset/";
    var LIMIT = 200;
    var RAW_TYPES = [1082, 1083, 1114, 1184, 1186];
    var NUMERIC_TYPES = [20, 21, 23, 700, 701, 1700];
    var engine = null;
    var listeners = [];

    function announce(text) {
        listeners.forEach(function (listener) { listener(text); });
    }

    function megabytes(bytes) {
        return (bytes / 1024 / 1024).toFixed(1).replace(".", ",") + " МБ";
    }

    async function unpack(response) {
        var bytes = new Uint8Array(await response.arrayBuffer());
        if (bytes[0] === 0x1f && bytes[1] === 0x8b) {
            var stream = new Blob([bytes]).stream().pipeThrough(new DecompressionStream("gzip"));
            return new Response(stream).blob();
        }
        return new Blob([bytes]);
    }

    async function fetchOk(url) {
        var response = await fetch(url);
        if (!response.ok) throw new Error("не удалось загрузить " + url + " (" + response.status + ")");
        return response;
    }

    async function forget(current) {
        if (!indexedDB.databases) return;
        var databases = await indexedDB.databases();
        databases.forEach(function (database) {
            if (database.name && database.name.indexOf("/pglite/anltx-") === 0 && database.name !== "/pglite/" + current) {
                indexedDB.deleteDatabase(database.name);
            }
        });
    }

    async function start() {
        var manifest = await (await fetchOk(DATA + "manifest.json")).json();
        var name = "anltx-" + manifest.version;
        announce("Запускаю PostgreSQL в браузере…");
        var module = await import(ENGINE);
        var db = await module.PGlite.create("idb://" + name);
        var check = await db.query("SELECT to_regclass('public.events') IS NOT NULL AS ready");
        if (!check.rows[0].ready) {
            var total = manifest.tables.reduce(function (sum, table) { return sum + table.bytes; }, 0);
            var done = 0;
            await db.exec("BEGIN");
            try {
                await db.exec(await (await fetchOk(DATA + "schema.sql")).text());
                for (var i = 0; i < manifest.tables.length; i++) {
                    var table = manifest.tables[i];
                    announce("Загружаю учебный датасет: " + megabytes(done) + " из " + megabytes(total) + ", таблица " + table.name);
                    var blob = await unpack(await fetchOk(DATA + table.name + ".csv.gz"));
                    await db.query("COPY " + table.name + " FROM '/dev/blob' WITH (FORMAT csv, HEADER true)", [], { blob: blob });
                    done += table.bytes;
                }
                announce("Строю индексы…");
                await db.exec(await (await fetchOk(DATA + "keys.sql")).text());
                await db.exec("COMMIT");
            } catch (error) {
                await db.exec("ROLLBACK");
                throw error;
            }
            announce("Готовлю статистику для планировщика…");
            await db.exec("ANALYZE");
        }
        forget(name);
        return db;
    }

    function ready() {
        if (!engine) {
            engine = start().catch(function (error) {
                engine = null;
                throw error;
            });
        }
        return engine;
    }

    var queue = Promise.resolve();

    function execute(sql) {
        var job = queue.then(function () { return executeNow(sql); });
        queue = job.catch(function () {});
        return job;
    }

    async function executeNow(sql) {
        var db = await ready();
        var parsers = {};
        RAW_TYPES.forEach(function (type) { parsers[type] = function (value) { return value; }; });
        await db.exec("BEGIN");
        try {
            await db.exec("SET LOCAL statement_timeout = '20s'");
            var started = performance.now();
            var results = await db.exec(sql, { rowMode: "array", parsers: parsers });
            var elapsed = performance.now() - started;
            var shown = results.filter(function (result) { return result.fields.length; }).pop() || results[results.length - 1];
            return { result: shown, elapsed: elapsed };
        } finally {
            await db.exec("ROLLBACK");
        }
    }

    function format(value) {
        if (value === null || value === undefined) return null;
        if (Array.isArray(value)) return "{" + value.map(function (item) { return item === null ? "NULL" : String(item); }).join(",") + "}";
        if (value instanceof Date) return value.toISOString();
        if (typeof value === "object") return JSON.stringify(value);
        return String(value);
    }

    function cell(tag, text, numeric) {
        var node = document.createElement(tag);
        if (text === null) {
            node.textContent = "NULL";
            node.className = "runner__null";
        } else {
            node.textContent = text;
        }
        if (numeric) node.classList.add("runner__number");
        return node;
    }

    function render(output, outcome) {
        var result = outcome.result;
        output.innerHTML = "";
        var meta = document.createElement("p");
        meta.className = "runner__meta";
        var time = Math.round(outcome.elapsed) + " мс";
        if (!result || !result.fields.length) {
            meta.textContent = "Запрос выполнен за " + time + ". Изменения откатываются, данные остаются прежними.";
            output.appendChild(meta);
            return;
        }
        var rows = result.rows;
        var numeric = result.fields.map(function (field) { return NUMERIC_TYPES.indexOf(field.dataTypeID) >= 0; });
        var wrapper = document.createElement("div");
        wrapper.className = "table runner__table";
        var table = document.createElement("table");
        var head = table.createTHead().insertRow();
        result.fields.forEach(function (field, index) { head.appendChild(cell("th", field.name, numeric[index])); });
        var body = table.createTBody();
        rows.slice(0, LIMIT).forEach(function (row) {
            var line = body.insertRow();
            row.forEach(function (value, index) { line.appendChild(cell("td", format(value), numeric[index])); });
        });
        wrapper.appendChild(table);
        var count = rows.length > LIMIT ? "Показаны первые " + LIMIT + " строк из " + rows.length : "Строк: " + rows.length;
        meta.textContent = count + " · " + time;
        output.appendChild(wrapper);
        output.appendChild(meta);
    }

    function failure(output, error) {
        output.innerHTML = "";
        var node = document.createElement("p");
        node.className = "runner__error";
        node.textContent = error && error.message ? error.message : String(error);
        output.appendChild(node);
    }

    blocks.forEach(function (code) {
        var pre = code.parentNode;
        var original = code.innerHTML;
        code.setAttribute("contenteditable", "plaintext-only");
        code.setAttribute("spellcheck", "false");

        var bar = document.createElement("div");
        bar.className = "runner";
        var run = document.createElement("button");
        run.type = "button";
        run.className = "runner__run";
        run.textContent = "Выполнить";
        var reset = document.createElement("button");
        reset.type = "button";
        reset.className = "runner__reset";
        reset.textContent = "Вернуть исходный запрос";
        reset.hidden = true;
        var status = document.createElement("span");
        status.className = "runner__status";
        status.setAttribute("aria-live", "polite");
        bar.append(run, reset, status);
        var output = document.createElement("div");
        output.className = "runner__output";
        pre.after(bar, output);

        code.addEventListener("input", function () { reset.hidden = false; });
        reset.addEventListener("click", function () {
            code.innerHTML = original;
            reset.hidden = true;
        });

        async function go() {
            run.disabled = true;
            status.textContent = "Выполняю…";
            var listener = function (text) { status.textContent = text; };
            listeners.push(listener);
            try {
                render(output, await execute(code.textContent));
                status.textContent = "";
            } catch (error) {
                failure(output, error);
                status.textContent = "";
            } finally {
                listeners.splice(listeners.indexOf(listener), 1);
                run.disabled = false;
            }
        }

        run.addEventListener("click", go);
        code.addEventListener("keydown", function (event) {
            if (event.key === "Enter" && (event.ctrlKey || event.metaKey)) {
                event.preventDefault();
                go();
            }
        });
    });
})();
