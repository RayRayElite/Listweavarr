# Remaining delivery work

Updated October 31, 2026. User approved proceeding with the remaining work;
TV/console cross-platform Companion implementation is explicitly deferred.
This checklist separates completed increments from full feature completion.

## Verified in this increment

- Baseline: 416 Python tests, eight browser/Companion Node harnesses, shell and
  tracked-file privacy checks passed before changes.
- Added a real release-ZIP smoke check: isolated clean startup, list creation,
  reviewed backup export/restore and restart persistence. Runs in CI too.
- Existing synthetic desktop recovery tests cover disable/reinstall, altered
  vendor index preservation and restoration. No user's Plex installation was
  uninstalled for this audit.
- Corrected stale Companion sync documentation. Live Windows tests in the user
  workflow remain distinct from automated/browser verification.
- Official feed manifest generation/checking, default public source, curator
  publication instructions and catalogue CODEOWNERS review requests.
- Composite snapshots: combine/common/subtract, exclusion, conservative exact
  identity, provenance, source-pinned preview/create and non-destructive rebuild.

- Native Plex collections now support reviewed creation and in-place updates,
  exact target identity, portrait artwork, partial-failure recovery and local
  unlinking. A disposable live add/remove/reorder test passed.
- Added title/season overview cards, cache-first Official catalogue rendering,
  linked-playlist availability checks and Upcoming release classification.
- Availability reads no longer retain the workspace lock; source/connection
  changes invalidate results, while newer request logs survive the merge.

## Remaining implementation queue

1. Continue notification refinement and live service verification. Reviewed
   per-list tags and optional ntfy/Gotify/webhook transports are implemented,
   including quiet hours, bounded batching, retries and delivery history.
2. Optional single-owner sign-in/session recovery is implemented. An external
   request API still requires a separate scoped-token design. Household/multi-user
   accounts remain deferred by the user's earlier choice.
3. Optional taste onboarding and Plex watchlist bridge; manager-only discovery and optional natural-language list recipes.
4. Library readiness, duplicate/edition health, quality-profile assistance,
   protected/reviewed storage maintenance and evidence-based viewing insights.
5. Fuller composite rule lifecycle and portable curation rules. Generated
   snapshots are functional; automatic cascades and edited-result merging are not.
6. Community hosting, account ownership, publishing and moderation. No public
   Community service/account has been created. Never imply local curator mode
   proves an author's identity on a shared service.

## Live verification and external setup still required

- Complete hosted and local Plex Web playback/artwork/settings review, plus
  duplicate occurrences, final-item completion, queue edits, profile changes and
  offline sync on real clients. Automated cases exist; do not call this full
  client certification.
- Review current UI with a connected browser. A DOM harness checks behavior and
  markup, not visual layout.
- Enforce catalogue review using GitHub repository rules/settings; CODEOWNERS
  alone only requests reviewers. Verify the deployed feed after push.
- Repeat Docker checks through current GitHub CI; Docker is not installed in
  this Windows workspace. The local ZIP smoke check does not replace them.
- Select/configure Community infrastructure before deploying that service. Keep
  ordinary local installs and private lists usable without it.

No remaining feature authorizes unattended downloads, deleting media, replacing
someone's Plex target, or uploading private lists. Those workflows still require
their concrete review steps. Cross-platform research stays available in
PLEX_PLAYLIST_CROSS_PLATFORM.md for a later decision.


### Per-list acquisition defaults (2026-10-31)

Implemented local manager route, quality profile and destination overrides in
Manage list > Downloads. Both batch and TV scope reviews honor them, validate
fresh manager options and explain fallbacks. Save/reset use preference revisions;
manager configuration changes invalidate an open editor. Sharing and Official
exports exclude these local preferences. No automatic acquisition or tag policy
was added in this increment. Regression suite: 455 Python tests passed; UI harness
and frontend/release checks passed. Live visual review remains pending.


### Request diagnostics and unified calendar (2026-10-31)

