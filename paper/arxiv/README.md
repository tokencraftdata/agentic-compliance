# TradeGauntlet paper: arXiv version

`main.tex` is **TradeGauntlet: Evaluating Compliance Controls for Autonomous
Trading Agents**, using a community preprint template
([arxiv.sty](https://github.com/kourgeorge/arxiv-style) by George Kour). Edit
`main.tex` directly.

| File | Contents |
| --- | --- |
| `main.tex` | The paper. References are an inline `thebibliography`. |
| `arxiv.sty` | The template style file, unmodified. |
| `figures/` | Figures as vector PDFs. |
| `figures.py` | Draws every figure from the saved results under `results/` (needs matplotlib and numpy): `python paper/arxiv/figures.py`. |

## Build

Needs a TeX distribution with `latexmk` (TeX Live: `texlive-latex-recommended`,
`texlive-latex-extra`, `texlive-fonts-recommended`).

```sh
cd paper/arxiv
latexmk -pdf main.tex
```

The PDF can also be built with Tectonic 0.17.0 (XeTeX):

```sh
tectonic --keep-logs main.tex
```

The rendered copy is kept at `output/pdf/tradegauntlet_arxiv.pdf`. Check the build
log for undefined references and inspect the PDF after each edit. Fonts should be
embedded and figures readable at the paper's final size.

## Published version

Version 1 of this paper is
[arXiv:2611.18493](https://arxiv.org/abs/2611.18493). This source is ahead of it:
it adds the ODD model description, the common-random-numbers variance check and the
common test set, and is intended as v2. The Winter Simulation
Conference version is in [`../wsc/`](../wsc/README.md).
