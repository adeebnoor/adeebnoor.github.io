# Adeeb Noor

Public site for [adeebnoor.github.io](https://adeebnoor.github.io/). Generated pages are committed. Rebuild them with `python scripts/build_site.py`.

## Refresh the public profile

The profile uses the same source records in both languages. Update public metadata in [data/public-works.json](data/public-works.json) or excerpts in [data/linkedin-posts.json](data/linkedin-posts.json). Run `python scripts/profile_catalog.py` to refresh the homepages, public catalogs and LinkedIn archives in both languages. Commit the source changes together with the refreshed pages. The full build renders the same sections.

Keep each public work’s OpenAlex ID, type, title, journal, year, date and DOI when available. Use the Scholar citation key for matching works and for additional records without an OpenAlex ID. Confirm authorship before adding a new record. The website links directly to the DOI or the public work record. Dashboard access and private information stay separate.

To regenerate the CV downloads and sharing cards after changing roles or contact details, run `python3 scripts/render_profile_print.py` with the Linux dependencies in the script header and review both pages in each language.

## Add a LinkedIn post

The homepage shows up to three curated URLs from the featured list. The full searchable archive lives at /linkedin.html and /ar/linkedin.html, linked from Ideas. Check that the post is public, that the author is Adeeb Noor and that the link opens the post itself. Use only the author's own words when a post quotes someone else. Times in the archive use the Riyadh calendar date.

**From GitHub.** On the post, open … → **Copy link to post**. Then open a [LinkedIn post](https://github.com/adeebnoor/adeebnoor.github.io/issues/new?template=linkedin-post.yml) issue and paste one link per line. The workflow reads the public post, stores it in `data/linkedin-posts.json`, rebuilds both homepages and pushes to `main`. A country link such as `ae.linkedin.com` is accepted. If LinkedIn does not return the text, paste the text and an optional `YYYY-MM-DD` date in that same issue.

**By editing the file.** Put a new object at the start of `posts` (newest first):

```json
{
  "url": "https://www.linkedin.com/feed/update/urn:li:share:...",
  "date": "2026-10-24",
  "lang": "en",
  "text": "The opening of the post. The card shows about the first 240 characters."
}
```

`lang` is `en` or `ar`. Arabic text is rendered right to left. Then run `python scripts/build_site.py` and commit `data/linkedin-posts.json` plus both generated archives and the homepages when changed.

To publish a new post to LinkedIn and the site together, use the [Publish to LinkedIn](https://github.com/adeebnoor/adeebnoor.github.io/issues/new?template=linkedin-publish.yml) issue form. More detail: [docs/linkedin-feed.md](docs/linkedin-feed.md).
