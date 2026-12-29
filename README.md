# Prog rock family tree

**[Explore the live map at prog.benguerrero.com](https://prog.benguerrero.com)**

An interactive family tree of progressive rock: bands, lineups, albums and the musicians who connect them.

The map puts 179 bands on one timeline, from 1964 to now. Tap a band to see each lineup and its albums, tap an album to see who played on it and where to hear it, or pick two bands to find the shortest chain of musicians between them. Album guests and tour stand-ins count too.

It covers British prog, the Canterbury scene, continental Europe, Italy, North America, neo-prog and modern prog. Bands get in by a rubric that asks how prog the music is, how connected the players are, and whether the band merits its own tree. The rubric is explained on the page.

## How reliable is it?

The data was drafted with AI (Claude), then checked with AI against published sources, mostly Wikipedia, and reviewed by two other AI models (ChatGPT and Gemini). **Expect mistakes.** These counts update with every build:

<!-- counts -->
| What | Checked against a published source | Total |
|---|---|---|
| Band lineups | 92 | 179 |
| Performer credits | 387 albums | 522 albums that have credits |

Another 1,141 albums are listed without performer credits.
<!-- /counts -->

Each band and album page shows its own status. Dates are to the nearest few months.

## Found a mistake?

[Open an issue](https://github.com/benjammin2006/prog-family-tree/issues/new/choose) and include a source, such as liner notes, an official site or a published history.

## Use the data

`data/prog-family-tree.json` holds everything in a readable form: bands, dated lineups, albums, performers and tour guests. Dates are decimal years, so 1973.5 is mid-1973, and an `end` of `null` means ongoing.

The text files in `data/` are the source. Edit those, not the JSON or `index.html`, which are both generated.

| File | What it holds |
|---|---|
| `data/bands-*.txt` | Bands, lineups, album lists and tour guests |
| `data/credits.txt` | Who played on each album, where it differs from the lineup |
| `data/credit-sources.csv` | The page each album was checked against, and what was found |
| `data/album-links.csv` | Apple Music and Spotify IDs for each album |
| `data/review-queue.json` | Albums the automatic check couldn't settle, with reasons |
| `data/rubric-scores.txt` | Rubric scores for each band |
| `data/left-out.txt` | Bands considered and left out, with reasons |
| `src/page.html` | The page itself |
| `src/build.py` | Turns the data into the page and the JSON |

The file formats are described in [docs/data-format.md](docs/data-format.md), and the nightly credit check in [docs/automatic-checking.md](docs/automatic-checking.md).

## Build and test

Building needs only Python 3:

```
python3 src/build.py
```

The test opens every band, album and player page at desktop and phone sizes:

```
pip install playwright && playwright install chromium
python3 tests/test_page.py
```

`python3 tests/test_verify.py` tests the rules for automatic credit changes. It needs a build first, but not Playwright.

## License

- **Code** (`src/`, `tools/`, `tests/`, and the code in `index.html`): [MIT](LICENSE)
- **Data and written text** (`data/`, `docs/`, and the text and data in `index.html`): [CC BY 4.0](LICENSE-DATA.md). Credit "Benjamin J. Guerrero, Prog rock family tree" with a link to this repository.
