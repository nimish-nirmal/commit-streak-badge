# commit-streak-badge

GitHub contribution streak SVG card generator. Shows total contributions, current streak, and longest streak.

![License](https://img.shields.io/badge/license-MIT-blue.svg)
![Format](https://img.shields.io/badge/output-SVG-orange.svg)

## Live demo

https://nimish-nirmal.github.io/commit-streak-badge/demo/

Hosted cards (pre-generated, regenerated daily):

https://nimish-nirmal.github.io/commit-streak-badge/cards/<username>.svg

GitHub Pages hosts static files only, so it cannot run a live API endpoint or accept secrets. Embed the hosted card URL above rather than a live query URL.

## Quick start

### Option 1: Hosted card (no self-hosting)

Open an issue in this repo whose title or body contains `streak-card: <username>` (optionally add `theme=<name>`), or run the `update-cards` workflow with `workflow_dispatch`. The card is generated at `cards/<username>.svg` and regenerated daily. Embed it:

```markdown
[![GitHub Streak](https://nimish-nirmal.github.io/commit-streak-badge/cards/<username>.svg)](https://github.com/<username>)
```

### Option 2: GitHub Action in your own repo

Copy this into `.github/workflows/streak.yml`:

```yaml
name: Streak card
on:
  schedule:
    - cron: "0 0 * * *"
  workflow_dispatch:
permissions:
  contents: write
jobs:
  streak:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: nimish-nirmal/commit-streak-badge@main
        with:
          user: <username>
          theme: dark
          mode: daily
          options: exclude_days=Sat,Sun&short_numbers=true
          output_path: profile/streak.svg
          token: ${{ secrets.GITHUB_TOKEN }}
      - run: |
          git config user.name "github-actions[bot]"
          git config user.email "41898282+github-actions[bot]@users.noreply.github.com"
          git add profile/streak.svg
          git commit -m "chore(streak): update streak card" || true
          git push
```

Leave `token` empty to let the caller workflow inject `secrets.GITHUB_TOKEN`; never put a token in a URL.

### Option 3: Local CLI

```bash
PYTHONPATH=src/python python3 -m commit_streak.cli --user <username> --theme dark --output streak.svg
```

Offline demo data: add `--demo`. Fixture file: `--calendar-file calendar.json` with `{"days": [["2024-01-01", 3], ...]}`. JSON stats: `--type json`.

## Themes

26 themes live in `src/themes.json`. Matching is case-insensitive and treats `_` as `-`; an unknown name falls back to `default`.

default, dark, highcontrast, transparent, ember, midnight, ocean, forest, violet, rose, gold, cyber, coffee, nordic, night, warm-dark, pastel, mint, lavender, coral, mono, slate, sunset-gradient, sunrise-gradient, ocean-gradient, aurora

## Options reference

| Parameter | Values | Default / effect |
|-----------|--------|------------------|
| user | GitHub username | required |
| theme | any theme name | `default` |
| type | svg, json | `svg`; `png` returns an error |
| mode | daily, weekly | `daily`; weekly ignores exclude_days |
| card_width | pixels, max 3000 | `495` |
| card_height | 170–2000 | `195` |
| border_radius | 0–248 | `4.5` |
| hide_border | true, false | false; `true` makes the border transparent |
| background | hex, CSS color name, or gradient `angle,start,end` | theme-dependent |
| border | hex, CSS color name | theme-dependent |
| stroke | hex, CSS color name | theme-dependent |
| ring | hex, CSS color name | theme-dependent |
| fire | hex, CSS color name | theme-dependent |
| currStreakNum | hex, CSS color name | theme-dependent |
| sideNums | hex, CSS color name | theme-dependent |
| currStreakLabel | hex, CSS color name | theme-dependent |
| sideLabels | hex, CSS color name | theme-dependent |
| dates | hex, CSS color name | theme-dependent |
| excludeDaysLabel | hex, CSS color name | theme-dependent |
| date_format | PHP-style tokens (d, j, D, l, F, M, m, n, Y, y); `[...]` omitted when the year is current | none (shows `Mon DD` or `Mon DD, YYYY`) |
| timezone | IANA name | local server time; invalid name → 400 error |
| short_numbers | true, false | false (1250 stays `1,250`; true shows `1.3K`) |
| disable_animations | true, false | false |
| exclude_days | `Sat,Sun` style list | none; daily mode only |
| starting_year | year ≥ 2005 | account creation year |
| hide_total_contributions | true, false | false |
| hide_current_streak | true, false | false |
| hide_longest_streak | true, false | false |

Hiding all three sections returns a 400 error. Colors accept 3, 4, 6, or 8-digit hex with or without `#`, or a CSS color name; invalid values fall back to the theme.

## Customization examples

Dark theme, hide weekends, short numbers:

```markdown
[![Streak](https://nimish-nirmal.github.io/commit-streak-badge/cards/<username>.svg?theme=dark&exclude_days=Sat,Sun&short_numbers=true)](https://github.com/<username>)
```

Weekly mode with gradient background:

```markdown
[![Streak](https://nimish-nirmal.github.io/commit-streak-badge/cards/<username>.svg?mode=weekly&background=45,8338EC,FF006E,FB5607)](https://github.com/<username>)
```

Gradient background with custom streak color:

```markdown
[![Streak](https://nimish-nirmal.github.io/commit-streak-badge/cards/<username>.svg?theme=ocean&currStreakNum=0969DA&ring=0969DA)](https://github.com/<username>)
```

## Self-hosting / local dev

Clone the repo, then set `GITHUB_TOKEN` (never pass a token in a URL). Start the local server:

```bash
npm run demo
```

It runs a Python server on port 8000 serving the demo and the `/api` endpoint. Set `STREAK_DEMO=1` or `STREAK_FIXTURE_FILE` to serve fixture data instead of live GitHub data.

Run tests:

```bash
npm test
PYTHONPATH=src/python python3 -m unittest discover -s tests/python -v
```

## How hosted cards stay updated

A maintainer or repository workflow generates cards with the `update-cards.yml` action: on a daily schedule, on `workflow_dispatch`, or when an issue contains `streak-card: <username>` (optionally `theme=<name>`). Cards are written to `cards/<username>.svg`, committed, and pushed. Embed the hosted Pages URL; cards refresh once per day.

## Limitations

- GitHub only.
- English only; there is no `locale` parameter.
- `type=png` is unsupported and returns an error card (or 501 JSON).
- Weekly mode ignores `exclude_days`.
- Card width max 3000 px; height 170–2000 px.
- Demo data is re-based sample data, not real user data.
- Token must come from the environment or secrets, never a URL. GitHub API rate limits apply.
- Pages serves static files only: no live API endpoint, no secrets.

## Contributing

Run `npm test` and the Python unittest suite before opening a pull request. Match existing code style and keep changes minimal.

## License

MIT License

Copyright (c) 2026 Nimish Nirmal

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
