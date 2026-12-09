---
name: clipping
description: Discover short-form trends, produce rights-cleared clips, rank opportunities, schedule compliant distribution and learn from actual performance.
---
# Clipping
Start in review mode. Follow the existing social-media employee publish routine and its run guard for any external distribution. Read the owner profile and allowlist. Never assume accounts or media rights from public availability.

## Cycle
1. Every 6h collect timestamped trend snapshots from authorized sources (see RESEARCH.md). Segment by platform, region, topic, and age. Save source URLs, metric definitions and observation times. Never infer an unavailable metric.
2. Prioritize high-energy reactions, rage, sudden funny events, unexpected reversals, chapter transitions and meaningful narrative milestones. Reject routine gameplay, long dead air, and duplicate or overlapping edits. For an ending-focused series reserve the final four clips for distinct finale beats in chronological order. Find candidate moments from owner-controlled original footage or documented creator licenses. Transcribe authorized files, find a hook, coherent setup/payoff and meaningful original commentary. Record source ID, start/end, rights reference, topic, account and trend evidence.
3. Score using scripts/rank.py input JSON. Rank within comparable cohorts. Reject missing rights, duplicate fingerprints, misleading edits, or unsafe content. Report top 5 with why now, suggested platform, hook, timestamps, expected audience fit and confidence.
4. Follow TITLE-STYLE.md and the animated title renderer. Keep original stream audio without added music unless explicitly requested. Edit authorized footage using local editor/FFmpeg: vertical 1080x1920, legible captions and protected UI safe areas, intelligible audio, framing reviewed for each shot, accurate transcript, no watermark removal. Confirm music and contributor rights separately. Review rendered file before scheduling.
5. When manual delivery is requested, export distinct individual MP4s numbered in sequence, deliver them privately and do not submit additional publications. Queue a platform-specific caption, hashtags, original attribution, upload file, rights expiry, and account ID. Default review-only. Enforce approved account, posting cap, explicit publishing method, approved consent and any platform-specific per-post review. Reuse social-media employee publish routine, not browser automation. Stop if access, rights, or consent is absent. Never purchase engagement. Record publication ID, URL, timestamp, draft hash and status; on timeout reconcile before retrying.
6. Collect actual metrics at 24h, 72h, 7d and 30d. Use exact platform definitions. Compare at same age/duration, report medians and sample counts, review winning hooks/topics weekly, adjust weights only after sufficient comparable observations and record prior weights. Retain a 10–20% exploration queue. Do not promise virality.
7. Daily report: ranked opportunities, ready clips, blocked items, posts and next tests. Weekly report: watch retention, shares/reach, follows/reach, cost per edit and eligible revenue where available.

## Activation gate
Require owner-approved topics, accounts, source rights, budget (default zero), timezone, daily cap (default 1/account), approved API integration and posting consent. Start with owned stream highlights or licensed clips; no automatic reposting of arbitrary trending videos. Keep configuration and tokens private. Skill alone does not provision APIs or a scheduler. Schedule only on host after authorization.
