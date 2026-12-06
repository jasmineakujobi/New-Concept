# Master prompts

Paste one of these into a new Claude Code session (claude.ai/code) on this repo. Fill in the [brackets].

---

## Prompt A: edit a new Reel (use this every time)

```
Edit a new Reel with my jfa-reel-template (repo jasmineakujobi/jfa-reel-template). Follow MASTER_PROMPT.md, "Runbook".

Clip: [Google Drive link, or "the newest file in JFA Reels / 1 Raw Footage"]
Topic / goal: [e.g. asking for a raise before year-end; goal: Nurture]
Content Studio idea: [title of the approved idea, if there is one]
CTA: [e.g. Save this for your pay conversation / Comment RAISE / Link in bio]
Preset: [jfa-brand | story-cards | editorial-type | pep-talk | reference-green | another preset name]
Anything off-limits: [names, numbers, places to avoid]

Show me the storyboard before you render. Then send me final.mp4, the contact sheet, and the Instagram caption.
```

## Prompt B: change an edit

```
On jobs/[name] in my jfa-reel-template: [the change, in plain words]
  e.g. "make the hook say 'STOP WAITING TO ASK'", "swap to the reference-green look",
       "drop the notifications card", "cut the part where I say 'um, let me restart'",
       "captions a bit bigger", "end the CTA on 'comment RAISE'".
Edit plan.json (or the preset), re-run ./reel.sh, and send me the new final.mp4.
If the change should apply to every future video, put it in the preset or this file, not just this job.
```

## Prompt C: learn a new style from someone else's video

```
Here's a video whose editing I like: [Instagram / TikTok / YouTube link]
Use tools/analyze_reference.sh to study it with yt-dlp. List every editing technique it uses (pacing, cuts,
zooms, captions, titles, B-roll/insets, UI cards, colour, sound) and which ones fit my brand.
Then make a new preset presets/[name].json (and any new graphic types it needs in build_overlay.py),
test it on examples/ask-for-more-money, and show me a side-by-side with jfa-brand.
Keep my non-negotiables and put it ON BRAND (match my feed: sage #B4C3A8 / cream #F7F1E6 / deep green #1F3A2E,
Cormorant upright + italic, Montserrat spaced-caps eyebrows, JA monogram, @JUSTFLOURISHANYWAY, gold only on the one emphasis word).
Take the reference's TECHNIQUES, not its colours, fonts or branding.
```

---

## Runbook (for Claude)

1. **Setup:** `./setup.sh`. If the network blocks a host, ask for it to be allowed. Don't work around it.
2. **Fetch:**
   - From a link: `tools/fetch_drive.sh <link> jobs/<yyyy-mm-dd_slug>/source.mov`.
   - From the folder: find new files in Drive folder `JFA Reels / 1 Raw Footage` (its share link is in the private weekly task, or ask Jasmine) with the Google Drive connector's metadata search. Download them with `tools/fetch_drive.sh` (the folder is link-shared). Never base64-download video through the connector.
3. **Transcribe:** `./reel.sh jobs/<job>` (it stops after the transcript). Read `transcript.json`. Fix misheard words through `fixes`, and cut retakes through `edit.remove` (source seconds).
4. **Storyboard:** write `plan.json`, and a short `STORYBOARD.md` table (time · line · picture · graphics).
   - **Hook (0–3s):** a caps line, a `big` line with the one `*emphasis*` word, and a script/serif sub-line taken from her own later words.
   - **Section headers:** for each beat of the story (Stakes → Turn → Truth).
   - **One "receipt" UI card:** reminder or notifications, built from what she literally says.
   - **One big callout:** for the most concrete number or date she says.
   - **One `notes` inset:** for the takeaway or action step.
   - **CTA:** at the end, in her words.
   - **Emphasis zooms:** 2–3 of them, on the most emotional lines.
   - Keep a graphics-free breather for faith or personal lines.
   - Rules (from her Brand brain in JFA Content Studio):
     - Never invent facts, numbers or story details.
     - Never name her employer.
     - Mark any on-screen line you invented as [NEW] in STORYBOARD.md.
     - Use one CTA only.
5. **Show her the storyboard** (unless running unattended). Then run `./reel.sh jobs/<job>` (about 8 minutes).
6. **Check:**
   - Look at `contact_sheet.jpg` and 3–4 full-size frames.
   - Captions must not cover her face and must read clearly on light clothes.
   - The loudness line must read I: -14.0 LUFS.
7. **Caption:** Instagram caption in her voice.
   - Open with the hook line, then short lines.
   - Land on one screenshot-able truth line, then the single CTA.
   - Add 3–6 hashtags (always include #justflourishanyway).
   - Give a 1-line version too.
8. **Deliver:**
   - Send `final.mp4`, `contact_sheet.jpg` and the caption. Videos are too big for Drive uploads from Claude (10 MB limit), so they go to her in the Claude app.
   - Save the caption as a Google Doc named `<job> caption` in `JFA Reels / 2 Ready to Post`.
9. **Remember:** if she gives feedback that should stick, update the preset, `MASTER_PROMPT.md` or the Brand brain. Commit and push.
