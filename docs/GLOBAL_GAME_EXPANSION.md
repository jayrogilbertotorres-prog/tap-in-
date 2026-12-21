# TapIn global game expansion

## Goal

Turn TapIn into one global player and community platform with game-specific coaching modules. Halo Infinite was the initial validation game, not the product boundary.

## Current safe foundation

- `games/catalog.json` is the first additive directory of candidate games.
- Every entry is explicitly marked `catalog-only` unless it is the original Halo Infinite starter-validation game.
- A directory entry is not a promise that gameplay analysis for that title is implemented, accurate, or enabled.
- Existing upload, review, account, saved-clip, and payment paths must remain unchanged during catalog expansion.

## Navigation and section layout

- `hub/index.html` is the compact Explore directory, grouped into Play & Improve, Connect & Compete, and Create & Broadcast.
- The hub links to the existing game directory and the current player workspace. Community and creator areas are visibly labeled planned rather than presented as live services.
- The home screen links to both Explore and the game directory. This is an additive navigation change; it does not replace existing coaching, upload, saved-review, or payment flows.

## Product architecture

1. **One player identity** — one account, profile, saved-review library, preferences, and community identity across games.
2. **Game directory** — searchable and filterable by genre and platform; add games through data, not hard-coded page rewrites.
3. **Game coaching modules** — each module defines its own vocabulary, objectives, map/mode knowledge, event interpretation, coaching rubric, and confidence limits.
4. **Analysis adapters** — keep ingestion separate from coaching: uploaded video first; add permitted game telemetry or official integrations only when available.
5. **Shared community** — clips, posts, follows, teams/clans, challenges, and leaderboards can reference a game while using one account.
6. **Globalization** — localization-ready text keys, time-zone-safe timestamps, region-aware discovery, accessibility, and currency-aware checkout without changing current prices or payment behavior in this expansion branch.

## Coaching module contract

Each game module should provide:
- stable game ID and supported platforms;
- supported modes and maps, with version/update metadata;
- visible-event vocabulary and coaching rubric;
- evidence requirements for each claim;
- confidence/unknown handling when video does not show enough;
- timestamp marker format shared by the player;
- test clips and expected coaching outcomes.

The shared analysis pipeline must not assume Halo mechanics apply to another game. If a module is unavailable or a clip cannot support a conclusion, say so rather than inventing an event.

## Rollout sequence

1. Add the searchable game directory and game selection to the player flow.
2. Validate one additional title end-to-end (recommended: VALORANT or Counter-Strike 2) before opening its coaching module broadly.
3. Add the next high-demand PC/console titles, then mobile titles.
4. Introduce community profiles, follows, groups/teams, game-specific feeds, challenges, and regional/global leaderboards.
5. Localize the experience and expand payment methods/currencies only after regional legal, tax, and payment-provider requirements are checked.

## Release safety

- This branch is an additive expansion proposal; it does not deploy anything.
- Do not change production payment configuration, customer records, review counts, saved clips, or existing account flows as part of catalog work.
- A game must pass representative clip tests and a human quality review before its coaching status changes from catalog-only to enabled.
