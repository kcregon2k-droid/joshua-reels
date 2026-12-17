# Clip F status: "Price It Right Day One" (source 1130.8-1189.75, v2_raw.mp4, 24 fps)

## Edit — 40.7 s main + end card
Kept (10 segments, every edge on a frame inside digital silence or a word-boundary dip, every join under a layout change):
1131.500-1138.625 | 1139.333-1142.125 | 1143.875-1149.333 | 1150.042-1151.333 | 1152.125-1155.958 | 1156.292-1159.917 |
1160.250-1162.083 | 1167.625-1172.542 | 1173.750-1175.167 | 1175.500-1180.292 | 1180.750-1184.083.
Arc: guest hook ("When you're playing catch-up and price reductions, people start to think something's wrong… you're just not
going to get there") -> Bill: "We've been guilty of that ourselves in our own portfolio. I've actually had real estate brokers
argue with me when I wanted to list the property lower. And I was right. I ended up selling the property lower than what we would
have originally, because we listed at $100K too high to begin with. And what was this broker out to prove?" -> guest: "I'm not
saying they all do this… there are some. And we still have that experience today. I do a lot of commercial stuff that we'll buy
for our own portfolio. Take the market, like, no, I think it's here. I think this is the cap rate. Like, dude, they don't count
if they don't sell, my friend. What is the point?"
Removed: "I think where you price it right…" lead-in (kept as the pill idea), "Now, when you," stutter, Bill's "Listen, we've been,"
false start, "I'm constantly, I've had to,", the "and" blip after "lower", "I ended up," repeat, a 0.45 s pause, a breath + 0.3 s
pause before "And what was", "you know, um, I've been a broker for 20-some-odd years, and, and" (text ambiguous), "And by the
listing, yeah", one "we'll", 0.5 s pause after "like,". Ends on the guest's punchline (Bill's quiet "That's right" left out).
The engine keeps segments in source order (word filter uses first/last segment), so no reordering.

## Speakers (mouth motion on gallery frames + pitch)
Guest (right tile, plaid shirt): 1125-1138.4 and 1163 onward. Bill (left, black shirt): 1138.7-1162.3 (incl. solo view
1159.750-1161.833, frames 27834-27883). Bill sits ~4 dB under the guest here: gain_spans +4 dB.

## Words / sync
large-v3 + isolated window passes to settle text; each kept segment force-aligned on its own (F_segwords.py) so nothing drifts
across a cut. Audit (F_audit.py): CTC vs hard onsets after silence within 0-60 ms; Whisper runs 0.15-0.4 s early (not used for
timing). Hand fixes from the envelope: "I've" 1143.92, "argue" 1146.02, "I" 1173.77, "like" 1177.87; "Like," before the cut
uncaptioned (filler). Tokens "cap rate." and "no I think" keep captions >= 0.2 s under the 15-character limit.
"Take the market" (not "take it to market"): best CTC score and both large-v3 passes.

## B-roll (men only, 1080p; all 5 licence pages: copyrightNotice "Free")
m30010 two men reviewing a document ("something's wrong") | m4605 two men in suits arguing ("brokers argue with me") |
m42649 bearded man pointing at an income statement, cx 0.5 ss 3.0 ("listed at $100K too high"; director: m42650's slim braceleted wrist read as female) | m4832 man in suit facing a
commercial block ("commercial stuff… our own portfolio") | m30008 handshake silhouette against bright sky ("they don't sell").
Rejected: m4805 (smiling man on "something's wrong"), m4634 (melodramatic to-camera acting), m42650 centre crop (shows "Lorem
ipsum"), m30016 (face under the logo at any crop), m30013 (handshake pumping reads as hard cuts), m39852/39854 (dark).
Full on Bill at 1139-1142 fails logo clearance (lean): split there. Split crops: top_dx 0.12, face_frac 0.32.

## Proxy (17 Dec) — deliver/debtdoctor/DebtDoctor_F_proxy_360p.mp4, engine frozen a064213 (= A 66b86ee)
A.json keys: trans_style mixed, cap_pull 0.15, end_fade 0.04, sfx map (assets from claude/debtdoctor-ep2-A e648b24).
CTA: make_cta.py -> work/debtdoctor/cta/F_cta.mov. Join starts tightened to <= 1 frame before the voice (1150.083, 1156.333, 1180.833).
QC: 0 warnings; sync after pauses -3..+8 ms (100%); coverage 100%; no caption < 0.2 s; 0 unexpected; 0 flash; -14.2 LUFS,
TP -2.2 dBTP; A/V 5 ms; reference face clearance PASS (cap >= 170? worst cap 170 px, pill 124, logo 21). 45.17 s incl. CTA.
PENDING: music bed. The series track (two-wheels-good-endelos-main-version-41481-03-04.mp3) is not in git/Drive and pixabay.com is
blocked here: once attached -> raw/debtdoctor/music/two_wheels_good.mp3, music_bed.py ... 45.167, add A's music block, re-render.

Round 2 (director review): m42650 -> m42649 (Free); hook until 3.85 so the pill (0.4 s blur) is gone before the 4.25 s B-roll cut. QC unchanged (0 warnings, sync -3..+8 ms 100%, coverage 100%, 0 unexpected/flash, -14.2 LUFS / TP -2.2, A/V 5 ms, clearance PASS cap 170 / pill 124 / logo 21).

Round 3 (user review of the proxy):
- 0:01 "catch-up and" -> "at" (user's ear; medium heard "and", large-v3 "at"). 0:33 "Take" -> "take".
- 0:33 "whether": kept "like" (CTC like -1.2 vs whether -5.4; both large-v3 passes and medium hear "like"); told the user.
- 0:03 split captions lifted 28 px (cap_top split 771) so descenders + shadow stay inside the speaker's panel, above the seam.
- 0:15/0:16/0:20/0:44: no SFX ("sfx": {}), CTA re-muxed silent (work/debtdoctor/cta/F_cta_silent.mov).
- 0:44 "point?" and "prove?" keep their "?" via word_fixes "point?\u200b" (zero-width space survives the engine's
  punctuation strip and draws nothing; ink identical).
- 0:33 m4832 -> m4170 (commercial office towers, ss 1.0); 0:37 m30008 -> m2065 (aerial of office/apartment blocks, ss 2.0).
  Rejected m41185 (tablet listings: cut together from quick shots, strobes).
- 0:41 CTA backdrop: navy gradient from the sample's colours + its skyline strip (debtdoctor/assets/cta_bg_navy.png) via
  render_cta.py, instead of the blurred last frame.
- m4605 ss 0.3 (hand pose read as a face beside the caption at ss 0.5 after the caption lift).
QC: 0 warnings; sync -3..+8 ms (100%); coverage 100%; no caption < 0.2 s; 0 unexpected; 0 flash; -14.1 LUFS / TP -2.1;
A/V 5 ms; reference clearance PASS (cap 136, pill 93, logo 22). Licence pages for m4170 / m2065 pending (Mixkit 429).

Round 4 (user: premium liquid-glass CTA; small zooms on full shots and some B-roll; soft camera SFX on some transitions):
- CTA: debtdoctor/video2/F_cta_glass.html + F_cta_glass.py (new files; shared debtdoctor/cta untouched): navy light-mesh with
  drifting gold/blue/red orbs, frosted glass panel (backdrop blur, gradient rim, refraction highlight, specular sweep), glass
  chips (kicker, host, platforms), translucent gold glass button; silent; -> work/debtdoctor/cta/F_cta_glass.mov.
- Zooms: per-section "zoom": [z0, z1] (smoothstep). ENGINE PATCH PROPOSED in debtdoctor/video2/F_zoom.patch (not applied to the
  repo engine; the proxy was rendered on a064213 + that patch from a scratch copy). Full shots scale about the tracked face
  (QC sees the real crop), B-roll about the centre. Used: m4605 1.00->1.06, "And I was right" 1.00->1.06, "Because we"
  1.05->1.00, m42649 1.06->1.00, "out to prove?" 1.00->1.06, m4170 1.00->1.08, m2065 1.00->1.05; hook B-roll static.
  Measured on the render: 1.063 / 1.056 / 1.02 (ECC).
- Camera SFX: "Whoosh Light Short" (user's SFX kit) trimmed 0.9 s, HP 120 / LP 7k, faded -> debtdoctor/assets/sfx/cam_whoosh.wav,
  as sfx events (-10 dB, 0.18 s before the cut) on 4 B-roll entries: 9.92, 21.38, 30.79, 35.75 s. None at 0:15-0:20 / CTA.
QC: 0 warnings; sync -3..+8 ms (100%); coverage 100%; 0 unexpected; 0 flash; -14.1 LUFS / TP -2.2; A/V 5 ms;
reference clearance PASS (cap 136, pill 93, logo 16 at the tightest push-in).

Round 4b: merged director engine 0fb53fd (voice padding before loudnorm, exact -t length, sample-exact trims); zoom patch
re-based onto it (F_zoom.patch regenerated). Last segment end 1184.083 -> 1184.208: the source has the final "t" release of
"point" ~40 ms after the old cut (-36 dB burst); now kept, cut lands in silence (-79..-90 dB). Glass CTA kept (user's latest).
QC: frames 1087 = n_main 969 + n_end 118; A/V 1 ms; 0 warnings; sync -3..+8 ms (100%); coverage 100%; 0 unexpected; 0 flash;
-14.1 LUFS / TP -2.2; reference clearance PASS (cap 136, pill 93, logo 16).

Round 4c: merged director engine a3940e6 (0fb53fd + the [F] zoom patch + zoom >= 1.0 clamp); F_zoom.patch removed. Re-rendered
from the repo engine: decoded output md5-identical to the delivered proxy (ece2616). Frames 1087 = 969 + 118, A/V 1 ms, QC as above.
Round 4d: merged unified engine 2d99185 (A's zoom implementation); "zoom_anchor": "face" on the three zoomed full shots.
Render md5-identical (decoded) to the delivered proxy. Frames 1087 = 969 + 118, A/V 1 ms, QC unchanged, last word whole.

Round 5 (user review): Bill says "people start to think something's wrong" (his mic, ~9 dB under the guest; the louder
"something's wrong" after is the guest's echo) -> host override + gain 1134.0-1135.76, white reaction caption in his panel
(split_bot_face_y 0.33 on the hook split for chin clearance). Lowercase because/but/and; "whether" (user's ear, word_fix on
'like,'); tokens "take the market" / "it's here". 0:20 and 0:26 split<->full now soft (no prism), end_trans soft_end (no rainbow).
0:32 B-roll m4547 (men around a meeting table passing deal papers; Free). CTA: light sweeps removed.
SFX paced: whoosh.wav ("Whoosh 2 - Fast, Airy", -12) at 4.25 / 15.38 / 25.88 / 35.75; cam_click.wav (Old SLR click, -14) at 9.92 / 30.79.
Music: user track "beauty-and-the-beats-tatami" (raw/debtdoctor/music/beauty_and_the_beats.mp3, not in git) -> music_bed.py
--body-from 36 --outro-from 122 (84.7 BPM, bar-aligned splice into the real outro at 35.5 s) -> gain -18, duck ratio 6;
measured ~20 dB under the speaking level in pauses, ducked further under speech.
QC: frames 1087 = 969 + 118; A/V 1 ms; 0 warnings; sync -3..+8 ms (100%); coverage 100%; 0 unexpected; 0 flash; -14.2 LUFS /
TP -2.3; reference clearance PASS (cap 100, pill 98, logo 16).
Round 5b (director relaying A's round-10 client rule): whoosh gain -12 -> -20 (effective -40.6 LUFS, in line with A's whoosh_soft -40.4); click already softer (-47.5). First caption capitalised; CTA has no sweeps. QC unchanged (A/V 1 ms, TP -2.4).
Round 5c (A round 11 client rule, supersedes soft SFX): A's whoosh_regular.wav (-21, -0.24) at 4.25 / 15.38 / 25.88 and camera_click.wav (-15, -0.30) at 9.92 / 30.79 = 5 of 14 transitions, none into the end card. QC unchanged (A/V 1 ms, -14.2 LUFS / TP -2.4, clearance PASS).
Round 5d: user 'no need to have price reductions' at 0:02 = clear the caption in the pause (user chose). cap_hold 2.0: only 'price reductions' changes (ends 2.20 s instead of overlapping Bill's line to 4.25). Coverage 99% (one 0.38 s real pause). User: these SFX (whoosh_regular + camera_click, 5 of 14, none into the end card) are the series standard.

## HD + covers (user approved the proxy, 17 Dec)
- Camera SFX -> A's camera_shutter.wav (shutter only, -15, offset -0.065), per A round-12 client rule; whooshes unchanged.
- HD master deliver/debtdoctor/DebtDoctor_F_HD.mp4 (engine, --height 1920, crf 16). User asked for a "4K look":
  F_finish.sh = hqdn3d 1.0 / unsharp 7x7 1.3 / CAS 0.5 / contrast 1.05 sat 1.06 / temporal grain 2, x264 slow crf 17,
  maxrate 30M (first try at crf 14 + grain 3 was 68 Mbps, 385 MB: too heavy) -> DebtDoctor_F_HD_4Klook.mp4.
  The sharpening made Haar read the m30010 man's head 1 px into the logo margin at 4.38 s: m30010 cx 0.22 -> 0.18.
- Covers: user picked template A (two-line Anton headline, white/gold, bottom fade), "one guest one speaker", smiling and
  centred. Smile scan over the whole episode (Haar smile cascade per tile) -> Bill 1821.0 s (zoom 1.2), guest 691.25 s
  (zoom 1.1); F_cover_frame.py centres the face in the speaker's own tile and lifts it to y=600; F_covers.py --a-only renders
  the template; same finishing (no grain). 360p proxies sent; HD of the chosen one after approval.
- DELIVERED (17 Dec): DebtDoctor_F_HD_4Klook.mp4 (1087 frames = 969 + 118, A/V 1 ms, -14.2 LUFS / TP -2.4, sync 100%,
  clearance PASS logo 22 / cap 108; QC's single "unexpected" at 6.71 s is the m30010 paper motion: frame diffs match the
  plain HD (15.5/12.1/17.4 vs 14.7/11.4/16.5), grain lifts it ~5 % over the threshold; no cut). Plain HD also kept
  (DebtDoctor_F_HD.mp4, QC all PASS, 0 unexpected).
- Covers approved: user rejected laughing ("too much emotion") and flat ("bored") -> Bill 1820.0 s (engaged half-smile),
  guest 257.25 s (closed-mouth smile, eyes to lens). DebtDoctor_F_cover_Bill_HD.png / _Guest_HD.png (1080x1920).
- FINAL (user: "match clip A's look"): DebtDoctor_F_HD_4K_A.mp4 = engine HD + A's debtdoctor/finish_4k.sh (nlmeans, CAS 0.7,
  wide unsharp, +3 % contrast, +4 % sat, grain, crf 14). 156 MB. QC: 1087 = 969 + 118, A/V 1 ms, sync -3..+8 ms (100%),
  coverage 99 %, 0 unexpected, 0 flash, -14.2 LUFS / TP -2.4, clearance PASS (cap 76, pill 98, logo 25).
- Drive: Edited / "Ep 2 · Clip F · Price It Right Day One" (1dt_CGAnmiTbp449e5oxSazj9_stvXXnu): Cover_Bill.jpg, Cover_Guest.jpg.
  HD video is over the connector's upload cap: the user drags it in.
