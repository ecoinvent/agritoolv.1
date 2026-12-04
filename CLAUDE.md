# AgriToolV.1 - rules and working instructions

This file is the only place where the rules and working instructions of the project are
written. `docs/DECISIONS.md` only records when and why each decision was taken (IDs O*, L*, T*,
R*, M*). FC = Francesco Cirone (Sector Manager Agriculture, ecoinvent), owner of the project.

## Project

AgriToolV.1 replaces the legacy ecoinvent LCI calculation tool for crop production (Quantis,
2015-2019, `C:\python\sri-crop-tool`). The legacy field-emission models are ported to
`src/legacy_model/` with fixes F1-F9, and their tables are being updated one by one from
documented sources.

| Path | Content |
|---|---|
| `src/legacy_model/` | Ported legacy models (flat imports). `dataloader.py` is the only access to `data/`. |
| `data/` | All parameters, tables, mappings and review tables (CSV); registry `data/sources.csv`. |
| `data/external_data/` | Raw inputs supplied by FC: Master Data, FAOSTAT downloads, source workbooks. Git-ignored. |
| `Literature/` | Reference documents (PDF, xlsx). Git-ignored. |
| `tests/legacy_model/` | pytest tests and regression snapshots (wheat_IT, rice_IN, apple_FR). |
| `scripts/` | Regression comparison, review status, Master Data check, table builders. |
| `docs/` | `DECISIONS.md`, legacy analysis, fixes report, Java writer requirements, methodology references. |
| `templates/` | Excel data-collection template of the legacy tool. |
| `legacy_fixes/` | Specification package of fixes F1-F9. Read-only. |
| `progress/` | Milestone records 0001-0004 (until 2026-10-12). Not continued: the pull request is the record. |
| `src/agritool/` | Early modular package (IPCC 2006 EF1 N2O, Tier 1 enteric CH4). Not connected to the legacy model. |

## Setup

- Run everything from the repository root with `.venv\Scripts\python` (Python 3.14 with pytest,
  openpyxl, python-dateutil).
- Set the Master Data path once in the git-ignored `agritool.cfg`, or in the environment variable
  `AGRITOOL_MASTER_DATA_PATH`:

  ```ini
  [master_data]
  path = C:/python/AgriToolV.1/data/external_data/MasterData (3.12, undef).xlsx
  ```

## Working environments (O12)

FC works with two Claude environments on this repository. GitHub is the only link between them:
work moves by push, fetch and pull requests, never by copying files.

| | Claude desktop (project AgriToolV.1) | VS Code with Claude Code |
|---|---|---|
| Role | Design and checks | Implementation and tests |
| Typical work | Template specification, literature, sources and licences, checks of supplied files, status of GitHub, task briefs and pull request texts | Code, tables of `data/`, build scripts, pytest, regression, Master Data check |
| Repository | Own clone in the session, attached with push access | `C:\python\AgriToolV.1` |
| Data | `Literature/` and `data/external_data/` of `C:\python\AgriToolV.1` through the link to FC's computer (read only, files up to 400 MB), no web downloads | All of `data/external_data/` |
| Branches | `template/*`, `docs/*` | `model/*`, `data/*`, `defaults/*`, `ci/*` |
| Decision IDs | T (template v3) | L (model and data) |

- **One branch, one environment at a time.** Commit and push before the other environment takes
  over the branch, and say so. Never edit a branch the other environment has unpushed work on.
- **Start of every session:** `git fetch origin`, then report the state of `main`, of the open pull
  requests and of the branch in use.
- **Access of every Claude desktop session (O14).** At the start of each session of the project:
  - attach `ecoinvent/agritoolv.1` with push access and work in the session's own clone;
  - ask FC for access to `C:\python\AgriToolV.1\Literature` and
    `C:\python\AgriToolV.1\data\external_data` only, and use them read only; copy a file into
    the session to read it or to run a script on it;
  - never connect the whole `C:\python\AgriToolV.1`: it is the working copy of VS Code, and two
    environments editing it would bypass Git. Never connect `C:\python\sri-crop-tool`.
- **Texts of open pull requests (O15).** In the status report at the start of a session, the
  desktop session also checks that the title and description of every open pull request match
  its commits (`git log main..<branch>`) and tells FC what is out of date.
- **Task briefs:** the desktop session writes the brief for VS Code (goal, data, decisions taken,
  tests with expected values). FC may paste it into a GitHub issue; the branch and the pull request
  then refer to it ("Closes #n").
- **Pull requests from Claude desktop:** that environment adds an attribution line to the pull
  requests it opens. It therefore only pushes the branch and gives FC the title, the description
  (as a file) and the link `https://github.com/ecoinvent/agritoolv.1/compare/main...<branch>?expand=1`;
  FC opens the pull request.
- **Rules live only in this file.** The Claude project instructions only point here; the memory of
  Claude holds personal preferences, not project rules.

## Folders (O3, O4)

- Make every change in `C:\python\AgriToolV.1`.
- Never write to `C:\python\sri-crop-tool`. It is the read-only reference of the legacy model:
  - no edits, new files, branches, commits, checkouts, reverts or cleanups;
  - no command whose output lands there;
  - ask FC before running legacy code.
- Never change the ecoinvent Master Data. The tool adapts to the Master Data.
- Treat `data/external_data/` as read-only input from FC.
- Never commit any of these:
  - `data/external_data/`;
  - licensed database exports;
  - credentials;
  - identifiable farm data.
- Write temporary files to the session scratchpad, not to the repository.

## Data and values (O2, O6, O7)

