# Secops-matrix slide deck

The slides walk through the whole Secops-matrix flow: laptop → Forgejo → Jenkins → registry → deploy to dev, staging and prod → Mattermost.

| Path | What it is |
|---|---|
| `secops-matrix-deck.html` | **Open this.** The 31 slides on one page, with icons loaded from `icons/`. Works offline in any browser. Speaker notes are left out. |
| `project/` | Source for the claude.ai Slides artifact: `deck.json` (slide order), `deck.css`, and `slides/<id>.html`. Speaker notes are in each slide's `<aside>`. Images use `/_blob/<id>` asset links, which only work inside the artifact. |
| `icons/` | Logos and line icons (SVG) used by the offline page. |
| `generator/` | Python scripts that wrote the slides: `gen.py` runs `review.py`, `round2.py` and `round3.py` as overrides, and `render.py` builds a preview page. Their paths point at the original working folder, so change the paths at the top of each script before running them. |