- Requests now display observed stage explanations, suggested checks and bounded,
  redacted manager evidence without new acquisition actions. Manager file presence
  maps to Imported / waiting for Plex; failed reads retain the last confirmed
  state and are included in Needs attention.
- Explore > Calendar adds agenda/month browsing, source/media filters, poster
  cards, parent show/episode context and source links. Cache-only reads do not
  call providers. Refresh merges followed lists, release tracking and creator
  credits with regional theatrical/digital/disc distinctions and exact identity
  deduplication. Unknown dates stay unknown; a bounded refresh reports incomplete
  schedules rather than promising complete coverage.
- Live read-only refresh against the current installation succeeded in about
  5.4 seconds, showing followed-list and tracked releases. No acquisition or Plex
  writes were performed. Provider coverage still depends on announced dates.
- Visual review remains pending: the browser host was unavailable and Windows
  capture failed twice (frame/window capture timeouts). Behavioral tests do not
  replace a visual review.

Validation for this increment: 466 Python tests, both UI behavior harnesses,
all seven Companion Node harnesses, frontend/privacy/catalogue checks and the
release ZIP smoke test passed. The restarted app served the live calendar,
request history and new calendar asset successfully.


### Reviewed tags, optional transports and restart recovery

Implemented additive per-list manager tags through saved defaults, request review,
TV scope requests and approval/retry records. Invalid removed tag IDs prevent
manager writes. Optional ntfy/Gotify/JSON webhook channels use separate durable
queues, selected request events, quiet hours, batching and recent delivery status.
No destinations were enabled and no external test notifications were sent.
Session renewal handles explicit pre-dispatch stale-token errors once; owner
sign-in is implemented in the following increment. Community hosting and cross-platform
Companion deployment remain outside this local increment.


### Optional owner sign-in

Added operator-enabled password-file access, a dedicated sign-in screen, rate
limits, seven-day opaque cookie sessions with hashed persistent storage, durable
logout and password-file rotation recovery. State/jobs and normal API operations
are gated; existing scoped Companion endpoints and health checks retain their
separate access model. Settings > Access reports the mode. Current installation
remains in unchanged local mode; no password was selected or enabled for the user.

Validation: 480 Python tests passed, along with UI/calendar/session Node checks,
frontend/privacy/catalogue validation and release-ZIP startup, backup restoration,
restart persistence and owner sign-in checks. Owner access was tested only in
isolated fixture installations; the user's running instance remains in local mode.
The new notification transports were validated with mocked endpoints; no external
notification destination was configured or sent a message during development.


## November 1: search, notes and collection membership

Implemented unified local/provider search, private issue notebook with backup integration, batch member removal, ordered saved-list append snapshots and person-project playlist previews. Companion cards now offer Open/Edit/Remove, with synced dismissal scoped to the active Plex profile. Automated checks and isolated-browser UI verification are recorded separately from live Windows playback acceptance.

Plex-backed owner sign-in remains pending; the optional password-file owner gate is the current fallback. Managed Plex profiles already have separate Companion progress. Main-workspace household accounts and cross-platform Companion clients remain deferred.


## Official List organization

Official Lists now has Franchises, Top Lists and Curated Lists, plus an all-list
view. Legacy catalogue/cache data is classified without rewriting list contents;
curator publication carries an explicit validated category. Category-aware batch
selection, cached rendering and linkable remembered sections are implemented.
Personal smart-list recipes are proposals in PERSONAL_SMART_LISTS.md, not newly
implemented automation. Favorites and manual On Repeat remain personal.


## November 6: browsing, watch lengths and first Ready recipe

Implemented private cached artwork delivery, compressed startup responses,
filesystem-aware parsed snapshots and progressive long-list rendering. Added
cache-first list watch lengths with estimates, unknown coverage and explicit
bounded metadata fill. Added Ready from my lists as a reviewed personal snapshot
recipe beside Favorites. Source checks are cached; creation requires a fresh
normal Plex comparison before publication. Scheduled rule refresh and managed
profile-specific smart-list workspaces remain pending.


