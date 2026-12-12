# Creator style router
Research snapshot 2026-12-09. Use public 30-day live audience to prioritize discovery, not to predict short-form views. The following snapshot from https://labs.llc/streamers/ (TwitchTracker aggregate) includes the top ten plus two established English gaming creators.
| Rank | Creator | Average concurrent viewers | Editing direction |
|---|---|---:|---|
| 1 | [Caedrel](caedrel/SKILL.md) | 142,796 | Esports Replay #5DE2C6 |
| 2 | [IlloJuan](illojuan/SKILL.md) | 86,490 | Warm Documentary #E8B45C |
| 3 | [TheBurntPeanut](theburntpeanut/SKILL.md) | 50,049 | Tactical Comedy #D9A35B |
| 4 | [zackrawrr / Asmongold](zackrawrr/SKILL.md) | 44,253 | Editorial Debate #D4A85F |
| 5 | [CaseOh](caseoh/SKILL.md) | 66,692 | Golden Reaction #FFD84D |
| 6 | [HasanAbi](hasanabi/SKILL.md) | 38,581 | Newsroom #F06E60 |
| 7 | [Kai Cenat](kaicenat/SKILL.md) | 38,446 | Live Event #FF7043 |
| 8 | [Rubius](rubius/SKILL.md) | 50,099 | Neon Arcade #70E6A0 |
| 9 | [alanzoka](alanzoka/SKILL.md) | 42,090 | Midnight Variety #67C7FF |
| 10 | [Tumblurr](tumblurr/SKILL.md) | 44,941 | Street Editorial #FFB45E |
| 16 | [Jynxzi](jynxzi/SKILL.md) | 30,499 | Competitive Energy #FF454F |
| 17 | [xQc](xqc/SKILL.md) | 27,003 | Rapid Reaction #9FD6FF |
Cross-check https://streamscharts.com/channels?platform=twitch&time=30-days (different observation window; IlloJuan 11.0M watched hours, TheBurntPeanut 10.6M, zackrawrr 9.1M). https://twitchtracker.com/channels/hours-watched/english (October 2026 snapshot). Twitch clip data: https://dev.twitch.tv/docs/api/reference/clips. CaseOh yellow motif: https://twitchtracker.com/caseoh_/streams/321280981977.
## Custom creator profiles
- [FluffyyFeah](fluffyyfeah/SKILL.md): Moonlit Studio, cozy gaming and creative art; small-channel growth baseline (not part of top ranking).

## Routing
Normalize Twitch login; map caseoh_ to caseoh; load matching SKILL.md, never apply another creator's branding by default. Unknown creator: research public channel assets, language and clips, propose a new profile, fall back to existing TITLE-STYLE.md.
Refresh ranking weekly and record source, date, window, language and metric. Collect 7/30-day clip samples via Helix before changing a preset. Treat each aesthetic as a test hypothesis, not a proven or official style. Private retention and social metrics require authorized access. Retain baseline style as control. No posting without documented rights and approval. See parent skill for publish constraints.

## Creator frame design (owner preference; overrides preset label-only layouts)
Design both full-width upper and lower areas around the central source footage with each creator’s palette, typography and motifs. Keep gameplay, artwork, facecam, and existing source attribution visible; never overlay newly added decorative graphics over source footage. No added @handle or Twitch URL anywhere on frame; plain creator name is allowed. Keep necessary credit in post metadata and preserve original watermarks. Animate upper title gently; lower band is reserved for time-synchronized speech captions, styled with the creator's palette and typography; remove repeated creator name, static slogan, and @handle. Use white text with creator accent on the active spoken word, short readable phrases and gentle motion. Transcribe source language and leave silence empty; do not invent speech. Check safe areas and export with original audio.
