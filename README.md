<p align="center">
  <img src="assets/banner.png" alt="Measured properly. Strict F1 on clean scores: Sheetly 97.4, Audiveris 88.4, oemer 38.5; on phone photos 97.3, 50.4, 9.8" width="900" />
</p>

<p align="center">
  <img src="assets/sheetly-icon.png" alt="Sheetly" width="72" height="72">
</p>

<h1 align="center">OMR Benchmark</h1>

<p align="center">
  <strong>Every input, every engine's raw output, and the scorer — so the accuracy numbers can be recomputed instead of believed.</strong>
</p>

<p align="center">
  <a href="https://www.trysheetly.com/compare/omr-benchmark">Published results and method</a>
</p>

<p align="center">
  <img alt="License CC BY 4.0" src="https://img.shields.io/badge/data-CC%20BY%204.0-blue" />
  <img alt="Python 3, no dependencies" src="https://img.shields.io/badge/python-3.x%20%C2%B7%20stdlib%20only-3776AB" />
  <img alt="91 pages" src="https://img.shields.io/badge/pages-31%20engraved%20%2B%2060%20scanned-brightgreen" />
  <img alt="3 engines" src="https://img.shields.io/badge/engines-3-orange" />
  <img alt="Reproduce in one command" src="https://img.shields.io/badge/reproduce-1%20command%20%C2%B7%20~10s-success" />
</p>

---

## What is this?

Every sheet music scanner advertises an accuracy percentage, and almost none of them say accurate **at what**, measured **how**, on **which** kind of page. This repository is the other thing: a benchmark published with its evidence attached.

It contains the ground-truth notation, the raw MusicXML that three recognition engines produced from identical inputs, and the scorer that turns those two into a number. Running one command reproduces the published table in about ten seconds, using nothing but the Python standard library.

The point is falsifiability. If a figure here were flattering, the files would say so.

## Results

Strict F1 at the note level, scoring page one of each piece — the pages every engine received.

| Suite | Sheetly | Audiveris 5.11.0 | oemer 0.1.x |
|---|---|---|---|
| 31 engraved pages | **97.37%** | 88.43% | 38.45% |
| The same 31 as phone photographs | **97.34%** | 50.43% | 9.81% |
| Drop from clean to photograph | −0.03 pts | −38.00 pts | −28.64 pts |
| Pieces with no usable output | 0 and 0 | 0 and 3 | 8 and 14 |

On 60 systems cut from real scanned pages (OLiMPiC), Sheetly scored **92.3% mean / 99.3% median** with usable output on 60 of 60; Audiveris scored 57.6% / 64.4% on 50 of 60, or 69.2% / 74.4% over only the 50 it transcribed.

Per-piece figures for all 122 scored items are in [`benchmark-results.json`](benchmark-results.json).

## The metric

A transcribed note counts as correct only when its **pitch**, its **onset within the bar** and its **duration** all match the ground truth, with a tolerance of a 64th note on each. Ground truth and transcription are aligned by longest common subsequence under that predicate, so one misread rest costs a bar rather than every bar after it.

| Scored | Not scored |
|---|---|
| Pitch of every pitched note | Rests |
| Onset within the bar | Staff / hand assignment |
| Duration | Enharmonic spelling |
| | Clefs, key and time signatures |
| | Repeats, slurs, articulation, dynamics, lyrics |

Most quoted OMR figures count pitches only, which is why they look so high: a transcription with perfect pitches and broken rhythm scores near 100% on a pitch measure and plays back as a different piece.

## A second metric: OMR-NED

