# Data format

## Bands (`data/bands-*.txt`)

```
## id | Name | scene | country | status | One or two sentences about the band
1970.3-1971.5 : Name/roles, Name/roles*
1971.5-1972.0 ~ -Name +Name/roles
A 1970 Title ; 1971 Title (live) ; 1995 Title (archival)
T 1982.53-1982.6 | Name/roles, Name/roles | What happened | v
```

- A line with `:` gives a full lineup. A line with `~` gives only the changes from the lineup before it.
- Dates are decimal years. `now` means ongoing.
- `*` marks a touring or session player.
- `A` lists albums. `T` records a tour guest or stand-in, and a final `v` marks it as verified.
- Scenes: `british`, `canterbury`, `europe`, `italy`, `america`, `neo`, `modern`.
- Roles, one letter each: `v` vocals, `g` guitar, `b` bass, `k` keyboards, `d` drums, `p` percussion, `s` saxophone or woodwind, `f` flute or recorder, `n` violin, `c` cello, `t` brass, `w` lyrics, `e` electronics, `x` other.

Status:

| Code | Meaning |
|---|---|
| 0 | Unchecked |
| 1 | Lineups and albums checked against published sources |
| 2 | Albums checked, dated lineups unconfirmed |
| 3 | Reviewed by Google Gemini only |
| 4 | Reviewed by ChatGPT, with its sourced corrections merged |
| 5 | Lineups checked against published sources, albums reviewed by ChatGPT |

When two musicians share a name, add a note in brackets to one, as in `Rob Townsend (sax)`. The same name always means the same person.

## Album credits (`data/credits.txt`)

```
>band-id
Title or its opening words | recording date | changes | v
```

- The recording date is years since 1900, so `73.5` is mid-1973. It picks the lineup that played.
- Changes are written `+Guest/roles -Absent Member`. Start with `=` to give the full list instead, separated by commas.
- A final `v` means a published source listing the album's performers was opened and compared.
- Do not put spaces around the `|` in the file.

- The title can be shortened to its opening words, but it must match only the album you mean.
- The recording date must fall within about a year and a half before the release, and inside one of the band's lineups. The build stops or prints `no lineup` if it does not.

## Checking an album

1. Run `python3 src/build.py`, then `python3 tools/next_albums.py 20` to see what is next.
2. Open a page that lists the performers: liner notes, an official site, or an album page with a personnel section. A search snippet is not enough.
3. Add missing named performers, remove anyone who did not play, and fix roles. Leave out unnamed choirs and orchestras, engineers, producers who did not play, and people who appear only on reissue bonus tracks. If a new name matches someone already on the map, make sure it is the same person.
4. Add `|v` only if the page lists the performers and the entry now matches it.
5. Add a row to `data/credit-sources.csv`: band id, year, the album's full title as the tool prints it, result, link, date, and a short note.
6. Rebuild, then run `python3 tools/next_albums.py check` and `python3 tests/test_page.py`.

| Result | Meaning | Mark `v`? |
|---|---|---|
| `ok` | The entry already matched the page | Yes |
| `corrected` | The entry was changed to match the page | Yes |
| `conflict` | Sources disagree. Leave the entry alone and explain in `docs/needs-review.md` | No |
| `not_found` | No page listing the performers turned up | No |
