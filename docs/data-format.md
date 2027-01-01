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

## Listening links (`data/album-links.csv`)

One row per album: band id, year, title, Apple Music ID, Spotify ID, and the title each service uses. An empty ID means no certain match, and the page offers a search instead.

`python3 tools/album_links.py` fills in albums that have no row, so run it after adding albums. To fix a wrong link, change the ID and put `by hand` in the last column, which stops the tool from changing it. `python3 tools/album_links.py check` looks for mistakes, and `python3 tests/test_links.py` tests the matching rules.

That tool finds most Apple Music albums but only some of Spotify's. `tools/verify/links.py` finds more:

1. `artists` reads the album lists on Spotify's artist pages.
2. `find codex 60` has Codex search the web for up to 60 albums that are still missing.
3. `judge codex` has Codex look at links whose title, artist or year is not a plain match. `settle` then drops any that a reader rejected or wasn't sure of.

`gemini` works in place of `codex` in steps 2 and 3. A reader can only suggest a Spotify link. It is kept when Spotify's own page shows the right artist and title and a possible year.

## Checking an album

1. Run `python3 src/build.py`, then `python3 tools/next_albums.py 20` to see what is next.
2. Open a page that lists the performers: liner notes, an official site, or an album page with a personnel section. A search snippet is not enough.
3. Add missing named performers, remove anyone who did not play, and fix roles. Leave out unnamed choirs and orchestras, engineers, producers who did not play, and people who appear only on reissue bonus tracks. If a new name matches someone already on the map, make sure it is the same person.
4. Add `|v` only if the page lists the performers and the entry now matches it.
5. Add a row to `data/credit-sources.csv`: band id, year, the album's full title as the tool prints it, result, link, date, and a short note.
6. Rebuild, then run `python3 tools/next_albums.py check` and `python3 tests/test_page.py`.

### Albums in the review queue

`next_albums.py` lists these first. Two AI readers have already read the page it links to, and the `why` line says what they couldn't settle. Settle only that, then log the album as in steps 3 to 6.

- **Same person?** Open the musician's page, or another source that names both bands. If it's the same person, use the map's spelling, which makes a link. If not, or if you can't tell, add a short note in brackets, as in `Rob Townsend (sax)`.
- **On the map but not credited:** look for a second source, such as liner notes. Remove the name only if the sources agree they didn't play. Pages can be incomplete.
- **In the band at another time, or only on bonus tracks:** add them only if they played on the original album.
- **Different role:** keep the map's role if it's another word for the same thing.
- **Readers disagree, or a name isn't on the page:** open the page and decide from its text.
- **No page or no recording date:** search for another source.

The names both readers found have been checked against the page, so they don't need checking again. The build takes an album out of the queue once it's logged.

| Result | Meaning | Mark `v`? |
|---|---|---|
| `ok` | The entry already matched the page | Yes |
| `corrected` | The entry was changed to match the page | Yes |
| `conflict` | Sources disagree. Leave the entry alone and explain in `docs/needs-review.md` | No |
| `not_found` | No page listing the performers turned up | No |

## Which performances count?

Use the standard original album. Include a track labelled “bonus” if it was on that release, as with The King on [Blue Angel](https://www.strawbsweb.co.uk/albtrack/blue/blue.asp) and track 16 on [Indigo](https://musicbrainz.org/release/67db2b26-49a2-4f9e-a46b-afa321891a6e). Exclude regional extras, separate bonus discs and later additions. Keep compilations such as [Prognostic](https://www.strawbsweb.co.uk/albtrack/comps.asp) out of the studio album list.

Count a conductor who led the recorded performance under `x`. Arranging, writing, producing or engineering alone does not qualify. A concert credit applies only to that performance.

## Sources for lineup changes

The dates below give the precision the sources support. Decimal boundaries in the data are approximate.

- **Jeff Beck.** The [Jeff Beck Bulletin](https://yellowdeuce.com/new02.html) names Steve Barney in the house band on 12 September 2002. [Tokyo reports](https://y-staff.co.jp/archive/?p=12853) and the [31 January 2017 personnel list](https://www.beatnikgroove.com/?pid=159154972) place the Loud Hailer lineup in Japan.
- **Curved Air.** [Music Week, 15 November 1975, page 18](https://www.worldradiohistory.com/UK/Music-Week/1975/Music-Week-1975-11-15.pdf#page=18) names Tony Reeves as the new bassist after Midnight Wire.
- **Strawbs.** [The band's history](https://strawbsweb.co.uk/hist/hist4.asp) describes Tony Hooper's return in 1983 and departure after the 1993 anniversary shows.
- **GTR.** [The band's history](https://en.wikipedia.org/wiki/GTR_(band)) dates Matt Clifford's touring role to 1986–87. [Billboard, 2 August 1986, page 25](https://www.worldradiohistory.com/Archive-All-Music/Billboard/80s/1986/BB-1986-08-02.pdf#page=25) places him at the New York debut.
- **Camel.** [The band's timeline](https://www.camelproductions.com/CamelTimeline1982_2K_v2.html) places Colin Bass's return after Stationary Traveller in 1984.
- **Pierre Moerlen's Gong.** [The Gong archive](https://www.planetgong.co.uk/archives/articles/pierre-moerlens-gong.shtml) places the change from Ross Record to Bon Lozaga in autumn 1978 and Benoît Moerlen's departure in May 1979. [The recording credits](https://www.calyx-canterbury.fr/cantdisco/M.html) distinguish the players on the two 1979 albums.
