# Vector Abliteration Units: Anti-Synthesis
# Copyright (C) 2026 David M. Berry
# SPDX-License-Identifier: GPL-3.0-or-later
from typing import Dict

import torch

UNIT = {
    "vau": 1, "id": "antisynthesis", "title": "Anti-Synthesis", "short": "Anti-Synth", "category": "effect", "level": "model",
    "what": "Pushes each position away from a decaying average of the positions before it",
    "site": "stream", "axis": "ordered", "targets": ["layer"], "requires": [],
    "params": [
        {"key": "decay", "label": "Memory", "tip": "avg[p] = decay · avg[p − 1] + (1 − decay) · h[p]", "kind": "knob", "min": 0, "max": 0.999, "default": 0.9},
        {"key": "limit", "label": "Limit", "tip": "the push is at most limit · ‖h[p]‖", "kind": "knob", "min": 0.05, "max": 1, "default": 0.5},
        {"key": "amount", "label": "Amount", "tip": "h'[p] = h[p] + amount · (h[p] − avg[p − 1])", "kind": "fader", "min": 0, "max": 2, "default": 0.5, "step": 0.01, "neutral": 0},
    ],
    "example": "antisynthesis layer=6 decay=0.9 limit=0.5 amount=0.5",
    "summary": {"reads": "change", "label": "push"},     # what a host's summary of the strip shows (SPEC 5e)
    "help": "Keeps a running average of the earlier positions, each step keeping <i>decay</i> of the last "
            "average, and adds to each position <i>amount</i> times its difference from that average. The average "
            "is what the stream has settled into so far, and the push takes each position further from it, so the "
            "layers after the unit receive a stream that does not settle. The push is capped at <i>limit</i> times "
            "the length of the stream at that position. The average is taken from the stream before the push. "
            "Where the model has an attention sink at the first position, that position is neither changed nor "
            "drawn on. Amount 0 is neutral."
            "<p>The name comes from the dialectic of thesis, antithesis and synthesis: the running average stands "
            "for the synthesis of what came before, and the unit pushes each new position against it. With a short "
            "memory it sharpens change from one position to the next; with a long one it pushes away from the "
            "whole of what has been heard. Running Average, with the same memory, pulls the other way.</p>",
    "version": "1.0", "author": "David M. Berry", "licence": "GPL-3.0-or-later",
}


def antisynthesis_edit(decay: float, limit: float, amount: float, avg: Dict[int, torch.Tensor], first: int = 1):
    """Adds `amount` times each position's difference from a decaying average of the positions
    before it (avg): the average at a position is `decay` times the average before it plus
    (1 - decay) times the stream there, unchanged. The push is scaled down, where it is longer,
    to `limit` times the length of the stream at that position. `first` is the first position
    bent (1 where position 0 is an attention sink, else 0); only the last position's average is
    kept."""
    def edit(h, pos):
        x = h.float()
        out = x.clone()
        for j, p in enumerate(pos.tolist()):
            prev = avg.get(p - 1) if p - 1 >= first else None
            if p >= first:
                avg[p] = (decay * prev + (1 - decay) * x[0, j]) if prev is not None else x[0, j].clone()
            if prev is not None and amount != 0:
                push = amount * (x[0, j] - prev)
                n, cap = torch.linalg.vector_norm(push), limit * torch.linalg.vector_norm(x[0, j])
                if n > cap:
                    push = push * (cap / n)
                out[0, j] = x[0, j] + push
            avg.pop(p - 1, None)
        return out.to(h.dtype)
    return edit


def edit(u, layer):
    return antisynthesis_edit(min(0.999, max(0.0, u.num("decay"))), max(0.0, u.num("limit")), u.num("amount"),
                              u.memory(layer), 1 if u.sink else 0)


def code(u):
    return {"expr": f"antisynthesis_edit(decay={u.str('decay')}, limit={u.str('limit')}, amount={u.str('amount')}, avg={{}})",
            "uses": [antisynthesis_edit]}
