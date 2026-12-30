#!/usr/bin/env python3
"""Write a right-to-left copy of an archify page whose text is Persian.

archify lays all text out left to right. The copy, <name>.fa.html, sets the Explain panel to
right-to-left and lets each diagram label follow its own first letter. The original is not
changed, so archify's checks on it stay valid.

Usage: rtl.py <page.html>
"""

import sys
from pathlib import Path

STYLE = """<style id="rtl-fa">
.semantic-passport-explanation-title,
.semantic-passport-explanation-body p { direction: rtl; text-align: right; }
.semantic-passport-explanation-body p { font-size: 0.8rem; line-height: 1.9; }
h1, svg text { unicode-bidi: plaintext; }
</style>
"""


def add_rtl(html: str) -> str:
    # The last </head>: the viewer's scripts may hold the same text earlier in the file.
    head, found, rest = html.rpartition("</head>")
    if not found:
        raise ValueError("no </head> in the page")
    return head + STYLE + found + rest


def main(argv: list[str]) -> int:
    if len(argv) != 1:
        print(__doc__, file=sys.stderr)
        return 2
    page = Path(argv[0])
    out = page.with_suffix(".fa.html")
    out.write_text(add_rtl(page.read_text(encoding="utf-8")), encoding="utf-8")
    print(out)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
