// Vector Abliteration Units: the Anti-Synthesis unit's explainer, an animated figure of what antisynthesis.py computes.
// Copyright (C) 2026 David M. Berry. SPDX-License-Identifier: GPL-3.0-or-later
// Drawn by the explainer runtime (vau/explain/explain.js), which must be loaded first.
(function (X) {
  "use strict";
  if (!X) return;
  var H = X.h, T = H.T, TM = H.TM, R = H.R, L = H.L, clamp = H.clamp, arc = H.arc, cells = H.cells;

  /* ---------- Anti-Synthesis: a push away from the decaying average of the earlier positions ---------- */
  X.register("antisynthesis", {
    caption: "The highlighted position is pushed away from avg, a running average of the positions before it, by "
      + "amount times its difference from that average, capped at limit times its own length. The bars under the "
      + "cells are each earlier position's weight in the average, which falls by <i>decay</i> at each step back: "
      + "<code>h'[p] = h[p] + amount · (h[p] − avg[p − 1])</code>.",
    examples: "memory (decay) 0.9, 0.5 and 0.99",
    still: 9 * 800, draw: function (t) {
    var decays = [0.9, 0.5, 0.99], dc = decays[Math.floor(t / 12000) % 3], amount = 0.5;
    var p = 1 + Math.floor((t % 12000) / 800), NP = 16, y = 74, s = "", i;
    function cx(i) { return 26 + i * 23.2; }
    function wt(i) {                          // the weight of h[i] in avg[p − 1]
      if (p < 2 || i < 1 || i > p - 1) return 0;
      return i === 1 ? Math.pow(dc, p - 2) : (1 - dc) * Math.pow(dc, p - 1 - i);
    }
    for (i = 1; i < p; i++) s += arc(cx(i), cx(p), y - 15, Math.min(26, 6 + (cx(p) - cx(i)) * 0.09), "s-acc", 1 + 2 * wt(i), clamp(wt(i), 0.08, 0.9));
    s = cells(s, y, p, NP, cx, 19, wt);
    if (p >= 2) s += L(cx(p), y - 30, cx(p) + 16, y - 30, "s-acc") + T(cx(p) + 19, y - 27, "away", "f-dim t-xs");
    s += L(10, 160, 394, 160, "s-line");
    for (i = 1; i < p; i++) s += R(cx(i) - 6, 160, 12, -wt(i) * 62, "f-acc", ' opacity="0.85"');
    s += TM(cx(0), y + 30, "sink", "f-dim t-xs");
    s += T(8, 178, "weight of each earlier position in avg[p − 1]", "f-dim t-xs");
    s += T(8, 196, "one cell per position →", "f-dim t-xs");
    var read = "decay " + dc + " · amount " + amount + "    " + (p < 2 ? "position 1 has nothing before it but the sink: unchanged" :
      "h'[" + p + "] = h[" + p + "] + " + amount + " · (h[" + p + "] − avg[" + (p - 1) + "]),   avg[p] = decay · avg[p − 1] + (1 − decay) · h[p]");
    return { svg: s, read: read, setting: Math.floor(t / 12000) % 3 };
  } });
})(window.VAUExplain);
