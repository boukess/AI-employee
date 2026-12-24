# Longplay study: longer spoken videos

Reviewed the public [Longplay code and documentation](https://github.com/kyleherbel/Longplay/tree/0181e26fa0868b13bf05f308629e36dde2c6b8cb) on 2026-12-24, exact commit `0181e26fa0868b13bf05f308629e36dde2c6b8cb`. No media or code copied, no setup or render run. Upstream is MIT; Remotion and other dependencies have their own terms.

## Routing

Longplay is built for horizontal raw talking-head recordings, a complementary role to Motus vertical talking-head shorts. Upstream currently requires an Apple Silicon Mac, Homebrew, local storage, and Claude Code. Its transcription uses MLX Whisper; Windows/CUDA is a roadmap item, not working support. Do not install it on IBP_Desktop or Linux by assuming it will run. The kit's existing FFmpeg/Remotion/free Resolve path remains the default. Learn the editing method and adapt useful graphics only when a compatible renderer and licensed input exist. Preserve gameplay, narrative and meaningful pauses outside clarity-led speaking work.

## What is reusable

- Separate verbal cut decisions from the mechanical edit. Phrase-level ASR can expose repeated or abandoned takes that a full-file transcript smooths over. Keep exact source word ranges and source text for every removal, with a reason. Re-listen to joins and verify the cut using a new transcript; do not rely on ASR confidence alone. Preserve expressive pauses, laughter and deliberate repetition.
- Use a verified A-roll master and a separate visual plan: the speaker remains the connective thread. Prefer camera reframing, then on-presenter overlays, then half-frame/picture-in-picture, then full-frame graphics only when necessary. Use appropriate crop and source resolution. Keep dialogue audible; do not overapply camera turbulence.
- Link visual beats to what is spoken or demonstrably on screen. Actual counts and values can animate on a word; use lists, diagrams, source evidence, or an authenticated screenshot when permitted. Keep a returning roadmap or scoreboard to maintain structure, and retain the speaker's opinions/reactions on face when possible.
- Keep the source-to-edited timeline map. Instead of copying hard-coded reference pace or timestamp rules, match the brief, check style/element variety and visual collisions, verify no overlong accidental blanks and inspect representative decoded frames. Upstream's reported -14 LUFS mastering and presenter-presence constraints are specific to its workflow, not general gaming requirements.
- Feedback is scoped to the specific style and client. Do not convert one revision into a global default without confirmation.

## Engine reference, if later run on an authorized supported host

The public CLI documents `new`, `prep`, `cut`, `aroll`, `qa`, `render`. The project stores a transcript, removable word decisions, cut preview/EDL, verification and pause audit, A-roll and Remotion scene components. The authoring stage uses the cutting rulebook and visual-style guide, with a separate master/export stage. Inspect the checkout and setup script before installing, check dependency and media licenses, and do not fetch evidence footage/logo/audio automatically. If a user has locked their cut, do not run an operation that trims anything; upstream's empty-removals mode may still trim dead air.

For the current gaming commission, preserve original footage and source dialogue, create count/event ledger and timecode map, then render event-triggered counters as original graphics. Audio authorization and caption verification remain mandatory. No protected music fetches or music synthesis through code; use the required Sound plugin for requested original sounds if available.

## Public source notes

- [README, architecture and requirements](https://github.com/kyleherbel/Longplay/blob/0181e26fa0868b13bf05f308629e36dde2c6b8cb/README.md)
- [Workflow](https://github.com/kyleherbel/Longplay/blob/0181e26fa0868b13bf05f308629e36dde2c6b8cb/CLAUDE.md)
- [Cutting rules](https://github.com/kyleherbel/Longplay/blob/0181e26fa0868b13bf05f308629e36dde2c6b8cb/agents/cutting-agent.md)
- [Visual planner](https://github.com/kyleherbel/Longplay/blob/0181e26fa0868b13bf05f308629e36dde2c6b8cb/agents/visual-style-guide.md)
