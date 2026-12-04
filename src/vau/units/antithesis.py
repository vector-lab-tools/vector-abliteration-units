# Vector Abliteration Units: Antithesis
# Copyright (C) 2026 David M. Berry
# SPDX-License-Identifier: GPL-3.0-or-later
import math

import torch

UNIT = {
    "vau": 1, "id": "antithesis", "title": "Antithesis", "short": "Antithesis", "category": "effect", "level": "model",
    "what": "Turns the stream into its opposite along its first principal directions",
    "site": "stream", "axis": "ordered", "targets": ["layer"], "requires": ["stats", "pca"],
    "params": [
        {"key": "axes", "label": "Axes", "tip": "the first k principal directions, V₁₋ₖ", "kind": "int", "min": 1, "max": 64, "default": 8},
        {"key": "swing", "label": "Swing", "tip": "a[p] = amount · (1 − cos(π p / swing)) / 2  (0: a = amount at every position)", "kind": "int", "min": 0, "max": 128, "default": 0, "neutral": 0},
        {"key": "amount", "label": "Amount", "tip": "x = h − μ;  h' = h − 2a · x V₁₋ₖᵀ V₁₋ₖ", "kind": "fader", "min": 0, "max": 1, "default": 1, "step": 0.01, "neutral": 0},
    ],
    "example": "antithesis layer=6 axes=8 swing=0 amount=1",
    "summary": {"reads": "change", "label": "turned"},     # what a host's summary of the strip shows (SPEC 5e)
    "help": "Reflects the stream through the reference set's mean along its first <i>axes</i> principal directions "
            "at that layer, the directions in which the stream varies most, and leaves the rest as it is. At amount "
            "1 the stream's place along each of those directions is turned to the opposite side of the mean; at 0.5 "
            "it is set to the mean; at 0 nothing changes. <i>Swing</i> moves between the stream and its opposite "
            "over time: the amount rises from 0 to its setting over <i>swing</i> positions and falls back over the "
            "next <i>swing</i>, on a cosine. Swing 0 holds the amount. Where the model has an attention sink at the "
            "first position, that position is left as it is. Amount 0 is neutral."
            "<p>Antithesis acts at each position by itself, with no memory of the others: it negates what the "
            "stream states there. Anti-Synthesis acts along time, against the average of what came before.</p>",
    "version": "1.0", "author": "David M. Berry", "licence": "GPL-3.0-or-later",
}


def antithesis_edit(mean: torch.Tensor, v: torch.Tensor, amount: float, swing: int = 0, first: int = 1):
    """Reflects the stream (less the corpus mean) along the principal directions `v` (one per row):
    h' = h - 2a · (x vᵀ) v, where a is `amount`, or with `swing` > 0 swings on a cosine from 0 at
    position 0 to `amount` at position `swing` and back, with a period of 2 · swing positions.
    `first` is the first position bent: 1 where position 0 is an attention sink, else 0."""
    def edit(h, pos):
        x = h.float()
        if amount == 0:
            return h
        p = pos.view(1, -1, 1).float()
        a = amount * (1 - torch.cos(math.pi * p / swing)) / 2 if swing > 0 else torch.full_like(p, amount)
        if first:
            a = torch.where(p < first, torch.zeros_like(a), a)
        out = x - 2 * a * (((x - mean) @ v.T) @ v)
        return out.to(h.dtype)
    return edit


def prepare(u):
    for layer in u.layers():          # measured on the unchanged model, before any hook goes on
        u.pca(layer)


def edit(u, layer):
    v = torch.tensor(u.pca(layer), device=u.device)
    k = max(1, min(u.int("axes"), v.shape[0]))
    return antithesis_edit(torch.tensor(u.stats()["mean"][layer], device=u.device), v[:k], u.num("amount"),
                           max(0, u.int("swing")), 1 if u.sink else 0)


def code(u):
    return {"expr": f"antithesis_edit(corpus_mean[layer], principal_directions(layer)[:{u.str('axes')}], "
                    f"amount={u.str('amount')}, swing={u.str('swing')})",
            "note": "the mean and the principal directions are measured over the reference set, model unchanged",
            "uses": [antithesis_edit]}
