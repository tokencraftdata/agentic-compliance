# TradeGauntlet paper: Winter Simulation Conference version

`main.tex` is **TradeGauntlet: A Replayable Order-Book Simulation for Testing
Trading Compliance Controls**, prepared for WSC 2027 from the arXiv version
([arXiv:2611.18493](https://arxiv.org/abs/2611.18493), source in
[`../arxiv/`](../arxiv/)).

Changes from the arXiv version:

- Leads with the simulation model, the paired (common-random-numbers) design, and
  the calibration and ABIDES check of the price response.
- Drops the LLM-agent study and the regulatory discussion; the companion preprint
  is cited for the LLM results.
- Drops the appendices. The step-response boundary is stated as a proposition, and
  the stylized-facts, real-path, robustness and execution-quality tables move into
  the main text.
- Uses WSC author-date citations (`references.bib`, `wsc.bst`).

WSC full papers must be 5 to 12 pages, including references and author
biographies. This build is 12 pages.

| File | Contents |
| --- | --- |
| `main.tex` | The paper |
| `references.bib` | Bibliography (subset of the arXiv version's references) |
| `wscpaperproc.cls`, `wsc.sty`, `wscsetup.sty`, `wscbib.tex`, `wsc.bst` | WSC 2026 author kit, unmodified |
| `figures/` | `calibration.pdf`, drawn by `../arxiv/figures.py` |

## Build

```sh
cd paper/wsc
latexmk -pdf main.tex
```

The rendered copy is kept at `output/pdf/tradegauntlet_wsc.pdf`.

## Before submitting

- Replace the five author-kit files with the WSC 2027 kit when it is published
  (the 2026 kit sets the running header to the 2026 proceedings).
- Fill in the author biographies (research interests and email addresses).
