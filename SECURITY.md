# Security

## Reporting

This is the Community Edition (Generation I, frozen at `0.1.0a1`, not published
to any package index). It receives **security fixes only**. If you find a
security issue, report it privately through GitHub's "Report a vulnerability"
(private security advisory) on
https://github.com/mohammed0115/AIDatasetKit-Community, or open an issue if
the problem does not put anyone's data at risk.

## What this software does with your data

AIDatasetKit reads a DataFrame, records, or a data file you point it at (CSV,
TSV, JSON, JSONL, YAML, XML, Parquet, Feather, Excel, SQLite), computes
statistics from it in memory, and writes artifacts to a directory you choose. It
makes **no network requests**, sends no telemetry, and writes nothing outside the
output directory: a `runs/` or `.staging/` entry, or any file of a published
run, that is a symbolic link or not a regular file is refused rather than
followed. These checks are path-based; a process that can
write into the output directory while a run is being published can race them,
so the output directory should be writable only by its owner. The output
directory itself may be a link of your choosing.

The generated `report.html` is a standalone page with inlined CSS and no scripts,
no external stylesheets, and no remote images. Opening it makes no network
requests.

## Data in artifacts

By default an audit artifact contains no raw cell values — see
[docs/privacy.md](docs/privacy.md) for exactly what it does and does not contain,
including the cases where a real value can still appear (numeric minima and
maxima, one-hot category names, target class labels).

`--include-values` deliberately puts data into the artifact. Use it only on data
you are willing to share as widely as the artifact will travel.

## Hashes

The digests in an artifact are **identifiers, not encryption**. A SHA-256 of a
value from a small or guessable domain — a boolean, a country code, a category
from a known list — can be reversed by trying candidates. Do not treat a digest
as a way of hiding a value.

## Untrusted input

The CSV parser is pandas'. A malicious CSV can exhaust memory, and column names
from an untrusted file are carried into the artifact and the HTML report. Report
output is HTML-escaped, so a column named `<script>alert(1)</script>` renders as
text rather than executing — but treat any artifact built from untrusted input as
untrusted content.

## Dependencies and operator notes

- Optional extras have security floors, not only tested floors: `pyarrow>=17.0.0`
  (`parquet`; CVE-2024-52338) and `lightgbm>=4.6.0` (`boosting`, reserved;
  PYSEC-2024-231). Advisory feeds also list pyarrow 15.0.0 through 23.0.0 under
  CVE-2026-25087; the advisory states the affected IPC pre-buffering path is
  not exposed in the Python bindings. Install a current pyarrow anyway when
  reading untrusted Parquet or Feather files.
- `constraints/locks/` holds hash-pinned locks of the minimum and reference
  stacks for `pip install --require-hashes`.
- Spreadsheet limits bound what is held, not process memory: `.xlsx` shared
  strings and `.xls` workbooks are parsed by openpyxl and xlrd in memory (see
  `docs/limitations.md`, "Dependencies and input amplification"). For untrusted spreadsheets, lower
  `max_source_bytes` or run the load under an OS memory limit.

## No compliance claims

This project holds no certification and makes no claim of compliance with any
regulatory framework.