## November 14: Companion Home order and synchronized pins

Companion 0.4.1 adds a per-profile editor for the native Plex Home rows loaded on
that client. It preserves React ownership, reorders sibling hubs, and applies a reversible
visual-order layer across Plex's separate Continue Watching/recommendation
containers. Continue Playlists placement remains separate; ambiguous and
absolute-positioned rows are skipped. Sequential Tab order across containers
can remain native. Default order can be restored. It is opt-in;
untouched clients retain Plex's own ordering. Keyboard/remote navigation and
React refresh behavior still require live acceptance on the installed client.

Pin order now exchanges through the existing opt-in progress capability, scoped
to server/profile. New clients read first, old local pins migrate once, and
empty orders are durable tombstones. Newer local edits during a request win over
older responses. Older clients retain bookmark compatibility. Cross-server pin
interleaving and native Home order remain client-local.

Validation: 510 Python tests passed, plus Companion bookmark/Home/sync/features/
safety Node checks. The source package excludes private state and Plex assets.
Live installation completed. Initial live checks exposed the client's split
row containers; fixtures now cover that structure. Final manual layout
acceptance is still pending.


### Home editor identity/order correction

Repeated shelf headings from separate libraries now retain source-scoped
identifiers instead of being discarded as duplicates. Library section names
are loaded read-only for labels (with section-ID fallbacks). Source identities
exclude credential query parameters, stay stable during lazy loading, and
legacy title-only preferences resolve to the identified rows. The editor starts
in measured visual order and includes Continue Playlists in the same draft.
Targeted Home, adapter, sync and feature tests pass. Installed automatically
after checking for idle playback; final live acceptance remains user-reviewed.


## November 14: Plex sign-in and Plex Home isolation

Home row ordering has user live acceptance. Added one Plex account sign-in plus
verified Plex Home profile selection/PINs, profile switching, and an explicit
Settings > Access activation flow. Existing local access remains unchanged until
enabled. Password-file recovery remains available. Verified login also supplies
server/library discovery; no second Connections sign-in is required.

Members use private state files and profile-specific Plex server authorization.
Owner lists/history/configuration are preserved. Members cannot administer
manager connections, downloads, backups or curator publication. Import jobs and
library caches retain identity scope. Guest profiles and member background
scheduling/download approvals remain follow-ups. Real-account read-only Home
enumeration succeeded (including legacy XML handling); real PIN/profile login
still needs the user's live acceptance after optional activation. Fake-account
browser checks cover chooser/PIN rendering and a member's empty private workspace.

Validation for household access: 520 Python tests passed, plus main UI, search,
calendar, smart-list and session-recovery checks. No live user profile was switched
during development and no existing installation access mode was enabled.

## November 29: Optional household Plex playlist sharing

Settings > Access now offers an owner-controlled option to share all movie/TV
playlists from the connected owner Plex account with verified Home profiles.
Recipients authorize their own server access once; protected profiles are never
switched without their normal sign-in/PIN. Copies use recipient credentials and
exclude inaccessible media. Source changes sync after profile login, every
15 minutes, or with Sync playlists now. Listweavarr-uploaded artwork follows
linked playlists. Smart playlists are ordered snapshots; audio/photos are excluded.

Copies retain their Plex playlist IDs during item/order updates. Watch history,
Companion progress, and personal Listweavarr lists are not copied or reset.
Personal edits, ambiguous creation and incomplete Plex reads fail safely. Turning
off sharing stops updates and preserves existing copies. Current Home membership
is revalidated for each run. Private per-profile ledgers keep background writes
out of personal state files.

Validation: 532 Python tests passed with an isolated installation configuration;
UI, session recovery, runtime, Companion Home/bookmarks/sync checks passed. The
Access layout was inspected in headless Chrome using fake household data with
no page errors. Real household publication remains opt-in and needs live user
acceptance; no real household sharing preference was enabled during development.
