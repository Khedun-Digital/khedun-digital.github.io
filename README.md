# Kyle Bryce Khedun · Portfolio

This repository contains the editable portfolio source and a ready-to-publish build in `docs/`. The hero uses the left-facing cutout and About, immediately below, uses the three-quarter portrait.

## Publish on GitHub Pages

The organization site is configured for [khedun-digital.github.io](https://khedun-digital.github.io/).
Use the public repository `Khedun-Digital/khedun-digital.github.io`, branch `main`, and publishing folder `/docs`.

For a first upload from an extracted copy, open Terminal in the folder containing this README. With GitHub CLI signed in and the root repository still uncreated, run:

```bash
git init -b main
git add .
git commit -m "Publish Kyle Bryce Khedun portfolio"
gh repo create Khedun-Digital/khedun-digital.github.io --public --source=. --remote=origin --push
gh api --method POST repos/Khedun-Digital/khedun-digital.github.io/pages -f 'source[branch]=main' -f 'source[path]=/docs' -f build_type=legacy
```

You can also select **Deploy from a branch**, `main`, and `/docs` in the repository's **Settings → Pages**. If the repository already exists, check its contents before adding the portfolio. GitHub Pages publishes the web-ready portraits in `docs/assets/` alongside the site.

## Edit and rebuild

| Change | Edit |
| --- | --- |
| Bio, headline and contact links | `content/site.json` |
| Project entries | `content/projects.json` |
| Field notes | `content/notes.json` |
| Homepage layout | `templates/home.html` |
| Shared header and footer | `templates/base.html` |
| Styling | `src/styles/site.css` |
| Interactions and chapter transitions | `src/scripts/` |

Use Python 3.10 or newer. This command regenerates the contents of `docs/` from the source files:

```bash
python3 tools/build.py --pages
```

Once you know your Pages URL, use it to generate absolute sharing metadata and a sitemap. Use the root Pages URL when rebuilding the public version.

```bash
SITE_ORIGIN=https://khedun-digital.github.io python3 tools/build.py --pages
```

Commit changes to the editable source and generated `docs/` together. To preview your build locally, run:

```bash
python3 -m http.server 4173 --directory docs
```

Open [http://localhost:4173](http://localhost:4173). Run `python3 -m unittest discover -s tests` for the static checks.

## Credits

The portraits derive from the supplied facial image set. The website uses the separately cropped and edited left-profile and three-quarter views from the supplied facial image set. Noto Serif Display is distributed under the SIL Open Font License. See `src/assets/noto-font-copyright.txt`. The portfolio has no public source or portrait licence.
