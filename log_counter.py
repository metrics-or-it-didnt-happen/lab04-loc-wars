#!/usr/bin/env python3
"""LOC Counter - counting lines of code for Python files."""

import sys
from dataclasses import dataclass
from pathlib import Path

EXCLUDED_DIRS = {".venv", "venv", "__pycache__", ".git", "node_modules", ".tox", ".eggs"}


@dataclass
class FileStats:
    """Line count statistics for a single file."""
    path: str
    loc: int = 0       # Wszystkie linie
    sloc: int = 0      # Kod (niepuste, niekomentarzowe)
    comments: int = 0  # Komentarze (# oraz docstringi)
    blank: int = 0     # Puste linie
    # Invariant: loc == sloc + comments + blank


def count_lines(filepath: Path) -> FileStats:
    """Count LOC, SLOC, comments, and blank lines in a Python file."""
    stats = FileStats(path=str(filepath))
    
    in_docstring = False
    docstring_delimiter = None  # Przechowuje aktualny znacznik: '"""' lub "'''"

    try:
        with open(filepath, "r", encoding="utf-8", errors="replace") as f:
            for line in f:
                stats.loc += 1
                stripped = line.strip()

                # 1. Badamy puste linie
                if not stripped:
                    if in_docstring:
                        stats.comments += 1
                    else:
                        stats.blank += 1
                    continue

                # 2. Badamy wnetrze docstringa wiele-lini
                if in_docstring:
                    stats.comments += 1
                    if docstring_delimiter in stripped:
                        # Sprawdzamy, czy docstring się zamyka w tej linii
                        in_docstring = False
                        docstring_delimiter = None
                    continue

                # 3. Badamy, czy to poczatek nowego doc-str
                found_quotes = None
                if stripped.startswith('"""'):
                    found_quotes = '"""'
                elif stripped.startswith("'''"):
                    found_quotes = "'''"

                if found_quotes:
                    stats.comments += 1
                    # Badamy, czy to docstring jednoliniowy np. """Tekst"""
                    content_after_open = stripped[3:]
                    if found_quotes in content_after_open:
                        in_docstring = False
                    else:
                        in_docstring = True
                        docstring_delimiter = found_quotes
                    continue

                # 4. Standardowy komentarz typu #
                if stripped.startswith("#"):
                    stats.comments += 1
                    continue

                # 5. Czysty kod (SLOC) - w tym inline comments, np. x = 1
                stats.sloc += 1

    except Exception as e:
        print(f"Błąd podczas przetwarzania pliku {filepath}: {e}", file=sys.stderr)

    return stats


def find_python_files(directory: Path) -> list[Path]:
    """Recursively find all .py files, skipping excluded directories."""
    result = []
    for path in sorted(directory.rglob("*.py")):
        # Pomiń pliki w wykluczonych katalogach
        if any(excluded in path.parts for excluded in EXCLUDED_DIRS):
            continue
        result.append(path)
    return result


def print_report(files_stats: list[FileStats]) -> None:
    """Print formatted report."""
    print(f"{'Plik':<60} {'LOC':>6} {'SLOC':>6} {'Comm':>6} {'Blank':>6}")
    print("-" * 86)

    for fs in files_stats:
        short_path = fs.path if len(fs.path) < 58 else "..." + fs.path[-55:]
        print(f"{short_path:<60} {fs.loc:>6} {fs.sloc:>6} "
              f"{fs.comments:>6} {fs.blank:>6}")

    # Podsumowanie
    total_loc = sum(f.loc for f in files_stats)
    total_sloc = sum(f.sloc for f in files_stats)
    total_comments = sum(f.comments for f in files_stats)
    total_blank = sum(f.blank for f in files_stats)

    print("-" * 86)
    print(f"{'RAZEM':<60} {total_loc:>6} {total_sloc:>6} "
          f"{total_comments:>6} {total_blank:>6}")
    print(f"\nPlików: {len(files_stats)}")
    if total_sloc > 0:
        print(f"Komentarze/kod: {total_comments/total_sloc:.1%}")
    if total_loc > 0:
        print(f"Puste/całość:   {total_blank/total_loc:.1%}")


def main():
    if len(sys.argv) < 2:
        print("Użycie: python loc_counter.py <katalog>")
        sys.exit(1)

    directory = Path(sys.argv[1])
    if not directory.is_dir():
        print(f"Nie znaleziono katalogu: {directory}")
        sys.exit(1)

    py_files = find_python_files(directory)
    print(f"Znaleziono {len(py_files)} plików .py\n")

    stats = [count_lines(f) for f in py_files]
    stats = [s for s in stats if s.loc > 0]  # Pomiń puste pliki

    print_report(stats)


if __name__ == "__main__":
    main()
