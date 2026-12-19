# Nik Patel’s profile

The checked-in cards are animated. Generate preview.html using the steps below to see the static version. No server is needed.

## Rebuild locally

Use Python 3.12 or newer. From the project root run `python -m pip install fonttools==4.69.1`, then `python render.py`. The script invokes the pyftsubset module for each card. DM Mono Medium and its licence are in fonts/. Body text uses the portfolio's Arial, Helvetica, sans-serif stack.

For a new screenshot run `STATIC=1 python render.py` on macOS/Linux. In PowerShell use

```powershell
$env:STATIC = '1'
python render.py
Remove-Item Env:STATIC
```

Open preview.html and run `python render.py` again before committing to restore motion. The preview is self-contained and ignored by Git. Reduced-motion mode disables the CSS entrances and hides the decorative SMIL layer.

## Daily refresh

The workflow runs daily at 06:17 UTC on the default branch. For the first check, choose Actions → Refresh profile cards → Run workflow. Allow the workflow token to write repository contents and ensure branch rules permit bot pushes.

The workflow uses the built-in GitHub token. The calendar reflects contributions visible to that token, which may differ from a signed-in profile. To update locally with an existing GH_TOKEN environment variable, run `python render.py --refresh`. Regular renders are offline.

The JSON stores nonzero counts by ISO date through the indicated UTC date. Both charts cover 365 dates including that day. The first and last months may be partial. Today's streak allows an unfinished day. Best streak is within the window. Ties for busiest day go to the earliest date.

Project descriptions and destinations are in projects() and tiles() in render.py. The Portfolio tile points to the public source repository.
