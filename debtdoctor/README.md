# Debt Doctor Podcast reels (Bill Bymel)

Separate client from Joshua Da Costa. Do NOT apply Joshua's brand rules (BlackHealthMaxxing, dark-skin emoji,
Tinos/Nunito styling, hip-hop music taste). Reuse only the technical pipeline in `template/`.

## Sources (Google Drive)
- Client folder "Bill Bymel · Debt Doctor Podcast": id `1VeBtYKMWRo8Ajwer9notQ9HM64daFRIh`
  - `1. How Loans Actually Blow Up.mp4` (id `16UBP4iTQ_VB9Bz2CyB4b0PWJISoDmDzV`, 131,530,894 bytes)
- Style reference: "The Debt Doctor Reel Sample.mp4" (id `1GQX8EG644yYXZF0AGqw4M48F_3PdG5Wb`, 131,530,894 bytes,
  same byte size as video 1, so likely the same file; confirm by hashing after download).
- The connector can only read ~10 MB inline; large files must be fetched another way (see Open items).

## Working layout (heavy media stays out of git)
`/home/user/joshua-reels/{raw,work}/debtdoctor/`, scripts in `debtdoctor/videoN/`.

## House rules carried over (technical, client-neutral)
Word-synced captions (faster-whisper medium), plain cuts with 20 ms audio crossfade, no end fade,
overlays >= 20 px from the face on final frames, music well under the voice, -14 LUFS / TP <= -1 dB.
Brand, fonts, palette, music taste and emoji style: TO BE DERIVED from the sample reel, then confirmed with the client.

## Workflow
1. Study the sample: DONE, see `style.md`.
2. 360p proxy per video, review, then HD master, then covers.
3. One child session per video. THIS session is the Debt Doctor **director**: it holds the style spec, the
   pipeline (`.claude/skills/debt-doctor-reel/SKILL.md`) and the cutout choices, and spawns and reviews the children.
   Episode 2 ("How a Hard Money Lender Underwrites Your Flip", Drive id `1hAUu87h98niPxQx-HaUn0IX5Q4Q7kF_9`):
   the client picked cutouts **A** ("Time is the real cost") and **E** ("The deal I killed at 220K") from `video2/cutouts.json`.

## Open items
- Download works via `https://drive.usercontent.google.com/download?id=<id>&export=download&confirm=t` (connector is capped at 10 MB).
- Confirm brand spelling, fonts and colours with the client.
