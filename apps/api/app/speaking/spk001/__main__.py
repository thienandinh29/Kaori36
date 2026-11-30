"""`python -m app.speaking.spk001 run | corpus ROOT | check MANIFEST | extract MANIFEST` (5.6)."""

import argparse
import sys
from pathlib import Path
from typing import Any

from app.config import REPO_ROOT, get_settings
from app.speaking.spk001 import extract, manifest

PRIVATE = REPO_ROOT / "data" / "private"
DEFAULT_OUT = PRIVATE / "spk-001" / "features.jsonl"


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="python -m app.speaking.spk001", description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("check", help="validate a manifest and print its counts")
    c.add_argument("manifest", type=Path)
    e = sub.add_parser("extract", help="make one feature row per recording (resumable)")
    e.add_argument("manifest", type=Path)
    e.add_argument("--out", type=Path, default=DEFAULT_OUT)
    e.add_argument("--asr-url", default="", help="the recognition service (default: ASR_URL)")
    e.add_argument("--no-language", action="store_true", help="skip grammar and vocabulary checks")
    k = sub.add_parser("corpus", help="the Speak & Improve Corpus 2025 to a manifest (T3)")
    k.add_argument("root", type=Path, help="the corpus folder (sandi-corpus-2025)")
    k.add_argument("--out", type=Path, default=PRIVATE / "spk-001")
    k.add_argument("--splits", nargs="+", default=["dev", "eval"])
    k.add_argument(
        "--submissions", type=int, default=0, help="only the first N submissions per split (timing)"
    )
    k.add_argument("--no-convert", action="store_true", help="list only audio already converted")
    r = sub.add_parser("run", help="corpus, conversion and extraction in one resumable command")
    r.add_argument("root", type=Path, help="the corpus folder (sandi-corpus-2025)")
    r.add_argument("--out", type=Path, default=PRIVATE / "spk-001")
    r.add_argument("--splits", nargs="+", default=["dev", "eval"])
    r.add_argument("--submissions", type=int, default=0, help="only the first N per split")
    r.add_argument("--asr-url", default="", help="the recognition service (default: ASR_URL)")
    r.add_argument("--no-language", action="store_true", help="skip grammar and vocabulary checks")
    r.add_argument("--limit", type=int, default=0, help="stop after N recordings this run")
    r.add_argument("--hours", type=float, default=0.0, help="stop after this many hours")
    args = p.parse_args(argv)
    if args.cmd == "run":
        return _run(args)
    if args.cmd == "corpus":
        from app.speaking.spk001 import corpus

        try:
            counts = corpus.build(
                args.root,
                args.out,
                PRIVATE,
                args.splits,
                args.submissions,
                None if args.no_convert else corpus.ffmpeg_convert,
            )
        except manifest.ManifestError as exc:
            print(f"corpus: {exc}", file=sys.stderr)
            return 2
        print(f"{counts} -> {args.out / corpus.MANIFEST}")
        return 0
    try:
        items = manifest.load(args.manifest)
        if args.cmd == "check":
            by = {s: sum(1 for i in items if i.split == s) for s in manifest.SPLITS}
            named = {i.speaker for i in items if i.speaker}
            who = f"speakers {len(named)}" if named else "no speaker ids"
            if named and len(named) < len(items) and any(not i.speaker for i in items):
                who += f" ({sum(1 for i in items if not i.speaker)} recordings without one)"
            print(f"{len(items)} recordings; splits {by}; {who}")
            return 0
        manifest.guard(items, args.out, PRIVATE)
    except manifest.ManifestError as exc:
        print(f"manifest: {exc}", file=sys.stderr)
        return 2

    from app.speaking.transcribe import Unavailable, service_transcribe

    settings = get_settings()
    url = args.asr_url or settings.asr_url
    needs_asr = any(i.words is None for i in items)
    if needs_asr and not url:
        print("some recordings have no transcript: set ASR_URL or --asr-url", file=sys.stderr)
        return 2
    transcribe = service_transcribe(url) if url else None
    nlp, language = _tools(args.no_language)
    try:
        counts = extract.run(items, args.out, transcribe, nlp, language, log=print)
    except Unavailable as exc:
        print(f"recognition service unavailable: {exc}. Run again to resume.", file=sys.stderr)
        return 3
    print(f"{counts} -> {args.out}")
    return 0


def _tools(no_language: bool) -> tuple[Any, Any]:
    """The language tools extraction needs: spaCy, and with grammar checks the whole step."""
    import spacy

    from app.speaking.language import build_step

    if no_language:
        return spacy.load("en_core_web_sm"), None
    from app.services.writing import load_grammar_step

    settings = get_settings()
    grammar = load_grammar_step(
        settings.writing_dir, settings.courses_dir, settings.languagetool_url
    )
    return grammar.nlp, build_step(settings, grammar)


def _run(args: argparse.Namespace) -> int:
    from app.speaking.spk001 import pipeline
    from app.speaking.transcribe import Unavailable, service_transcribe

    url = args.asr_url or get_settings().asr_url
    if not url:
        print("set ASR_URL or --asr-url (the recognition service)", file=sys.stderr)
        return 2
    opts = pipeline.Options(
        root=args.root,
        out=args.out,
        private=PRIVATE,
        asr_url=url,
        splits=args.splits,
        submissions=args.submissions,
        no_language=args.no_language,
        limit=args.limit,
        hours=args.hours,
    )
    try:
        entry = pipeline.run(
            opts, lambda: _tools(args.no_language), service_transcribe(url), repo=REPO_ROOT
        )
    except manifest.ManifestError as exc:
        print(f"run: {exc}", file=sys.stderr)
        return 2
    except Unavailable as exc:
        print(f"recognition service unavailable: {exc}. Run again to resume.", file=sys.stderr)
        return 3
    print(pipeline.describe(entry))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
