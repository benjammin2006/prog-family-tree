# Prog rock family tree: working rules

The README explains the project. `docs/data-format.md` covers the file formats and how to check an album. This file holds the rules those two leave out.

## Data

- Never add a name, date or credit without a published source you have opened. Memory and search snippets don't count.
- If sources disagree or nothing turns up, leave the entry alone. Put the question in `docs/needs-review.md` with links.
- Before adding a musician, search the data for the name. The same name always means the same person, so a wrong match draws a false link between bands.
- Edit the text files in `data/` and the page in `src/page.html`. Never hand-edit `index.html`, `data/prog-family-tree.json` or the counts in the README. The build writes them.

## Every change

1. Pull first. Nightly jobs check album credits and push to `main`.
2. Make the change.
3. Run `python3 src/build.py` and read its output. New `FAILS`, `no lineup` or `already in lineup` lines need fixing.
4. Run `python3 tools/next_albums.py check` and `python3 tests/test_page.py`. Both must pass.
5. Commit the generated files along with their sources, then push. The live site, prog.benguerrero.com, is served from this repo, so a push to `main` publishes it.

Run `python3 tests/test_verify.py` and `python3 tests/test_links.py` too if you touched `tools/`. After adding albums, run `python3 tools/album_links.py` to find their listening links.

If a nightly job pushed in the meantime, rebase and rebuild. Resolve conflicts in the source files, never in the generated ones.

## Automatic checking

`docs/automatic-checking.md` explains the pipeline in `tools/verify/`. Keep these rules when changing it:

- Two readers must agree, and every name and quote must be on the saved page, before anything is written.
- Readers never see the map's entry or each other's answers.
- Removals and possible links between bands always go to `data/review-queue.json`.
- Codex and Gemini only read. They never edit files, commit or push.
- If Gemini shows a limit or block page, stop. Don't retry or work around it.
- This repo is public. Keep machine names, addresses and accounts out of it.

## Writing

Public text includes the page, the README, band descriptions and issue replies. Keep it plain and specific, and cut anything that sounds AI-written: stock phrases, hype, tidy groups of three, "not just X but Y". Keep the notes saying the data was drafted with AI and may contain mistakes.

## Settled decisions

- **Rush is a branch, not its own tree** (December 2026). Anika Nilles played with Jeff Beck and then Rush, which joins Rush to the main tree. The build works this out from the shared player, so don't add an exception. If that link is ever removed, Rush goes back to being its own tree.

Open questions are in `docs/needs-review.md`.
