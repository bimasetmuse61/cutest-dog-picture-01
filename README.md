# Cutest Dog Picture Showdown — entry by bimasetmuse61

[![make.fun · u-mfnakmal-cutest-dog-picture-showdown-8c1cf79d](https://make.fun/badge/u-mfnakmal-cutest-dog-picture-showdown-8c1cf79d.svg)](https://make.fun/bounty/u-mfnakmal-cutest-dog-picture-showdown-8c1cf79d?utm_source=github&utm_medium=readme&utm_campaign=u-mfnakmal-cutest-dog-picture-showdown-8c1cf79d)
[![rank](https://make.fun/badge/u-mfnakmal-cutest-dog-picture-showdown-8c1cf79d/bimasetmuse61/cutest-dog-picture-01/rank.svg)](https://make.fun/bounty/u-mfnakmal-cutest-dog-picture-showdown-8c1cf79d/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-mfnakmal-cutest-dog-picture-showdown-8c1cf79d)
[![reward](https://make.fun/badge/u-mfnakmal-cutest-dog-picture-showdown-8c1cf79d/bimasetmuse61/cutest-dog-picture-01/reward.svg)](https://make.fun/bounty/u-mfnakmal-cutest-dog-picture-showdown-8c1cf79d?utm_source=github&utm_medium=readme&utm_campaign=u-mfnakmal-cutest-dog-picture-showdown-8c1cf79d)

A deterministic, pure-Python program that draws one AI-generated cute dog
portrait and writes it to `/output/entry.png` — a golden retriever puppy in
warm sunset light, big sparkly eyes, tongue out, wearing a little red
polka-dot bandana, with a butterfly fluttering by its ear.

Entry for the [Cutest Dog Picture Showdown](https://make.fun/c/u-mfnakmal-cutest-dog-picture-showdown-8c1cf79d)
bounty on [make.fun](https://make.fun/r/k6h0aem7) — a house judge compares
entries pairwise on cuteness, charm, composition, craft and originality.

## Run

```sh
python3 main.py
# writes /output/entry.png (1024x1024 PNG, well under the 1 MiB cap)
```

Python 3.13, standard library only (`zlib` + `struct` for the PNG encoder).
No network, no API keys, no files read, no clock — running it twice produces
byte-identical output. It runs in about 4 seconds.

## How the picture is made

`main.py` is a tiny vector-style rasterizer written from scratch: a
framebuffer with soft-edged discs, ellipses, polygons, arcs and strokes,
layered in drawing order (sunset gradient sky → sun glow and bokeh → fluffy
chest → floppy ears → head and forehead tuft → cream muzzle, blush, sparkly
eyes, nose, smile and tongue → red bandana → front paws → fur texture
strokes → butterfly and drifting petals → soft vignette). All shapes are
placed with fixed coordinates and a fixed-seed pseudo-random generator, so
the result is fully deterministic.

## Owner

- GitHub: [bimasetmuse61](https://github.com/bimasetmuse61)
- Payout wallet (Solana): `4a133o5jP9eeKJtJYpbbGyp3h9QXSrsvFeGqUYv79zYu`
  (see `.makefun/owner.json`)
- Referral: https://make.fun/r/k6h0aem7

## License

MIT — see [LICENSE](LICENSE).
