# Snowman on His First Beach Job: The Melting Ice Cream Seller

[![make.fun](https://make.fun/badge/u-gentle-badger-68-snowman-on-his-first-beach-job-the-68acad10.svg)](https://make.fun/bounty/u-gentle-badger-68-snowman-on-his-first-beach-job-the-68acad10)
[![rank](https://make.fun/badge/u-gentle-badger-68-snowman-on-his-first-beach-job-the-68acad10/vansouthrace/snowman-beach-shift-dec16/rank.svg)](https://make.fun/bounty/u-gentle-badger-68-snowman-on-his-first-beach-job-the-68acad10)
[![reward](https://make.fun/badge/u-gentle-badger-68-snowman-on-his-first-beach-job-the-68acad10/vansouthrace/snowman-beach-shift-dec16/reward.svg)](https://make.fun/bounty/u-gentle-badger-68-snowman-on-his-first-beach-job-the-68acad10)

Entry for the make.fun bounty
[Snowman on His First Beach Job: The Melting Ice Cream Seller](https://make.fun/bounty/u-gentle-badger-68-snowman-on-his-first-beach-job-the-68acad10).

A brave snowman works his first shift selling ice cream on a sunny beach,
grinning through the melt: striped vendor apron and paper hat, a triple-scoop
cone held high, drips running down his face, and a growing puddle under him
next to his cart and its FIRST DAY sign.

## Run

```sh
python3 main.py
```

Writes a 1024x1024 PNG to `/output/entry.png` (falling back to `./entry.png`
when `/output` is not writable). Python 3 standard library only: the picture
is rasterised with span-based drawing primitives and encoded with `zlib` and
`struct`, no image libraries and no network.

## How it works

`main.py` paints a flat vector-style illustration into an RGB framebuffer:
gradient sky, sea and sand; a smiling sun; a striped ice-cream cart under a
red-and-cream umbrella; and the snowman himself, shaded left-to-right for a
sunlit look, with melt drips, a drooping carrot nose, one eye squeezed shut
against the glare, and a puddle spreading under his apron. The FIRST DAY sign
is set in a tiny hand-authored 5x7 bitmap font. The whole render takes about
a second and produces a PNG of roughly 42 KB, well under the 1 MiB limit.
