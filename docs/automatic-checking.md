# Automatic credit checking

Most albums can be checked without anyone searching the web. The scripts in `tools/verify/` split the work so that no single AI model decides what goes on the map.

| Step | Who does it | What it does |
|---|---|---|
| `fetch.py` | A plain script | Finds the album's Wikipedia page and saves its performer section and revision number |
| `readers.py` | Codex and Gemini, separately | Each lists who the page says played, with a quote for every name. Neither sees the map's entry or the other's answer |
| `compare.py` | A plain script | Checks every name and quote against the page, then compares the two answers with the map |
| `apply.py` | A plain script | Writes settled albums to `data/credits.txt` and `data/credit-sources.csv`, and puts the rest in `data/review-queue.json` |
| Review | Claude or a person | Works through the queue |

`run.py` does the first four in order, then builds and tests. With `--push` it also commits and pushes.

## What gets written automatically

An album is settled only if both readers list the same people and every name and quote is on the page. Then:

- An entry that already matches is marked checked.
- A new guest is added if nobody on the map has that name or one like it.
- A guest gains a role if both readers see it. Roles are never dropped automatically.
- An album with no entry gets one, if the page gives a recording date.

## What goes to review

- The readers disagree, or a name or quote isn't on the page.
- A new name matches someone in another band. It may be the same person, which makes a new link, or someone who shares the name.
- A new name was in the band at a different time, or seems to be only on bonus tracks or a later edition.
- The page suggests a different role from the one on the map.
- Someone on the map isn't credited on the page. Nobody is removed automatically, because pages can be incomplete.
- There is no usable page or recording date.

## Clearing the queue

Each item in `data/review-queue.json` says why it's there. It usually includes the page link, what the readers found, their quotes and the current entry. `python3 tools/next_albums.py 80` prints the queue, and [data-format.md](data-format.md#albums-in-the-review-queue) says how to settle each kind. The build removes an album from the queue once it has a row in `data/credit-sources.csv`.

## Running it

Codex needs its command-line tool, signed in. Gemini needs `VERIFY_GEMINI_CMD`, a command that takes the path of a text file and prints Gemini's reply.

```
python3 tools/verify/run.py 60          # changes files, doesn't commit
python3 tools/verify/run.py 60 --push   # for a separate clean checkout of main
python3 tools/verify/compare.py --checked   # score the readers against albums already checked
```

If a reader hits its limit, its albums wait for the next run. Saved pages and answers are in `build/verify/`, so nothing is read twice.
