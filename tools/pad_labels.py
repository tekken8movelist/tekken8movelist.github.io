# -*- coding: utf-8 -*-
"""The pad-label switch: the markup both page families share.

What the switch does, and why the labels are drawn rather than typed, is in
`pad_labels.css`; the behaviour is `pad_labels.js`; the copy is in
`locales.py`. This module is only the two fragments of HTML, so that the
generator, the pipeline-page patcher and the English pipeline builder all
print the same thing and can find each other's output to replace it.

The mapping itself -- 1 = □ / X, 2 = △ / Y, 3 = × / A, 4 = ○ / B -- is the
game's default controller layout (left punch, right punch, left kick, right
kick on the four face buttons), not something this project chose.
"""

from __future__ import annotations

from html import escape


def pad_switch(s: dict) -> str:
    """The title-band switch between 1-4, PlayStation and Xbox labels.

    `PS` and `Xbox` are the same in every language, so they are not locale
    strings; the label, its accessible name and the word for "digits" are.
    """
    return (
        f'<div class="ntgl" id="pdgl" aria-label="{escape(s["padAria"], quote=True)}">'
        f'{s["padLabel"]}<span class="seg">'
        '<button type="button" id="pdn" class="on" aria-pressed="true">'
        f'{s["padNum"]}</button>'
        '<button type="button" id="pdp" aria-pressed="false">PS</button>'
        '<button type="button" id="pdx" aria-pressed="false">Xbox</button>'
        "</span></div>"
    )


def pad_legend(s: dict) -> str:
    """The legend line saying which pad button each number is.

    Not bound to a notation: the numbers are in the text notation too, and a
    reader of either wants to know what to press.
    """
    return f'<div class="lgsub lgpad">{s["legendPad"]}</div>'
