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

The revised PDF was also built with Tectonic 0.17.0 (XeTeX):

```sh
tectonic --keep-logs main.tex
```

The rendered copy is kept at `output/pdf/tradegauntlet_arxiv.pdf`. Check the build
log for undefined references and inspect the PDF after each edit. Fonts should be
embedded and figures readable at the paper's final size.

## Published version

This source is the version posted as
[arXiv:2611.18493](https://arxiv.org/abs/2611.18493). The submitted bundle is
`output/arxiv/tradegauntlet_arxiv_source.tar.gz` (`main.tex`, `arxiv.sty` and the
referenced figures). Experiment code and evidence are pinned to `a0d736f` in the
paper. The Winter Simulation Conference version is in [`../wsc/`](../wsc/README.md).
