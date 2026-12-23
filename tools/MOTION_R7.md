# Motion catalog revision 7

Adds 300 original rendered template variants across 14 visual engines and 22 thematic collections. The catalog contains 400 entries: 16 Free and 384 Pro. All six featured banners still point to Pro templates. Nothing has been published or pushed.

## Delivery and validation

- 130 new reels, 90 stories, 60 carousels, 20 collages, covering all 16 requested categories.
- 300 H.264 previews: 480×854, 24 fps, exactly 72 frames / 3 seconds, yuv420p, no audio, CRF 27, faststart. Eight render workers; one encoder thread each, bounded VBV.
- 300 JPEG posters: 480×854, quality 80.
- Manifest: 342,776 bytes, compact UTF-8 JSON.
- New media: 55.53 MB; complete v3: 94.56 MB (decimal filesystem payload). This is below the requested approximate storage budget; minimal layouts compress naturally and are not padded. Video mean is 141.18 KB, median 138.76 KB, range 42.17–224.40 KB; 137/300 fall within the approximate 140–220 KB range.
- All 400 MP4s fully decoded with ffmpeg and all 400 JPEGs fully decoded with Pillow. All new encoding properties and unique media hashes checked.
- All 300 previews pass temporal variation and loop-seam checks. Maximum decoded seam mean absolute error: 2.05/255. Final six frames blend into the exact opening render; source footage uses a cosine forward/reverse cycle.
- All manifest text fields pass prohibited-name checks. Accurate Vision OCR scanned all 300 new posters with zero flagged strings. OCR is evidence for posters, not an exhaustive text-recognition audit of every encoded video frame.
- Visually inspected the 96-template contact sheet plus a six-timepoint sequence for all 14 engines. Final aesthetic acceptance remains with the Lead.

## Existing content and schema repairs

All 100 original IDs, titles, media references, monetization values, and all 200 original media files are retained. Original media bytes match baseline commit `80fe380` exactly. LUTs, audio tracks, featured banners, and assetBaseURL are unchanged.

Two explicit compatibility repairs were necessary to satisfy the requested schema:

1. Add `bubbleText: null` and `curvedText: null` where absent (94 each; existing non-null values retained).
2. Map the 16 legacy `tornPaperScrapbook` composition values to allowed `polaroidPopIn`. All other existing values are unchanged. This alters their native composition selection while preserving the existing rendered previews.

Four pre-existing entries have a 0.05-second rounding discrepancy between duration and summed slotDurations; they remain unchanged. Every new entry sums exactly to 3 seconds.

The named artistic engines are offline preview renderers, recorded in `motion-r7-recipes.json`. Manifest compositionStyle deliberately uses only the requested existing enums. This catalog-only change does not install 14 new native editing engines in the iOS app; native user-media rendering follows the supported composition mapping. In-app runtime equivalence has not been tested here.

## Reproduction

Requires Python 3.9+, ffmpeg/ffprobe, and the licensed local source clips/fonts supplied for this task. Install `requirements-motion-r7.txt` in a virtual environment. Defaults point to the supplied local locations; override `PICLAB_CLIPS` and `PICLAB_FONTS` as needed.

```sh
python tools/render_motion_r7.py --workers 8 --sheet /absolute/path/v3_300_new_contact_sheet.jpg
python tools/validate_motion_r7.py
python tools/check_motion_r7.py
swift tools/check_motion_r7_text.swift "$PWD"
```

Frame caches are outside the repository in the system temporary directory. Clip decoding and validation commands have stdin set to DEVNULL and `-nostdin`; raw-frame encoding explicitly consumes a dedicated pipe, never the terminal. Source provenance is in `licenses/motion-r7-footage-sources.json`; existing font OFL notices remain in `licenses/`.

The requested 12×8 contact sheet is outside the publishing tree:
`/Users/khoabao/.gemini/antigravity/brain/fa2bdfb3-445f-492b-bc70-7dfe1aca1b04/v3_300_new_contact_sheet.jpg`.

Machine-readable results: `motion-r7-validation.json`, `motion-r7-temporal-validation.json`, and `motion-r7-ocr.txt`.
