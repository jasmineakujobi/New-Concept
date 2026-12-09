# JFA Reel Template

Turns one raw talking-head clip into a finished, captioned, motion-graphic Reel in one command.
It was built from "Before You Ask For More Money" (Dec 2026) and reproduces that edit frame-for-frame.

**Tools:** yt-dlp (downloads reference videos) · FFmpeg (cuts, reframe, punch-ins, grade, audio) · Hyperframes (all on-screen graphics, rendered as a transparent layer) · faster-whisper (word-level captions).

## How one video gets made

```
source.mov ──► transcribe ──► plan.json (the storyboard) ──► cut list ──► edit ──► graphics ──► final.mp4
                (words + times)  (Claude writes it, you approve)   (silences)   (FFmpeg)  (Hyperframes)  (-14 LUFS)
```

1. Put the clip in `jobs/<name>/source.mov`.
2. Run `./reel.sh jobs/<name>`. With no plan yet, it transcribes and stops.
3. Claude writes `jobs/<name>/plan.json` from the transcript: the storyboard, written as data (see below).
4. Run `./reel.sh jobs/<name>` again. Out come `final.mp4` and `contact_sheet.jpg`.

The edit is automatic:

- **Cuts:** every pause over 0.28s is removed, and the video starts on your first word.
- **Reframe:** baked-in black bars are detected and cropped. The face is found automatically and the picture is reframed to a tight 9:16.
- **Punch-ins:** the framing alternates 100% ↔ 110% on each cut, with 120% on the emphasis lines the plan names.
- **Finish:** a colour grade, voice clean-up (high-pass, de-noise, compressor) and loudness set to -14 LUFS / -1 dBTP.

## plan.json: the storyboard, as data

Every graphic is anchored to **words you say**, never to seconds, so a re-edit never breaks timing.
`from` is when that phrase starts. `to` is when that phrase starts, or `{"phrase": "...", "edge": "end"}` for when it ends.

| type | what it is | fields |
|---|---|---|
| `hook` | top title stack for the opening | `lines: [{text, style: caps\|big\|script\|serif}]`, `to`. Wrap the one *emphasis* word in `*stars*` (gold in jfa-brand) |
| `header` | numbered section title | `text, from, to` |
| `reminder` | phone reminder card, rows tick in | `title, rows: [{text, at, tag}], from, to` |
| `notifications` | stacked phone notifications | `items: [{app, title, sub, at}], from, to` |
| `callout` | big number/date moment | `top, big, from, to` |
| `notes` | framed notes-card inset, prompts type on | `title1, title2, prompts: [{text, from, to}], from, to` |
| `cta` | closing call to action | `lines: [small, big], from` |
| `slate` | full-screen textured paper title card; words appear as spoken | `lines` (start a line with `~` for italic), `eyebrow`, `from, to, hold` |
| `path` | paper card with a dotted line drawing from one label to another | `labels: [top, bottom], at2` (when the 2nd label appears), `eyebrow, from, to, hold` |
| `labels` | paper card, numbered tiles pop in as each is said (collage) | `items: [{text, at}], eyebrow, from, to, hold` |
| `type` | editorial kinetic type over the speaker; each word lands as spoken | `lines: [{text, style: small|serif|huge|script|caps}], from, to, hold` |
| `lockup` | small persistent series brand bug | `lines: [top, bottom], from, to` |

A `fixes` entry mapped to `""` drops a misheard word, and words inside `edit.remove` never show as captions.
Plus `edit.emphasis` (lines that get the 120% punch-in), `edit.remove` (source seconds to cut, for retakes), `fixes` (caption spelling fixes, e.g. `{"change": "changed"}`) and `preset`.
See `examples/ask-for-more-money/plan.json`.

## Presets (the look)

- `presets/jfa-brand.json` (**default**): deep-green panels, cream Montserrat caps, Cormorant Garamond italic, gold only on the one emphasis word, sage active-word captions just under the chin.
- `presets/reference-green.json`: the money-green look of the first Reel.
- `presets/story-cards.json`: editorial, in your feed's style. A deep-green hook box, sage paper title cards (JA monogram, eyebrow, @handle), dotted-line and tile cards, and white sentence-case captions. Example: `examples/pivot-q1`.
- `presets/editorial-type.json`: elegant cream kinetic type across the chest (Cormorant + Allura script), small serif captions between moments, and a soft muted grade. Example: `examples/pivot-q1-editorial`.
- `presets/title-minimal.json`: a two-tier title at the top for the opening seconds (heavy sans caps over light serif caps), then only tiny lowercase 2-3 word captions, with framing changes about every 2 s (`max_shot`). Examples: `examples/split-part1` and `examples/split-part2` (one recording split into two Reels with `edit.remove`).
- `presets/proof-points.json`: a 3-tier hook (bold caps / huge gold word / Allura line), numbered sage section headers held at the top over each point, white NOTES cards that pop in row by row as the list is spoken, cream captions low-centre, near-static framing, a small follow CTA at the top at the end. Example: `examples/split-part1-proof-points`.
- Any plan can set `edit.max_shot` (seconds) to cut long takes into shorter shots at word gaps.
- `presets/pep-talk.json`: one word at a time in butter-yellow at the top, a moody vignette, near-static framing, and a series lockup.
- A new look = a new preset file. See `MASTER_PROMPT.md` → Prompt C.

## Files

- `reel.sh`: the whole pipeline. `./reel.sh <job> [preset]`
- `pipeline/`: transcribe, make_edl (silences, black bars, face), build_edit (FFmpeg), build_overlay (Hyperframes)
- `overlay/`: the Hyperframes project shell (fonts and GSAP bundled, no network needed)
- `tools/analyze_reference.sh <url> <dir>`: studies someone else's video for a new style
- `tools/fetch_drive.sh <id> <out>`: downloads a link-shared Drive file
- `setup.sh`: installs Python and Node dependencies (FFmpeg and Chrome are expected)
- `MASTER_PROMPT.md`: the prompts to paste into Claude. `SYSTEM.md`: the weekly rhythm.
