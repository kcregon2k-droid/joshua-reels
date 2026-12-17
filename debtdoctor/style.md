# Debt Doctor sample: style spec (studied from "The Debt Doctor Reel Sample.mp4")

Measured with ffprobe/ffmpeg on the downloaded file (kept out of git in raw/debtdoctor/).

## Technical
- H.264 1440x2560, 30 fps, 69.64 s, AAC 44.1 kHz stereo, ~15 Mbps (131.5 MB). Native is 1440x2560, not 1080x1920.
- Audio: -28.6 LUFS integrated, true peak -8.3 dBFS, LRA 9.4 LU. Very quiet vs the -14 LUFS target. The sample is not
  loudness-mastered, so master ours to -14 LUFS / TP <= -1 dB. Music not yet verified by ear/spectrum (open item).

## Layout: stacked two-person split screen
- Frame is split at about y = 47% (seam around y 1200/2560, thin white gap). Each half is a 9:8-ish crop of one speaker.
- The ACTIVE speaker sits in the TOP half, the listener in the BOTTOM half. They swap when the speaker changes.
  - Bill Bymel (host): bald, dark polo, beach painting behind, boom mic at right.
  - Guest: white beard, glasses, brick/shelf wall behind, mic at lower right.
- Both halves are punched in; the guest half is sometimes pushed in harder (face fills the panel) for emphasis.

## Captions
- Bold geometric sans (Montserrat/Inter-Tight-like), ~64 px on a 720 px-wide frame (about 128 px native), tight tracking,
  soft drop shadow, 2-3 words per caption, one line, centred.
- Colour by speaker: WHITE = Bill, GOLD (about #E8B83D) = guest. Colour-coding the speaker is the signature.
- Position: at the seam, at the foot of the top (active) panel, y about 44% of frame height. Over the speaker's chest, under the chin.
  When a full-frame cutaway is on screen, captions drop lower (about y 71%) in white.
- Reaction words ("Yes", "100%") appear in thin white at the lower half where the listener reacts.

## Hook title (first ~6 s)
- White rounded pill, black bold sans, one line "How Loans Actually Blow Up", at the seam just above the first caption. Gone after about 6 s.

## Branding
- Top-left logo for the whole video: gold "DEBT DOCTOR" condensed type with a red heartbeat line; about 20% frame width,
  starts about 8% from the left edge at y about 8%. Sits on the active speaker's top-left corner, clear of the face.
- End card (about 64.9 s to 69.6 s, about 4.7 s; measured from frame colour, it starts right after the last word at 64.9 s): navy night-sky gradient, city skyline silhouette at the bottom.
  Logo animates in centre, then moves up with "BILL BYMEL / Host, New episodes weekly".
  Headline in condensed bold caps (Anton/Bebas-like): "DISTRESSED DEBT? GET THE" white + "PRESCRIPTION." gold.
  A red heartbeat line sweeps under it, then two outlined CTA pills: "WATCH ON YOUTUBE @billbymeldebtdoctor" and
  "LISTEN ON APPLE & SPOTIFY THE DEBT DOCTOR PODCAST", then "Distressed real estate and specialty finance, every week. Link in bio."

## Edit rhythm
- Hard cuts only (scene detect at 7.3, 10.0, 12.4, 15.8, 26.8, 28.8, 31.1, 36.8, 51.3, 60.4 s; end card at 64.9 s) plus speaker swaps.
- Full-frame cutaways, about 2-4 s each, purely illustrative stock/film: bank counter queue (about 8-10 s),
  woman with a loan document (about 12-14 s, "private lenders... can kick the can"), a Wolf of Wall Street phone clip
  (about 30-36 s, "Wall Street... capital"). Voice continues, captions stay.
  Note: the film clip is third-party copyright; use licensed stock for our own cuts.

## Transcript and audio (faster-whisper medium, 242 words, `sample_words.json`, script `transcribe.py`)
- Dialogue, both speakers, no pauses cut out: banks vs private lenders; "kick the can down the road"; Bill's credit/street-level
  view vs the investment bankers who raise capital; "a disconnect ... I wish we were able to work better together". Speech runs 0.0 to 64.92 s.
- Speech is continuous with a short caption per 2-3 words. No scripted voice-over.
- NO music bed: the noise floor drops below -45 dB at every pause, with only 5 silences >= 0.25 s (all in the end card).
  Level of speech is -28 to -38 dB RMS (unmastered, uneven between the two speakers).
- End card audio: faint blips about -54 to -57 dB between 65.2 and 69.6 s (soft UI/whoosh-type SFX, near silent), no music.
- Takeaway for our builds: the client sample uses no music, so ask Bill whether music is wanted; if yes keep it under the
  house rule (about 27 dB under speech). Level both speakers evenly, then master to -14 LUFS.

## Still open
- Fonts not identified exactly; pick the closest free match and confirm with the client.
- Drive folder has one file, same size as the sample, so the sample may be the finished edit; ask the client for raw footage.
