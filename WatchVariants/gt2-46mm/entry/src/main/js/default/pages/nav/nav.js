import bridge from '../../common/bridge.js';

// Indexed by ManeuverType on the iPhone
var ARROWS = ['straight', 'slight-left', 'left', 'sharp-left', 'slight-right', 'right', 'sharp-right',
    'uturn', 'roundabout', 'straight', 'arrive', 'straight'];
var DOTS = 26;       // same number as in nav.hml
var DOT_GAP = 13;    // smallest distance between two dots
var MAP = 240;
var HIDDEN = -500;

function arrowImage(ic) {
    return '/common/images/' + (ARROWS[ic] || 'straight') + '.png';
}

// Spreads the dots evenly along the route (flat [x0, y0, x1, y1, ...])
function routeDots(pts) {
    var dots = [];
    var total = 0;
    var i;
    if (!pts || pts.length < 4) {
        return dots;
    }
    for (i = 2; i < pts.length - 1; i += 2) {
        total += Math.sqrt(Math.pow(pts[i] - pts[i - 2], 2) + Math.pow(pts[i + 1] - pts[i - 1], 2));
    }
    var gap = Math.max(DOT_GAP, total / (DOTS - 1));
    var next = 0;
    var walked = 0;
    for (i = 2; i < pts.length - 1; i += 2) {
        var dx = pts[i] - pts[i - 2];
        var dy = pts[i + 1] - pts[i - 1];
        var len = Math.sqrt(dx * dx + dy * dy);
        while (len > 0 && next <= walked + len + 0.01 && dots.length < DOTS) {
            var k = (next - walked) / len;
            var x = Math.round(pts[i - 2] + dx * k);
            var y = Math.round(pts[i - 1] + dy * k);
            if (x >= 6 && x <= MAP - 6 && y >= 6 && y <= MAP - 6) {
                dots.push([x - 6, y - 6]);
            }
            next += gap;
        }
        walked += len;
    }
    return dots;
}

function initialData() {
    var data = {
        arrowSrc: arrowImage(0),
        distanceText: 'San sang',
        roadText: 'Mo VietWatchNav tren iPhone',
        etaText: '--:--',
        turnX: HIDDEN,
        turnY: HIDDEN
    };
    for (var i = 0; i < DOTS; i++) {
        data['r' + i + 'x'] = HIDDEN;
        data['r' + i + 'y'] = HIDDEN;
    }
    return data;
}

function formatDist(m) {
    if (m < 1000) {
        return Math.max(0, Math.round(m)) + ' m';
    }
    return (m / 1000).toFixed(1) + ' km';
}

function vibrate(level) {
    if (!level || level <= 0) {
        return;
    }
    try {
        var vib = requireModule('@system.vibrator');
        if (vib && vib.vibrate) {
            vib.vibrate({ mode: level >= 2 ? 'long' : 'short' });
        }
    } catch (e) {}
}

function keepScreenOn(enabled) {
    try {
        var br = requireModule('@system.brightness');
        if (br && br.setKeepScreenOn) {
            br.setKeepScreenOn({ keepScreenOn: enabled });
        }
    } catch (e) {}
}

export default {
    data: initialData(),

    onInit: function () {
        keepScreenOn(true);
        var self = this;
        bridge.listen(function (pkt) {
            self.handlePacket(pkt);
        });
        bridge.start(function (problem) {
            if (problem) {
                self.roadText = 'BLE: ' + problem;
                return;
            }
            self.roadText = 'Cho chi duong tu iPhone...';
            bridge.send({ t: 'ping' }, function () {});
        });
    },

    onDestroy: function () {
        keepScreenOn(false);
        bridge.listen(null);
    },

    handlePacket: function (pkt) {
        if (!pkt || !pkt.t) {
            return;
        }
        if (pkt.t === 'stop') {
            this.arrowSrc = arrowImage(0);
            this.distanceText = 'Da dung';
            this.roadText = 'Cho chuyen di moi';
            this.etaText = '--:--';
            this.drawRoute(null, null);
            return;
        }
        if (pkt.t === 'pong') {
            this.roadText = 'Da ket noi iPhone!';
            return;
        }
        if (pkt.t !== 'nav') {
            return;
        }

        this.arrowSrc = arrowImage(pkt.ic || 0);
        this.distanceText = (pkt.st === 3) ? 'Den noi' : formatDist(pkt.d || 0);
        this.roadText = pkt.rd || '';
        this.etaText = formatDist(pkt.td || 0) + ' - ' + (pkt.eta || '--:--');

        vibrate(pkt.vib || 0);
        this.drawRoute(pkt.pts || null, pkt.tn || null);
    },

    drawRoute: function (pts, tn) {
        var dots = routeDots(pts);
        for (var i = 0; i < DOTS; i++) {
            this.place('r' + i + 'x', i < dots.length ? dots[i][0] : HIDDEN);
            this.place('r' + i + 'y', i < dots.length ? dots[i][1] : HIDDEN);
        }
        var turn = tn && tn.length >= 2;
        this.place('turnX', turn ? tn[0] - 9 : HIDDEN);
        this.place('turnY', turn ? tn[1] - 9 : HIDDEN);
    },

    // Every assignment redraws, so skip the ones that change nothing
    place: function (key, value) {
        if (this[key] !== value) {
            this[key] = value;
        }
    }
};
