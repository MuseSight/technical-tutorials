# MuseSight · Technical Tutorials

Practical guides to Python, networking, and reliable data collection.

[Read all tutorials](https://musesight.github.io/technical-tutorials/) · [Browse by topic](https://musesight.github.io/technical-tutorials/topics.html) · [Sitemap](https://musesight.github.io/technical-tutorials/sitemap.xml)

Each tutorial has a permanent reading page and a link to its Markdown source. Share the reading page when linking to an article.

## Start here

- [When Does a Personal Web Scraper Need a Proxy?](https://musesight.github.io/technical-tutorials/when-does-a-personal-web-scraper-need-a-proxy.html) · [Markdown](./when-does-a-personal-web-scraper-need-a-proxy.md)
- [Incremental Data Collection with SQLite](https://musesight.github.io/technical-tutorials/incremental-data-collection-sqlite-resume-after-interruption.html) · [Markdown](./incremental-data-collection-sqlite-resume-after-interruption.md)

## Publish a tutorial

Add a root-level file named `short-descriptive-slug.md` on `main`. Use the real publication time in UTC. Keep the file name stable after publication. Use the same title in the metadata and the first heading.

```markdown
---
layout: tutorial
title: "How to Resume a Python Job"
topic: Data collection
published_at: "2026-12-29T08:43:36Z"
description: "Store a checkpoint, test an interruption, and verify that the next run resumes correctly."
---

# How to Resume a Python Job

Start with the problem, then show a reproducible example.
```

`description` is optional: the first paragraph is the fallback. `author` defaults to MuseSight. Add `updated_at` in the same format when making a substantive revision. To introduce a new topic, use a new `topic` value.

GitHub Pages generates the homepage, topic index, article metadata, Markdown links, and sitemap. No manual index edits are needed. After deployment, [Check published tutorials](https://github.com/MuseSight/technical-tutorials/actions/workflows/check-pages.yml) checks the live pages and lists both links in its run summary. You can also run `python3 _tools/verify.py` against the published site.
