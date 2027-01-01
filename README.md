# PYRAT | Maritime intelligence work in progress

The offline demo checks how recently six fictional vessels were observed
in a synthetic Automatic Identification System (AIS) dataset.

## Run from the project directory

Use Python 3.10 or newer. The demo uses only the standard library.
It needs no installation, API keys, active case, or internet connection.

```console
python . demo
```

The terminal shows record counts, observation ages and assessments.
Open [the generated JSON](pyrat-demo/report.json) locally after running.
It includes the input timestamps, reference time, threshold and findings.
Repeating the command reuses an identical default report. To save a separate
copy, choose a new file in an existing local directory.

```console
python . demo --output pyrat-demo/second.json
python . demo --help
```

## Read the findings

The reference time is fixed at 12:00 UTC on 15 January 2026. PYRAT uses
the newest observation and marks ages of **24 hours or more** as stale.

| Fictional vessel | Age | Assessment |
|---|---:|---|
| Alpha | 2 h | Within threshold |
| Bravo | 72 h | Stale |
| Charlie | — | Missing history |
| Delta | — | Invalid timestamp |
| Echo | — | Future timestamp |
| Foxtrot | 24 h | Stale |

The threshold is a demonstration rule. Observation age alone cannot establish
coverage, intent, or whether a vessel stopped transmitting.

## Look up a public maritime reference online

Use an exact Wikidata item ID to avoid confusing a port with its operator
or city. For example, look up the [Port of Hamburg](https://www.wikidata.org/wiki/Q3964)
or the [Port of Singapore](https://www.wikidata.org/wiki/Q1421994).

```console
python . reference Q3964
python . reference Q1421994
```

Each invocation requests one item from Wikidata's
[EntityData JSON interface](https://www.wikidata.org/wiki/Help:Data_access).
It prints the English name, description, ID, Wikidata link, English Wikipedia
link when available, and UTC retrieval time. The Wikipedia link comes from
the item's sitelink. PYRAT does not request a second page.

The same fields are saved under `reports/<ID>-<UTC time>.json` (ignored by
Git). Use `--output new-file.json` for a custom path in an existing directory.
Existing files are never replaced. Retrieval time records when the local
computer received the reference, not when the source was last updated.
The lookup accepts any valid item ID and does not certify its entity type.

Use interactively. Set `PYRAT_WIKIMEDIA_CONTACT` to your public project URL
or contact address for the User-Agent, following [Wikimedia guidance](https://foundation.wikimedia.org/wiki/Policy:User-Agent_policy).
This value is sent to Wikimedia, so never use a secret. Requests have a
15-second socket timeout and no automatic retries. Respect any retry delay
shown after a rate limit. No API key or additional package is required.

## Scope

The demo reads only the built-in fictional records in `demo.py`. It does
not import external providers, fetch data or accept arbitrary datasets.
The existing case, port and external intelligence modules remain experimental.
They have separate dependencies and some workflows can contact external
services. They are outside this offline walkthrough.

Keep private investigations and generated exports out of version control.
The default `pyrat-demo/` directory is ignored by Git.
