# Football In the Numbers

Static site for the [Football In the Numbers](https://www.youtube.com/channel/UCsG7OrMPR17yAfk06vEJjUg) YouTube channel. GitHub Pages serves it at [nfl.sportsinthenumbers.com](https://nfl.sportsinthenumbers.com).

Pages are plain HTML and CSS. `scripts/build.py` writes them from `data/videos.json`. The generated files are committed, so the site does not need a build on GitHub.

## Add a video

1. Confirm the upload is public, and that it is not deleted or superseded. The `excluded` list in `data/videos.json` is the reminder for ones that must stay off the site.
2. Add an object to the front of the `videos` array (newest first). Copy figures only from that video's stats lock. Do not round, update, or fill in a number that is not in the lock. Every stat needs a `lockQuote` (an exact snippet from the lock that contains every number in the label and value) and a source. Use a `url` only when that URL is in the lock.
3. If you have the lock file locally, check it:

   ```bash
   python3 scripts/check_stats.py /path/to/lock/files
   ```

   The directory must contain a file named exactly as `statsLock`.
4. Rebuild and commit the JSON plus the generated pages:

   ```bash
   python3 scripts/build.py
   ```

A video object looks like this:

```json
{
  "id": "VIDEO_ID",
  "slug": "short-kebab-title",
  "title": "Exact public title",
  "date": "YYYY-MM-DD",
  "format": "short",
  "statsLock": "stats_lock_file.txt",
  "summary": "A few sentences. Only locked figures.",
  "description": "Meta description. Only locked figures.",
  "highlights": [
    {"value": "FROM THE LOCK", "label": "Label", "detail": "Only locked context"}
  ],
  "stats": [
    {
      "group": "Group",
      "items": [
        {
          "label": "Label",
          "value": "Figure copied from the lock",
          "lockQuote": "exact substring of the lock file",
          "sources": [{"name": "ESPN", "url": "https://..."}]
        }
      ]
    }
  ]
}
```

`format` is `short` or `long`. `lockQuote` is not shown on the page. The checker requires it. Set `"wide": true` on a card that should span the grid.

## What is on the site

Public on YouTube and included:

- `gmz7OPybY6Y` — Chiefs at Bengals, Week 14 preview (Dec 9)
- `_FnRV6mt8QU` — Seahawks 36, Cowboys 10 (Dec 8). This replaced `auCFGMSGfPA`.
- `QLtUDkFpsBk` — Vikings 9-3 defensive breakdown (Dec 7)
- `hSddLLtlu-s` — Vikings pass rush vs Tommy DeVito (Dec 7)

The published log still says `private` for the two Dec 7 uploads. Both resolve on YouTube and are not deleted or superseded, so they are included. Skipped: `auCFGMSGfPA` (private, superseded) and `kytGQtrIC9E` (deleted, superseded by `gmz7OPybY6Y`).

## Analytics

Every page includes the Google Analytics 4 gtag snippet. The measurement ID is `G-GXXD6KZLJ0`, set once as `GA_MEASUREMENT_ID` in `scripts/build.py`. Change it there and rebuild.

## Local preview

From the repo root:

```bash
python3 -m http.server 8080
```

Then open `http://127.0.0.1:8080/`.

## Pages hosting

`CNAME` contains `nfl.sportsinthenumbers.com`. `.nojekyll` is present so GitHub Pages serves the files as they are. This repo does not change GitHub settings; point Pages at the `main` branch root when you are ready.

Headings use [Barlow](https://github.com/jpt/barlow), licensed under the SIL Open Font License. See `assets/fonts/OFL.txt`.
