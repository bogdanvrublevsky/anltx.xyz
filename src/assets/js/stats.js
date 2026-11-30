(function () {
    function erf(x) {
        var sign = x < 0 ? -1 : 1;
        x = Math.abs(x);
        var t = 1 / (1 + 0.3275911 * x);
        var y = 1 - ((((1.061405429 * t - 1.453152027) * t + 1.421413741) * t - 0.284496736) * t + 0.254829592) * t * Math.exp(-x * x);
        return sign * y;
    }

    function normCdf(z) {
        return 0.5 * (1 + erf(z / Math.SQRT2));
    }

    function normInv(p) {
        var a = [-39.69683028665376, 220.9460984245205, -275.9285104469687, 138.357751867269, -30.66479806614716, 2.506628277459239];
        var b = [-54.47609879822406, 161.5858368580409, -155.6989798598866, 66.80131188771972, -13.28068155288572];
        var c = [-0.007784894002430293, -0.3223964580411365, -2.400758277161838, -2.549732539343734, 4.374664141464968, 2.938163982698783];
        var d = [0.007784695709041462, 0.3224671290700398, 2.445134137142996, 3.754408661907416];
        var low = 0.02425, q, r;
        if (p < low) {
            q = Math.sqrt(-2 * Math.log(p));
            return (((((c[0] * q + c[1]) * q + c[2]) * q + c[3]) * q + c[4]) * q + c[5]) / ((((d[0] * q + d[1]) * q + d[2]) * q + d[3]) * q + 1);
        }
        if (p > 1 - low) {
            q = Math.sqrt(-2 * Math.log(1 - p));
            return -(((((c[0] * q + c[1]) * q + c[2]) * q + c[3]) * q + c[4]) * q + c[5]) / ((((d[0] * q + d[1]) * q + d[2]) * q + d[3]) * q + 1);
        }
        q = p - 0.5;
        r = q * q;
        return (((((a[0] * r + a[1]) * r + a[2]) * r + a[3]) * r + a[4]) * r + a[5]) * q / (((((b[0] * r + b[1]) * r + b[2]) * r + b[3]) * r + b[4]) * r + 1);
    }

    function logGamma(x) {
        var g = [76.18009172947146, -86.50532032941677, 24.01409824083091, -1.231739572450155, 0.1208650973866179e-2, -0.5395239384953e-5];
        var y = x, tmp = x + 5.5, series = 1.000000000190015;
        tmp -= (x + 0.5) * Math.log(tmp);
        for (var i = 0; i < 6; i++) series += g[i] / ++y;
        return -tmp + Math.log(2.5066282746310005 * series / x);
    }

    function gammaQ(a, x) {
        if (x <= 0) return 1;
        var gln = logGamma(a), i, del, sum, ap;
        if (x < a + 1) {
            ap = a;
            sum = del = 1 / a;
            for (i = 0; i < 500; i++) {
                ap += 1;
                del *= x / ap;
                sum += del;
                if (Math.abs(del) < Math.abs(sum) * 1e-14) break;
            }
            return 1 - sum * Math.exp(-x + a * Math.log(x) - gln);
        }
        var b = x + 1 - a, c = 1 / 1e-300, d = 1 / b, h = d, an;
        for (i = 1; i < 500; i++) {
            an = -i * (i - a);
            b += 2;
            d = an * d + b;
            if (Math.abs(d) < 1e-300) d = 1e-300;
            c = b + an / c;
            if (Math.abs(c) < 1e-300) c = 1e-300;
            d = 1 / d;
            del = d * c;
            h *= del;
            if (Math.abs(del - 1) < 1e-14) break;
        }
        return Math.exp(-x + a * Math.log(x) - gln) * h;
    }

    function chiSquareP(statistic, df) {
        return gammaQ(df / 2, statistic / 2);
    }

    function format(value, digits) {
        return value.toLocaleString("ru-RU", { maximumFractionDigits: digits === undefined ? 0 : digits });
    }

    function formatP(p) {
        return p < 0.0001 ? "< 0,0001" : format(p, 4);
    }

    function field(label, name, value, attrs) {
        return '<label class="widget__field"><span>' + label + '</span><input name="' + name + '" value="' + value + '" ' + (attrs || 'type="number" step="any"') + '></label>';
    }

    function read(form, name) {
        return parseFloat(String(form.elements[name].value).replace(",", "."));
    }

    window.Stats = { normCdf: normCdf, normInv: normInv, chiSquareP: chiSquareP, format: format, formatP: formatP, field: field, read: read };
})();
