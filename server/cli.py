import argparse
import json
import sys

from .algorithm import compare_all, matched_runs
from .loader import load_documents

COLORS = {"identical": "\033[91m", "copy": "\033[91m", "suspicious": "\033[93m", "low": "\033[92m", "clean": "\033[92m"}
RESET = "\033[0m"


def build_parser():
    parser = argparse.ArgumentParser(prog="muqarin", description="Compare a folder of submissions for copied work.")
    parser.add_argument("target", help="Folder of submissions, or a single file.")
    parser.add_argument("--mode", choices=("auto", "text", "code"), default="auto")
    parser.add_argument("--size", type=int, default=None, help="Shingle size in tokens.")
    parser.add_argument("--window", type=int, default=3)
    parser.add_argument("--threshold", type=float, default=0.15, help="Only show pairs at or above this containment.")
    parser.add_argument("--json", dest="json_path", default=None, help="Write the full report as JSON.")
    parser.add_argument("--runs", type=int, default=2, help="Matched passages to show per pair.")
    parser.add_argument("--no-color", action="store_true")
    return parser


def sizes_for(mode):
    return (4, 3) if mode == "code" else (3, 3)


def render(pairs, documents, threshold, run_limit, use_color):
    by_name = {document["name"]: document for document in documents}
    lines = []
    flagged = [pair for pair in pairs if pair["containment"] >= threshold]
    lines.append("compared %d documents, %d pairs, %d flagged" % (len(documents), len(pairs), len(flagged)))
    lines.append("")
    for pair in flagged:
        percent = round(pair["containment"] * 100)
        color = COLORS.get(pair["band"], "") if use_color else ""
        reset = RESET if use_color else ""
        lines.append("%s%3d%%  %-24s %-24s %s%s" % (color, percent, pair["left"], pair["right"], pair["label"], reset))
        if run_limit > 0:
            left = by_name[pair["left"]]
            right = by_name[pair["right"]]
            size, window = sizes_for(left["mode"])
            for run in matched_runs(left["tokens"], right["tokens"], max(3, size), run_limit, left["display"]):
                snippet = run["text"][:110]
                lines.append("        %d words: %s" % (run["length"], snippet))
        lines.append("")
    return "\n".join(lines)


def main(argv=None):
    args = build_parser().parse_args(argv)
    documents = load_documents(args.target, args.mode)
    if len(documents) < 2:
        print("Need at least two non-empty documents to compare.", file=sys.stderr)
        return 2

    if args.mode == "code":
        prose = [document["name"] for document in documents if not any(ch.isascii() and ch.isalpha() for ch in document["text"])]
        if prose:
            print("warning: forced code mode on files with no Latin identifiers: %s" % ", ".join(prose), file=sys.stderr)
            print("warning: run without --mode so each file is compared as what it is.", file=sys.stderr)

    size, window = sizes_for(documents[0]["mode"])
    size = args.size or size
    pairs = compare_all(documents, size=size, window=args.window)
    use_color = sys.stdout.isatty() and not args.no_color
    print(render(pairs, documents, args.threshold, args.runs, use_color))

    if args.json_path:
        report = {
            "documents": [
                {"name": document["name"], "path": document["path"], "mode": document["mode"], "tokens": len(document["tokens"])}
                for document in documents
            ],
            "pairs": pairs,
        }
        with open(args.json_path, "w", encoding="utf-8") as handle:
            json.dump(report, handle, ensure_ascii=False, indent=2)
        print("report written to %s" % args.json_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
