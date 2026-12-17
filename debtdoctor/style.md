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
- End card (about 60.4 s to 69.6 s, about 9 s): navy night-sky gradient, city skyline silhouette at the bottom.
  Logo animates in centre, then moves up with "BILL BYMEL / Host, New episodes weekly".
  Headline in condensed bold caps (Anton/Bebas-like): "DISTRESSED DEBT? GET THE" white + "PRESCRIPTION." gold.
  A red heartbeat line sweeps under it, then two outlined CTA pills: "WATCH ON YOUTUBE @billbymeldebtdoctor" and
  "LISTEN ON APPLE & SPOTIFY THE DEBT DOCTOR PODCAST", then "Distressed real estate and specialty finance, every week. Link in bio."

## Edit rhythm
- Hard cuts only (scene detect at 7.3, 10.0, 12.4, 15.8, 26.8, 28.8, 31.1, 36.8, 51.3, 60.4 s) plus speaker swaps.
- Full-frame cutaways, about 2-4 s each, purely illustrative stock/film: bank counter queue (about 8-10 s),
  woman with a loan document (about 12-14 s, "private lenders... can kick the can"), a Wolf of Wall Street phone clip
  (about 30-36 s, "Wall Street... capital"). Voice continues, captions stay.
  Note: the film clip is third-party copyright; use licensed stock for our own cuts.

## Not yet done (be honest)
- No transcript (faster-whisper missing in the container: `pip install faster-whisper` first).
- Music/SFX presence and level not checked.
- Fonts not identified exactly; pick the closest free match and confirm with the client.
- Only one source video (Drive folder has just "1. How Loans Actually Blow Up.mp4", same size as the sample, so likely the
  same file; the "sample" may already be the finished edit and the raw may not be in the folder yet).