After fair public criticism from the maker of Soundslice — that strict F1
scores only pitched notes, and that the scorer is our own code when
established metrics exist — the repository also carries **OMR-NED**
([arXiv:2506.10488](https://arxiv.org/abs/2506.10488), ISMIR 2025), the
whole-notation normalized edit distance. It is computed with the metric
authors' own tool, [musicdiff](https://github.com/gregchapman-dev/musicdiff),
at default settings; `omr_ned.py` contains no scoring logic of ours.

```bash
pip install musicdiff
python3 omr_ned.py .        # ~15 min; OMR_NED_WORKERS=8 to parallelize
```

| Suite · OMR-NED, mean (missing = 1.0; lower is better) | Sheetly | Audiveris 5.11.0 | oemer 0.1.x |
|---|---|---|---|
| Clean renders (n = 31) | **0.185** | 0.216 | 0.734 |
| Simulated phone photographs (n = 31) | **0.185** | 0.538 | 0.944 |

Sheetly leads both suites under this metric in the October 2026 run. In the
August run **Audiveris led on clean renders** (0.216 to Sheetly's 0.236),
because it read slurs, articulations, dynamics and ornaments that Sheetly did
not read then ([what Sheetly reads now](https://www.trysheetly.com/guides/supported-music-symbols)). Per-piece numbers are in
`omrned-results.json`.

## Reproducing it

```bash
# Clone the repository
git clone https://github.com/officalsheetly/omr-benchmark.git
cd omr-benchmark

# Reproduce the published table — Python 3, no install, no dependencies
python3 score.py .

# Score every page present instead of page one only
python3 score.py . --all-pages

# Score a single pair of files
python3 score.py clean31/ground-truth/joplin-maple-leaf.musicxml \
                 clean31/sheetly/joplin-maple-leaf/p1.musicxml
```

The first command prints the mean, both medians and the transcribed count for each engine on each suite. It takes about ten seconds on a laptop.

## What's in the repository

- **`clean31/`** — 31 engraved pages from public-domain sources: ground truth, plus each engine's transcription
- **`photo31/`** — the same 31 pages after a deterministic phone-photograph degradation
- **`olimpic60/`** — transcriptions of 60 systems from [OLiMPiC](https://github.com/ufal/olimpic-icdar24) (ICDAR 2024), with `select.py`, the rule that chose them, and `samples.txt`, its output
- **`score.py`** — the scorer, lifted from the evaluation harness that produced the published figures
- **`photo_sim.py`** — the degradation model, for inspection: three severities, of which `moderate` was used
- **`manifest.json`** — pieces, pages and measure counts defining each scoring window
- **`benchmark-results.json`** — per-piece results for every engine, plus secondary measures
- **[`COMPETITOR-RUNS.md`](COMPETITOR-RUNS.md)** — the exact CLI invocations, timeouts and failure handling for the competitors
- **`METHOD.txt`** — the method notes shipped with the data

## Suites

**31 engraved pages.** Chosen to break scanners: a four-voice chorale on four staves, a five-voice Palestrina mass movement, the Große Fuge, cross-staff piano writing, tuplets, dense ledger lines, meter and key changes, and atonal writing with accidentals throughout. Page one of each is scored: 594 bars, 6,610 notes.

**The same 31, photographed.** Each page through a deterministic degradation modelling a phone capture: perspective skew, uneven lighting and shadow, page curl, mild blur, sensor noise. It does not resample, so it preserves full page resolution — which is a real limitation, since resolution is the variable OMR is most sensitive to.

**60 OLiMPiC systems.** Real IMSLP scans with published ground truth, authored by neither party. Each sample is one staff system cut from a scanned page, not a whole page. The dataset itself is not redistributed here; fetch it from its own source and score these transcriptions against it.

## Limitations

Stated plainly, because a benchmark that only lists its strengths isn't one.

- **Two of the three suites are ours.** We chose the pieces, which is also a way of choosing what not to test. OLiMPiC is the check on that.
- **The photographs are simulated**, at the middle of three severities, and don't test resolution loss.
- **Competitor runs are dated July 2026** on pinned versions unchanged since (still the latest releases); the Sheetly run is 30 October 2026. The August Sheetly files are in this repository's history.
- **A zero is an absent file, not a log.** Where an engine produced nothing, that's represented by a missing file rather than captured stderr.
- **One run per figure.** No averaging across repeats.
- **PlayScore 2 and Halbestunde are absent** — neither can be driven over a batch of files and both paywall MusicXML export. That's the gap we'd most like closed; the test pages and protocol are published so anyone can run it by hand.

A correction already applied against our own interest: the competitor runner had only ever been given page one of each photographed piece while the scorer charged it for the full multi-page ground truth. Fixing it moved Audiveris up from 38.55% to 50.43% and Sheetly's own figures down from 97.03/96.00 to 96.44/95.28.

## License

[CC BY 4.0](LICENSE) — use the notation, the transcriptions and the scripts for anything, including to argue against these results, with attribution.

The transcriptions in `olimpic60/` are derived from OLiMPiC, which is CC BY-SA 4.0; treat anything built from those as share-alike.

---

<p align="center">
  Built by <a href="https://www.trysheetly.com">Sheetly</a>
</p>
