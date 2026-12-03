# History & true stories: animated YouTube series (the user's own project, not Joshua's)

## Standing rules (from the user)
- **Vertical only: 9:16** for every video. Never render 16:9.
- **Proxy first:** render a **360p** proxy for review, then stop. Render HD **only after the user approves**.
- Look: Disney-style 3D feature animation (Canva H3 Max, `3d-render` style): warm painterly light, expressive characters.
  No Disney characters or logos, no club crests or sponsor logos, no real footage or photos.
- Ronaldo's stand-in wears **number 28** on his Sporting first-team shirt (user request; historically correct). Number 7 arrives in Part 3.
- Narration: AI voice **Kokoro `bm_fable`** (British male, speed 0.92, lang en-gb), the chosen series narrator; keep it the same in every episode. Music: original or licensed only, never a named song.
- Canva won't draw real, named people: use stylised stand-in characters and say so.
- Fact-check every episode, and keep anecdotes in soft wording ("according to the story").

## Episodes
- `ep01-ronaldo/`: the Ronaldo story, told in parts (user's structure):
  - Part 1 "The Little Bee of Madeira": childhood → first night in Lisbon (`part1-story-draft.md`).
  - Part 2 "The Boy Who Wouldn't Stop Running": Lisbon → the Man United friendly (`part2-story-draft.md`).
  - Part 3 "Number 7": the signing and debut (not drafted yet). `series-arc-draft.md` is the original one-episode draft.
  - Test clips (9:16, 15 s each) are in `work/`: A = tunnel (fits Part 2 scene 6), B = flight to the island (fits Part 1 cold open).

## Working files
- Heavy media lives in `history-series/work/` (not committed). Kokoro ONNX narrator models are in `work/models/`.

## Style change requested (3 Dec)
- The user asked for a mature 2D action-animation look instead of Disney 3D (hand-drawn, bold ink outlines, flat cel colour, hard shadows; never name or copy a specific show).
  Two 15 s tests of Part 1 scene 3 were made with Canva styles `cartoon` (A) and `anime` (B): `ep01-ronaldo/style-test-2d-*`. Awaiting the user's pick; until then the look rule above is on hold.
- Part 1 narration is recorded: `work/p1/vo_s1..s8.wav` + `vo_meta.json` (script: `ep01-ronaldo/build/p1_narration.py`), 2 min 26 s of voice.
- Canva: generation can fail with `generation_failed`; ask the user before retrying.
- User rejected tests A/B ("doesn't look like Ronaldo, not the look I named"). Look test 2 (`ep01-ronaldo/look-test-2-comic-2d.png`, Canva `cartoon` + flat comic-book direction:
  even-weight black outlines, flat fills, one hard shadow tone, flat backgrounds, small realistic eyes, angular faces) is much closer. Character redesign: lean, long narrow face, strong jaw,
  thick dark brows, short dark curly hair fuller on top, olive skin, green-and-white hoops. Awaiting the user's verdict.
