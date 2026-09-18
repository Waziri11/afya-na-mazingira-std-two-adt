# Afya na Mazingira - reader bundle

This directory is the self-contained web reader for Afya na Mazingira, Darasa la Pili. The source and interface languages are `sw` and `sw-TZ`. Keep the book content in Swahili.

## Reading order and content identity

The book contains 55 reader pages:

- Page 1: front cover, `index.html`, section `pg000_sec001`, image `cover.png`.
- Page 2: original title page, `pg001_sec001.html`, section `pg001_sec001`.
- Pages 3-54: the remaining original sections, through `pg040_sec001.html`.
- Page 55: back cover, `pg041_sec001.html`, image `images/pg041_im001.png`.

`content/pages.json` defines reading order. Each HTML file's `title-id` matches its manifest `section_id`, and `page-section-id` is its one-based position in that manifest. `page_number` is a printed page number and is independent of reader position.

Keep existing source section IDs and text IDs stable. They connect text, audio, images, activities, and saved reader state. The original source pages sometimes have multiple sections; filenames therefore do not equal reader positions.

`content/toc.json` defines chapter headings and links. Its section IDs and URLs must agree with `pages.json`.

## Media and localization

Each `content/i18n/{language}/` directory contains:

- `texts.json`: localized text keyed by stable `data-id` values.
- `audios.json`: text/image IDs mapped to files in `audio/`.
- `videos.json`: `video-N` keys mapped to files in `video/`, where N is reader position.
- `images.json`: optional localized image mappings.
- `glossary.json`: glossary entries and word variants.
- `timecode/timecode_output.json`: word timing data used by narration.

An HTML `data-id` connects to the corresponding text, audio, and timecode entries. Image descriptions use the image's `data-id` and localized alt text. If editing narrated text, update the fallback HTML, both languages' text manifests, and the corresponding audio; refresh affected timecodes as appropriate.

The outer covers have sign-language videos and spoken image descriptions in both language directories:

- Front: `sl_pg000_sec001.mp4` and `pg000_im001.mp3`.
- Back: `sl_pg041_sec001.mp4` and `pg041_im001.mp3`.

The supplied source files remain outside this repository in `../AFYA NA MAZINGIRA - Compressed/` and `../COVER AFYA SWAHILI SB_NOT FOR SALE.pdf`. Cover artwork was split at the PDF trim-box midpoint. `cover.png` is both the reader's front-cover image and the book thumbnail; do not duplicate it under `images/`.

Retain active video filenames, including the existing `sw/video/page_27.mp4` mapping. Do not infer media associations from filename numbers; follow `videos.json`. `content/video-import-metadata.json` retains import provenance.

## Responsive toolbar

The toolbar implementation comes from `../../WRITING STD 1 PB/Writing-Pupil-s-Book-Standard-1-adt`:

- `assets/base.bundle.local.js`: the reference runtime's executable code, with its embedded debugging source map omitted for deployment.
- `assets/reader-ui.css`: the reference compiled UI stylesheet.
- `assets/mobile-sheet-drag.js` and `.css`: bottom-drawer drag behavior; the handle label is localized into Swahili.
- `assets/reader-layout.css`: space beneath mobile dock and narration controls.

Load `reader-ui.css` after the book's original `content/tailwind_output.css`. Keep both files: the original stylesheet supplies book-specific utilities. Mobile drawers apply below 768px; desktop uses the full toolbar and popovers. All pages load these assets.

`assets/fonts.css` preserves the book typography and the Atkinson Hyperlegible toolbar font. `assets/sign-language-video.js` / `.css` handle the floating video, and `assets/media-playback-independence.js` preserves independent narration and sign-language playback.

Do not hand-edit vendored libraries, fonts, or compiled styles. Prefer synchronizing the shared runtime and its matching styles from the reference when changing the toolbar. Do not reintroduce the obsolete `base.bundle.min.js`, external source map, or legacy navigation fragment.

## Offline resources and release checks

`assets/offline-preloader.js` embeds the current HTML and localization resources. It must load synchronously before `base.bundle.local.js` on every page. Never update its embedded data manually.

After changing pages or localization files:

```powershell
python scripts/rebuild_offline_preloader.py
python scripts/verify_book.py
```

With a local server running, also verify the served pages:

```powershell
python scripts/verify_book.py --url http://127.0.0.1:5500/
```

The verifier checks reading order, page identity, local file references, media mappings, responsive assets, offline-resource freshness, deployment file reachability, and existing manifest entries. It does not create a package or publish anything.

Increment `assets/config.json`'s `bundleVersion` and the runtime/preloader query strings in every page for a release. The current release is 24. Rebuild the offline resources after changing these values.

For toolbar changes, check phone widths (320px and 390px), the 768px breakpoint, and desktop. Check drawers, drag/keyboard dismissal, page navigation, narration, and sign-language playback. Preserve source content and active media during cleanup.

## Deployment and maintenance

`.github/workflows/pages.yml` validates the book before preparing the static website. It excludes repository metadata, maintenance scripts, temporary files, source maps, import metadata, and the existing LMS manifest from the published site. It runs only when triggered; local preparation does not publish.

`imsmanifest.xml` and `assets/scorm.js` are existing LMS integration files. Do not generate ZIP or SCORM packages unless requested. Keep references in the existing manifest valid when retiring files.

The scripts for editorial corrections, narration generation, and Swahili speech normalization are maintenance source files. Retain them in Git, but exclude them from deployment.

Keep generated `_site`, temporary folders, and Python caches out of Git. Before committing a release, run the verifier and `git diff --check`, inspect the staged changes, and follow the user's publishing instructions. A local commit can be reverted if navigation, content, or media checks regress.
