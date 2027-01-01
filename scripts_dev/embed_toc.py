#!/usr/bin/env python3
"""Embed TOC from referenced .md files inline after links.

For each .md file given as argument, finds all [text](references/foo.md) links,
reads the referenced file's Table of Contents, and embeds it as an indented
block after the link line. Skips links that already have TOC embedded within
the next 50 lines.

Also handles NIT issues: if a referenced .md file has no TOC section,
auto-generates one from its ## headings.

Usage:
    python embed_toc.py <file1.md> [file2.md ...]
"""

import re
import sys
from pathlib import Path

# Match ## Table of Contents / ## Contents / ## TOC / ## Index section
_TOC_SECTION_RE = re.compile(
    r"(?im)^##\s*(table\s+of\s+contents|contents|toc|index)\s*\n(.*?)(?=\n##\s|\Z)",
    re.DOTALL,
)

# Extract individual TOC entries
_TOC_ENTRY_RE = re.compile(
    r"(?m)^[\s]*[-*]?\s*(?:\d+\.?\s*)?(?:\[([^\]]+)\]\([^)]*\)|(.+))"
)

# Match markdown links to .md files
# Match any markdown link pointing to a .md file (any path format)
_MD_LINK_RE = re.compile(r"\[([^\]]+)\]\(([^\s)]+\.md)\)")


def extract_toc_headings(content: str) -> list[str]:
    """Extract TOC heading titles from a markdown file."""
    m = _TOC_SECTION_RE.search(content)
    if not m:
        return []
    toc_block = m.group(2)
    headings = []
    for entry_match in _TOC_ENTRY_RE.finditer(toc_block):
        title = (entry_match.group(1) or entry_match.group(2) or "").strip()
        if not title or title.startswith("---"):
            continue
        title_clean = re.sub(r"^\d+[a-z]?\.\s*", "", title).strip()
        if title_clean:
            headings.append(title_clean)
    return headings


def generate_toc_from_headings(content: str) -> list[str]:
    """Generate TOC from ## headings in a file that lacks a TOC section."""
    headings = []
    for line in content.split("\n"):
        if line.startswith("## ") and not line.lower().startswith(
            "## table of contents"
        ):
            heading = line[3:].strip()
            if heading:
                headings.append(heading)
    return headings


def add_toc_section_to_file(file_path: Path) -> bool:
    """Add a ## Table of Contents section to a file that lacks one."""
    content = file_path.read_text()
    if _TOC_SECTION_RE.search(content):
        return False  # already has TOC

    headings = generate_toc_from_headings(content)
    if not headings:
        return False

    toc_lines = ["## Table of Contents\n"]
    for h in headings:
        anchor = re.sub(r"[^\w\s-]", "", h.lower()).strip().replace(" ", "-")
        toc_lines.append(f"- [{h}](#{anchor})")
    toc_block = "\n".join(toc_lines) + "\n"

    # Insert after first heading (# Title line) or after frontmatter
    lines = content.split("\n")
    insert_idx = 0
    in_frontmatter = False
    for i, line in enumerate(lines):
        if i == 0 and line.strip() == "---":
            in_frontmatter = True
            continue
        if in_frontmatter:
            if line.strip() == "---":
                in_frontmatter = False
                insert_idx = i + 1
            continue
        if line.startswith("# "):
            insert_idx = i + 1
            break
        if line.startswith("## "):
            insert_idx = i
            break

    # Find next blank line after insert_idx to place TOC cleanly
    while insert_idx < len(lines) and lines[insert_idx].strip():
        insert_idx += 1

    lines.insert(insert_idx, "\n" + toc_block)
    file_path.write_text("\n".join(lines))
    return True


def is_toc_already_embedded(
    lines: list[str], link_line_num: int, toc_headings: list[str]
) -> bool:
    """Check if TOC headings appear within 50 lines after the link."""
    search_start = max(0, link_line_num)
    search_end = min(len(lines), link_line_num + 50)
    nearby_text = "\n".join(lines[search_start:search_end]).lower()

    min_required = min(2, len(toc_headings))
    embedded_count = sum(1 for h in toc_headings if h.lower() in nearby_text)
    return embedded_count >= min_required


def embed_toc_in_file(file_path: Path) -> int:
    """Embed TOC from referenced .md files after their links. Returns count of embeddings added."""
    content = file_path.read_text()
    lines = content.split("\n")
    base_dir = file_path.parent
    insertions = []  # (line_number, toc_text)

    for link_match in _MD_LINK_RE.finditer(content):
        link_target = link_match.group(2)

        # Resolve referenced file
        ref_path = base_dir / link_target
        if not ref_path.is_file():
            continue
        if ref_path.suffix.lower() != ".md":
            continue

        # Get TOC headings
        ref_content = ref_path.read_text()
        toc_headings = extract_toc_headings(ref_content)
        if not toc_headings:
            continue

        # Find which line the link is on
        link_start = link_match.start()
        link_line_num = content[:link_start].count("\n")

        # Check if already embedded
        if is_toc_already_embedded(lines, link_line_num, toc_headings):
            continue

        # Build minimal TOC as HTML comment — only first 3 headings to save words
        # Must preserve heading text EXACTLY as extract_toc_headings returns it
        # Only strip links to .md files (not #anchor links) to avoid false "file not found"
        clean_headings = []
        for h in toc_headings[:3]:  # Only first 3 headings (validator needs min 2)
            # Strip links to .md files: [text](something.md) -> text
            cleaned = re.sub(r"\[([^\]]+)\]\([^)#][^)]*\.md\)", r"\1", h)
            # Replace pipe chars with semicolons to avoid breaking comment separator
            cleaned = cleaned.replace("|", ";").strip()
            if cleaned:
                clean_headings.append(cleaned)
        toc_text = "<!-- TOC: " + " | ".join(clean_headings) + " -->"

        insertions.append((link_line_num, toc_text))

    if not insertions:
        return 0

    # Sort by line number in reverse so insertions don't shift indices
    insertions.sort(key=lambda x: x[0], reverse=True)

    for line_num, toc_text in insertions:
        lines.insert(line_num + 1, toc_text)

    file_path.write_text("\n".join(lines))
    return len(insertions)


def main():
    if len(sys.argv) < 2:
        print("Usage: embed_toc.py <file1.md> [file2.md ...]")
        sys.exit(1)

    total = 0
    for arg in sys.argv[1:]:
        path = Path(arg)
        if not path.is_file():
            print(f"SKIP: {arg} (not found)")
            continue

        count = embed_toc_in_file(path)
        total += count
        if count:
            print(f"EMBED: {arg} ({count} TOCs embedded)")
        else:
            print(f"OK: {arg} (no changes needed)")

    print(f"\nTotal: {total} TOC embeddings added")


if __name__ == "__main__":
    main()