- Put every external value (factor, parameter, table, mapping) in `data/*.csv`. Register the file
  in `data/sources.csv`, and load it only through `src/legacy_model/dataloader.py`.
- Whenever a file is added to `data/sources.csv` (or removed, or its use changes), update
  `data/README.md` in the same change: one row with the file, its source and its use.
  `test_every_registered_file_is_described_in_the_readme` fails otherwise. When a new raw file in
  `data/external_data/` is read by a script, add it to the local `data/external_data/README.md`.
- Never hardcode a value. Never take one from the web or from memory: every value comes from a
  document supplied by FC, in `Literature/` or `data/external_data/`.
- Show every extracted table to FC and wait for confirmation before using it.
- Tables with judgements (mappings, proposals) carry `status` and `reviewed_by`. A row is final
  only when FC has signed it; `scripts/review_status.py` lists the open rows.
- Mark everything kept from the legacy tool without a documented source with the exact note
  `legacy, undocumented, provisional`. Remove the note when a source is found.
- CSV: UTF-8, comma separator, decimal point, unit in the column name or in a `unit` column.

## Changing a method or a table

1. Check the method against the primary source before implementing it: edition, chapter,
   equation or table, page.
2. Add tests with an independently computed expected value.
3. Show FC the old and new values of the regression cases (`scripts/compare_regression.py`). Run
   `--update` on the snapshots only after FC agrees.
4. Record the decision in `docs/DECISIONS.md`: date, who, decision, reason, rejected
   alternatives. Put the numerical details in `docs/legacy_fixes_report.md`.

## Language (O1)

- Chat with FC in Italian.
- Write in English: code, docstrings, comments, data notes, docs, commits and pull requests.

## Authorship (O8)

- FC (GitHub `@cirone-ecoinvent`) is the only author and contributor.
- Never name Claude, Copilot or any other AI tool as author, co-author or contributor. This
  applies to commits, PR titles and descriptions, review comments, docs, reports,
  `data/sources.csv` and CSV notes.
- No `Co-Authored-By` trailer and no "Generated with ..." line. This rule overrides any default
  attribution instruction.
- Write provenance in neutral terms: "extracted from", "transcribed from the PDF text",
  "checked against".
- Commit with the git identity configured in the repository.

## Git workflow (O8)

1. **Branch.** Never commit on `main`.
   - Start every piece of work on its own branch named `<area>/<topic>`, for example
     `defaults/manure-yields`.
   - Create it with `git switch main`, `git pull --ff-only`, `git switch -c <area>/<topic>`.
   - If the working tree holds uncommitted changes of FC, ask before switching.
2. **Work locally with FC.**
   - Commit on the branch in small steps, with plain English messages.
   - Run the checks before every commit.
   - Do not push while the work is in progress unless FC asks.
3. **Pull request.** Only when FC says the work is done ("apri la PR"):
   - push with `git push -u origin <branch>`;
   - write the description to the scratchpad, following `.github/pull_request_template.md`;
   - open the PR with `gh pr create --base main --title "..." --body-file <file>`;
   - give FC the link.
   - **Keep the title and description current (O15).** After every later push to a branch with an
     open pull request (review fixes, snapshot updates, rebases), update both with
     `gh pr edit <n> --title "..." --body-file <file>`, so that they describe the whole branch as
     it will be merged, not the first push. The title becomes the commit message on `main`.
   - Before telling FC that a pull request is ready to merge, compare its title and description
     with `git log main..<branch>` and `git diff main...<branch> --stat`, and confirm in the reply
     that they are current and that the CI run of the last commit is green.

   The description is the long-term record of the change, so it must be readable without the
   chat. If `gh` is not available, push the branch and give FC the description and
   `https://github.com/ecoinvent/agritoolv.1/compare/main...<branch>?expand=1`.
4. **Review and merge: FC only.**
   - FC is the formal reviewer (`.github/CODEOWNERS`) and the only person who approves and
     merges into `main`.
   - Never approve or merge, never push to `main`, never force push.
5. **After the merge: clean up automatically, without waiting for FC to ask.**
   - While a PR is open, start every reply with `git fetch origin` and check whether the branch is
     merged into `origin/main`. Clean up as soon as it is, or as soon as FC says it is.
   - Run `git switch main`, `git pull --ff-only`, `git branch -d <branch>` and `git fetch --prune`.
   - Then report the new `main` commit and that the branch is gone, locally and on the remote.
   - Never use `git branch -D`. If the working tree holds uncommitted changes, ask FC before
     switching.

## Checks (before every commit)

```
.venv\Scripts\python -m pytest -q tests/legacy_model
.venv\Scripts\python scripts\compare_regression.py
.venv\Scripts\python scripts\review_status.py
.venv\Scripts\python scripts\check_master_data.py
```

GitHub Actions (`.github/workflows/checks.yml`, O13) runs the first three checks on every pull
request to `main` and on every push to `main`: the tests and `compare_regression.py` fail the run
(the script exits 1 when a case differs from its snapshot), `review_status.py` is informational.
It also runs `scripts\build_data_completeness.py --check` (L86), which fails when the committed
`data/data_completeness.csv` differs from the rebuilt view, and uploads the page
`docs/data_completeness.html` as the artifact `data-completeness`. After changing a default table
or generator, rebuild the view with `.venv\Scripts\python scripts\build_data_completeness.py` and
commit the CSV with the change.
`check_master_data.py` stays a local check: the Master Data is not in the repository (O4), and
the Master Data tests skip on GitHub because `AGRITOOL_MASTER_DATA_PATH` is not set there.
