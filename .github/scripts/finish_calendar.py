"""Turn the raw lowlighter/metrics calendar into light and dark versions.

    python3 finish_calendar.py raw.svg assets/

Stops with an error, leaving the published images alone, if the render is not
the calendar we expect.
"""
import re
import sys
from pathlib import Path

raw = Path(sys.argv[1]).read_text(encoding="utf-8")
out = Path(sys.argv[2])

if "Unexpected error" in raw or "Best streak" not in raw:
    sys.exit("metrics did not render the calendar")

# The numbers count contributions (commits, pull requests, issues, reviews).
raw = raw.replace("Commits streaks", "Contribution streak").replace("Commits per day", "Contributions per day")
raw = re.sub(r"(Average per day at ~\d+)\.\d+", r"\1", raw)

# Fade the weeks in once, oldest first.
weeks = iter(range(100))
raw, found = re.subn(r'<g transform="(translate\([\d.]+, ?\d+\))">(?=\s*<g)',
                     lambda m: f'<g class="week" style="animation-delay:{next(weeks) * 25}ms" transform="{m[1]}">', raw)
if not 52 <= found <= 54:
    sys.exit(f"expected about 53 weeks, found {found}")
style = ("<style>@keyframes week{from{opacity:0}}.week{animation:week .5s ease-out backwards}"
         "@media (prefers-reduced-motion:reduce){.week{animation:none}}</style>")
raw = re.sub(r"<svg[^>]*>", lambda m: m[0] + style, raw, count=1)

# GitHub's own text, link and contribution colours for each theme.
THEMES = {
    "light": {"#777": "#59636e", "#0366d6": "#0969da", "#959da5": "#59636e"},
    "dark": {"#777": "#9198a1", "#0366d6": "#4493f8", "#959da5": "#9198a1",
             "#ebedf0": "#21262d", "#9be9a8": "#0e4429", "#40c463": "#006d32",
             "#30a14e": "#26a641", "#216e39": "#39d353"},
}
for theme, colours in THEMES.items():
    svg = re.sub(r"#[0-9a-fA-F]{3,6}\b", lambda m: colours.get(m[0].lower(), m[0]), raw)
    (out / f"calendar-{theme}.svg").write_text(svg, encoding="utf-8")
