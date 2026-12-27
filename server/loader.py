import os

from .algorithm import arabic_words, canonical_code_tokens, raw_code_tokens

TEXT_SUFFIXES = (".txt", ".md", ".text")
CODE_SUFFIXES = (".py", ".js", ".mjs", ".ts", ".java", ".c", ".h", ".cpp", ".cs", ".php", ".rb", ".go", ".rs")
SKIP_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv", "dist", "build"}


def read_text(path):
    with open(path, "rb") as handle:
        raw = handle.read()
    for encoding in ("utf-8-sig", "utf-8", "cp1256", "latin-1"):
        try:
            return raw.decode(encoding)
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", errors="replace")


def mode_for(path):
    suffix = os.path.splitext(path)[1].lower()
    return "code" if suffix in CODE_SUFFIXES else "text"


def tokens_for(text, mode):
    return canonical_code_tokens(text) if mode == "code" else arabic_words(text)


def display_for(text, mode):
    return raw_code_tokens(text) if mode == "code" else arabic_words(text)


def load_documents(target, mode="auto", extensions=None):
    paths = []
    if os.path.isdir(target):
        for root, directories, files in os.walk(target):
            directories[:] = [name for name in directories if name not in SKIP_DIRS]
            for name in sorted(files):
                path = os.path.join(root, name)
                suffix = os.path.splitext(name)[1].lower()
                if extensions and suffix not in extensions:
                    continue
                if not extensions and suffix not in TEXT_SUFFIXES + CODE_SUFFIXES:
                    continue
                paths.append(path)
    else:
        paths = [target]

    documents = []
    for path in sorted(paths):
        text = read_text(path)
        chosen = mode_for(path) if mode == "auto" else mode
        tokens = tokens_for(text, chosen)
        if not tokens:
            continue
        documents.append(
            {
                "name": os.path.basename(path),
                "path": os.path.abspath(path),
                "mode": chosen,
                "text": text,
                "tokens": tokens,
                "display": display_for(text, chosen),
            }
        )
    return documents
