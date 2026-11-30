# Step 5.6: SPK-001's feature extraction (the agent's part: the loader and the measures on its audio)

Spec: `spec.md` ("The band"); experiment: `research/experiments/SPK-001.yaml`. Owner's go-ahead: 28 Nov 2026 ("build 5.6").
**Split in two, and only the first is built here.** The experiment says the corpus licence is read in full and signed by the
owner **before** anything starts, and nothing is downloaded before that (`dolater.md`). So this step builds what needs no corpus:
a command that turns *any* manifest of recordings into one row of features per recording, with the code the app already uses.
It is tested on synthetic audio and run for real on synthetic speech. **No corpus is touched, none is read, and the corpus's own
file layout is unknown to us (only its abstract was read), so no corpus adapter is written.**

**Not built, and why:** the corpus adapter (needs the corpus's documentation, after the licence); the model, the evaluation and
the report (the owner's hands-on work: `PLAN.md`); the CEFR→IELTS range mapping (to be read on IELTS's own page first); and
**anything a learner sees**: the level appears on the result page only after the model passes QWK ≥ 0.75 on the corpus's eval split (reworded 29 Nov: it has no speaker ids) and
the owner's rated mocks agree (`spec.md`, "The band"). Nothing in this step changes the app.

## What it does
`python -m app.speaking.spk001 check MANIFEST` validates a manifest and counts it. `python -m app.speaking.spk001 extract
MANIFEST [--out …] [--asr-url …] [--no-language]` writes one JSON line per recording to `data/private/spk-001/features.jsonl`
(git-ignored), resumable: a finished id is skipped on the next run, a failed one is tried again.

**The manifest** is a CSV, one row per recording: `id`, `audio` (16 kHz mono 16-bit WAV; convert others first with
`ffmpeg -i in.mp3 -ar 16000 -ac 1 -c:a pcm_s16le out.wav`), `source` (`own` or `corpus`), and optionally `speaker`, `split`
(`train`/`dev`/`eval`), `test`, `part`, `score` (the human score, passed through untouched), `question`, `asked_seconds`, `words`
(a transcript JSON with word timings, which skips recognition).

**Per recording, the features** are exactly the numbers the app already makes, nothing new: from 5.2 (speech and articulation rate,
pauses per minute, long pauses, pauses between and inside clauses, the longest fluent run, fillers per 100 words, words, speaking
time, the share of the time asked) and from 5.3a (MTLD from 50 words, the share above B1, the unknown share, grammar hints per 100
words with a missing -s/-ed ending counted apart, the memorised-phrase and repeated-word shares). A number that cannot be measured
is `null`, never 0 (no grammar rate without LanguageTool; no vocabulary numbers under 15 s of speech).

## Rules
- **Held-out speakers are the premise:** a manifest in which a speaker is in two splits is refused.
- **The licence gate:** a manifest with `source=corpus` is refused unless `data/private/spk-001/LICENCE.txt` exists and is not empty
  (the owner writes it after reading the licence in full and answering its three questions). Output outside `data/private/` is
  refused for every source.
- **Recordings never leave the machine they are on**: recognition runs on the recognition service at the URL given (our own
  `asr/` service); nothing goes to a model provider. The corpus audio is never committed, copied into the repository or put in a
  notebook (that is the owner's open question (b)).
- A failed recording is a row with its reason; a recognition service that is down stops the run and everything done is kept.

## What is measured
Unit tests: the feature row (every field, `null` where unmeasured, endings apart from grammar), the manifest rules (each refusal,
the leaking speaker, the licence note, output outside `data/private/`), extraction (one row each, resume skips done ids, a bad
recording is a failed row and is redone, a refusal fails one row, a service that is down stops the run and keeps what was done,
a supplied transcript skips recognition, the command's checks). A run for real with the real recogniser, spaCy and the real word and
phrase lists on four **synthetic** clips. **Not measured:** anything about speakers or levels; how long 300 hours takes; LanguageTool
(not run here: its image cannot be built in this sandbox).

## Not claimed
That these features can predict a speaking level (that is the experiment); anything about the corpus.

## Tasks
- [x] T1 Features, manifest, extraction, command; tests
- [x] T2 Run for real on synthetic speech; docs
- [x] T3 the corpus adapter: the corpus's metadata to this manifest (built 29 Nov, see "T3 built" below; the owner says the licence is signed and wrote `LICENCE.txt`, 29 Nov)
- [ ] T4 (owner) the model, the evaluation and the report; then the level on the result page only after the bar

## Built (28 Nov 2026)
- `app/speaking/spk001/` (`features.py`, `manifest.py`, `extract.py`, `__main__.py`); `app/speaking/language.py` gains `build_step`,
  which the worker now uses too (one place builds the language step); 16 tests in `tests/speaking/test_spk001.py`.
- **Run for real** (the recogniser Whisper small.en natively, spaCy, the real word and phrase lists, LanguageTool not configured) on
  four **synthetic** clips (espeak speech, 5 to 25 s): 4 rows in about 12 s, a second run skipped all four; the 25 s clip had MTLD
  34 over 67 words, the three shorter ones had no vocabulary numbers (under 15 s of speech, as in the app); `data/private` stayed
  out of git. These are plumbing numbers only.

## Fix note (29 Nov 2026)
The corpus papers say it records no speaker id and no first language, and that a speaker may be in both the train and the test sets. "A speaker in two splits is
refused" still holds for the owner's own recordings and any manifest that names speakers; for corpus rows the adapter (T3) will leave `speaker` empty and the experiment's
report must say that held-out speakers cannot be guaranteed on the corpus's own split (`research/experiments/SPK-001.yaml`, "found_on_reading_the_papers"). The corpus
audio is 16 kHz mono FLAC: convert to WAV first (`ffmpeg -i in.flac -ar 16000 -ac 1 -c:a pcm_s16le out.wav`), and its file lists and annotations are TSV, JSON and STM files.
No code changed.

## T3 built (29 Nov 2026): the corpus adapter
The owner says the licence is signed (29 Nov) and wrote `data/private/spk-001/LICENCE.txt`; the corpus's metadata archive
(`sandi-corpus-2025`, 241 MB) is in `data/private/spk-001/`. **The layout was read from names and counts only** (the owner's local agent
printed file names, field counts and yes/no answers; no id, score, transcript or audio was seen here):
- `reference-materials/flists.flac/{split}-sla-{part}.tsv`: one row per recording, `id<TAB>path` (`data/flac/{split}/NN/{id}.flac`), no header;
- `reference-materials/sla-marks/`: one file per split and part, no header, **one row per submission** (`submission<TAB>score`); a recording's
  submission is the first two dash-separated parts of its id; dev 438 submissions, eval 300, train 1,742 (overall) to 3,085 (per part);
- parts P1, P3, P4, P5 (P3 and P4 one recording per submission, P1 and P5 several) and `overall`.
- **The audio is not in this archive** (no `.flac` among its files): it is a separate download, still to come (`README-install-dataset.txt`).

`python -m app.speaking.spk001 corpus ROOT [--splits dev eval] [--submissions N] [--no-convert]` (`app/speaking/spk001/corpus.py`): refuses to
start without the licence note and outside `data/private/`; writes `corpus-manifest.csv` (one row per recording, `source=corpus`, `speaker`
empty, `test` the submission, `part`, `score` that submission's mark for the part, untouched) and `corpus-overall.csv` (the overall mark
per submission), and converts each FLAC to 16 kHz mono WAV with ffmpeg under `wav/` (written aside and moved, so a stopped run leaves no
half file; a rerun converts only what is missing). Recordings whose FLAC is not there, or whose submission has no mark, are counted and
left out. It prints counts only. `--submissions N` keeps the first N submissions of each split with all their parts, to time a run first.
The mark files' exact names were not sent: the one starting with the split, ending with the part and not the dev subset's is taken, and
anything else stops the run. Tests: 7 on a made-up corpus with the real layout; ffmpeg checked on a synthetic FLAC (16 kHz, mono, 16-bit).
**Not run on the real corpus** (no audio yet); the speaker overlap stays unknown (no speaker ids).

Run on the real metadata (the owner, 29 Nov, `--no-convert`, no audio): `{'recordings': 0, 'no_audio': 8825, 'unmarked': 0, 'submissions': 738}`:
8,825 recordings (dev 5,616 plus eval 3,209) all found their submission's mark, the 738 submissions (dev 438, eval 300) match the counts the
owner sent, and the mark files were found by the pattern. **The zip extracts into a folder of the same name: the corpus root is the inner
`sandi-corpus-2025`** (a wrong folder is now named as such). The audio is still to be downloaded.

## First timing on the owner's laptop (29 to 30 Nov 2026)
Dev and eval audio downloaded (3.2 GB of zips; the eval zip unpacked one folder too deep and was moved to `data/flac/eval`, where the file
lists point); the corpus lives on D: through a junction at `data/private/spk-001/sandi-corpus-2025`, and the WAVs through another at
`data/private/spk-001/wav`. A slice of 12 dev submissions (156 recordings, **59.8 minutes of audio**) converted and checked; `extract
--no-language` with the recogniser in Docker: **134 recordings in 68.7 minutes, 0 failed** (22 were done by an earlier run). That is about
**1.3 to 1.4 times slower than real time** (the 134 recordings' own length was not summed apart; assumed proportional), so at the same
settings dev plus eval (about 70 h) would take about 4 days of computing and train (244 h) about 2 weeks. Not yet tried: more CPUs for
Docker. LanguageTool was off (`--no-language`), so the grammar rates are not in these rows yet.

**Fixes from this run:** the `asr` service published no port, so the host could not reach it (`--asr-url http://localhost:8050` was refused);
it is now published on `127.0.0.1:8050` only. `extract` logs every 10 recordings with the time so far and a rough time left (counts only);
`check` says "no speaker ids" for corpus rows instead of "speakers 1".

## The one command: `run` (30 Nov 2026)
`python -m app.speaking.spk001 run ROOT [--splits dev eval] [--submissions N] [--asr-url URL] [--no-language] [--limit N] [--hours H]`
(`app/speaking/spk001/pipeline.py`) does what `corpus`, `check` and `extract` do, in that order, so the owner starts it once (for example
before bed) and again after any stop. Each step skips what is done: a WAV that exists is not converted again, a finished id is not
extracted again. **Before any work it asks the recogniser for its own settings** (`GET /health` now carries `info`: model, revision, device,
precision, threads, decoding options) and stops with exit code 3 if the service is not ready. `--limit N` stops after N recordings and
`--hours H` after H hours of wall-clock time, both between recordings; a stopped run says so and the next run resumes. Each run ends by
appending one line to `data/private/spk-001/runs.jsonl` (git-ignored): the recogniser's settings, the options, the adapter's and the
extraction's counts, the manifest's SHA-256, the code's commit and the Python version, **no id, score or transcript**, so a result can be
traced to how it was made (a failed run records `unavailable`). The recogniser's own decoding settings stay fixed (a different precision or beam
size would make the corpus's features differ from the app's).

**Tests:** 9 in `tests/speaking/test_spk001_run.py` (a full run and its record, a rerun that redoes nothing, `--limit`, the deadline, a service
that is not ready before any work, a service that drops mid-run, `/health` answers and every way it fails, the command's exit codes, a
refused setup) and one in `asr/tests`. **Not run on the real corpus yet** (the owner starts it). Features stay in JSONL: a columnar format
would add a dependency, which waits for the owner's go.
