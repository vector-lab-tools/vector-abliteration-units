// Vector Abliteration Units: the Antithesis unit's explainer, an animated figure of what antithesis.py computes.
// Copyright (C) 2026 David M. Berry. SPDX-License-Identifier: GPL-3.0-or-later
// Drawn by the explainer runtime (vau/explain/explain.js), which must be loaded first.
(function (X) {
  "use strict";
  if (!X) return;
  var H = X.h, T = H.T, TM = H.TM, R = H.R, L = H.L, f2 = H.f2, gauss = H.gauss, lerp = H.lerp, stage = H.stage;

  /* ---------- Antithesis: a reflection through the mean along the first principal directions ---------- */
  var N = 32, K = 8;
  function cx(i) { return 30 + i * 11.4; }
  function val(i) { return gauss(i + 5) * 46 * Math.exp(-i / 14); }   // the stream less the mean, falling with rank
  X.register("antithesis", {
    caption: "The stream less its corpus mean, along the layer's principal directions ranked by spread; the "
      + "outlines are the stream as it was. Along the first <i>axes</i> directions (shaded) it is reflected "
      + "through the mean: <code>h' = h − 2a · x Vᵀ V</code>. At amount 0.5 those coordinates sit at the mean, "
      + "at 1 on its other side; the rest are left as they are.",
    examples: "amount 0, 0.5 and 1, axes 8",
    still: 3000 * 2 + 1500, draw: function (t) {
    var AS = [0, 0.5, 1], st = stage(t, 3, 3000, 900), a = lerp(AS[st.prev], AS[st.i], st.k);
    var Y = 104, s = "", i;
    s += R(cx(0) - 6, 26, cx(K - 1) - cx(0) + 12, 156, "f-acc", ' opacity="0.07"');
    s += T(cx(0) - 4, 20, "axes 1 to " + K + ": reflected", "f-acc t-s");
    s += T(214, 20, "the rest: unchanged", "f-dim t-s");
    s += L(24, Y, 396, Y, "s-line");
    for (i = 0; i < N; i++) {
      var v = val(i), w = i < K ? v * (1 - 2 * a) : v;
      s += R(cx(i) - 4, Y, 8, -v, "s-line", ' fill="none" opacity="0.6"');
      s += R(cx(i) - 4, Y, 8, -w, i < K ? "f-acc" : "f-dim", ' opacity="0.85"');
    }
    s += TM(210, 196, "principal directions, ranked by spread →", "f-dim t-xs");
    s += T(392 - 40, Y - 4, "mean", "f-dim t-xs");
    return { svg: s, read: "amount " + f2(a) + "    h' = h − " + f2(2 * a) + " · x V₁₋₈ᵀ V₁₋₈", setting: st.i };
  } });
})(window.VAUExplain);
