# Visage Plastic Surgery

Authorised rebuild of <https://www.visageplasticsurgery.co.nz/>, preserving the existing visual design.

## Run locally

Requires Python 3.10 or newer; serving the site needs no additional packages.

```sh
python3 serve.py --port 3000
```

Open <http://localhost:3000>. Publish the `site/` directory on a static host; `netlify.toml` already selects this directory.

## What is included

- Existing layouts, responsive breakpoints, typography, colours, photos, logos and Divi interactions.
- 362 public page paths, including procedure pages, news, archive pagination, historical URLs and document redirects.
- Local copies of available stylesheets, scripts, fonts, images, PDFs, audio and video. Existing YouTube and Brightcove embeds still use their respective providers.
- Original navigation, dropdown menus, image links, phone links and email links.
- A dependency-free local server, a repeatable capture tool and six repository checks.

This is a **static front-end rebuild**, not a WordPress database or CMS migration. Page HTML is in `site/<page-path>/index.html`; shared assets retain their original paths under `site/wp-content/` and `site/wp-includes/`. Edit those files directly to update the rebuild without WordPress.

## Forms and launch status

Contact and patient-registration forms retain their appearance but **do not send or save submissions**. Submitting displays an explicit preview notice, never a false success message. The original site's WordPress form endpoints, captured form tokens, anti-spam JavaScript and Google tracking have been removed.

Before accepting patient information, connect an approved secure form backend, configure consent, spam protection and delivery, and verify the entire submission flow. The static server is not a form backend.

The rebuild is intentionally marked `noindex, nofollow`, and `robots.txt` blocks indexing. Canonical links still reference the original website. Before production launch, review the deployment domain and SEO settings, restore only approved analytics, connect forms, and resolve or retire historical broken links.

One original audio recording is approximately 83 MB. It is preserved unchanged; check your deployment host's individual-file limits.

## Verification

```sh
python3 -m unittest discover -s tools -p 'test_*.py' -v
```

The checks cover captured pages, local resources and CSS dependencies, internal links, safe form actions and removal of live tracking/form tokens. Unavailable source resources are recorded in `site/site-manifest.json`; tests distinguish these known source issues from new missing files.

Desktop (1440 px) and mobile (390 px) homepage screenshots matched the fully loaded original pixel-for-pixel during verification. Contact and breast-reduction pages matched layout dimensions and were visually compared at desktop size. This is representative verification, not a pixel comparison of every archived page.

See [SOURCE-ISSUES.md](SOURCE-ISSUES.md) for unavailable material on the original site.

## Refresh from the authorised source

Refreshing overwrites generated page HTML and can replace assets. Commit any manual edits first.

```sh
python3 -m venv .venv
.venv/bin/pip install -r tools/requirements.txt
.venv/bin/python tools/mirror_site.py
python3 -m unittest discover -s tools -p 'test_*.py' -v
```

The capture tool reads the public sitemaps and linked pages, preserves original markup/styles, downloads available assets and rewrites references locally. `.mirror-cache/` caches source responses; remove it before a fresh capture of changed source content. Remove the corresponding local asset files as well if their content has changed without a URL change.
