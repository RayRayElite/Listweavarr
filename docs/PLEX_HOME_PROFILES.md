# Plex Home profiles

One household Plex account can authorize Listweavarr. Each browser then selects
a verified Plex Home profile. The configured primary account is the installation
owner; other non-guest Home profiles are members. Plex validates each switch and
any required profile PIN. There is no locally invented profile-password system.

## What is separate

- Plex library reads and watched history use the selected profile's own token.
- Each member has private lists, comparisons, watched snapshots, preferences,
  ignored titles, release tracking, creator follows, taste and smart-list results.
- Import jobs retain their originating context and cannot be polled by another
  profile. Provider library caches include the profile-specific server token.
- Existing owner lists and history are preserved. They are not copied into
  members' workspaces. Use explicit list sharing/Official Lists to share curation.
- Companion resume positions and pins already use Plex server/profile/playlist
  identities. Main-app profile switching does not merge those identities.

Member state lives in `data/profiles/<hashed-account-and-profile>/state.json`.
Provider metadata settings are inherited read-only; manager credentials are not.
Tokens remain in private session/connection files, never browser storage or list
exports. Back up the whole private data directory to preserve all household data.
The workspace backup UI still operates on the owner workspace only.

## Permissions and current limits

The owner manages service connections, downloads/requests, notifications, backups,
curator publishing and maintenance. Members can discover, curate personal lists,
check their accessible Plex media and publish their own Plex playlists. Unknown
member mutations fail closed. Household download approvals and member scheduled
jobs/notifications are separate follow-ups; this increment does not grant those
administrative actions to family profiles. Guest/anonymous accounts are excluded.

Shared server selection is reused only after obtaining and testing the selected
profile's own server token. If that server is not accessible, Connections lets
the profile discover its available servers. It never borrows the owner token.
The listed libraries are those returned by Plex for the selected profile.

App sessions last seven days and survive restarts. Logout revokes the local
session and any pending profile selection. Profile PIN attempts and account
starts are rate-limited. Correct clocks and private data-directory permissions
remain operator responsibilities. Normal Plex sessions/history are not modified
by signing in, choosing a profile or reading availability.

## Implementation map

- `owner_access.py`: hashed app sessions, credential binding and password recovery.
- `plex_owner.py`: browser-bound account PIN, Home enumeration, PIN switch and
  independent user-info verification before session creation.
- `profile_workspace.py`: request context, safe private path, read-only shared
  providers, and the member mutation allowlist.
- `app.py`: sets/resets context for each HTTP request and copies import-job context.
- `tests/test_plex_home_access.py`: end-to-end setup/login and isolation boundaries.

No profile gate is enabled merely by installing an update. Enable explicitly in
Settings > Access or through operator environment configuration.

## Optional household Plex playlist sharing

Under **Settings > Access > Household playlists**, the owner can opt in to sharing
all movie/TV playlists on the connected Plex server. This includes playlists
created directly in Plex. It shares their ordered contents, not the owner's
watched flags, personal Listweavarr workspace, or Companion resume records.

Each Home profile signs in to Listweavarr once (with its own PIN if protected)
and connects the same Plex server. The verified profile/server credentials are
then available for background publication. Profiles that have not authorized
access are shown as pending; the owner cannot bypass their profile protection.
Sync runs after profile sign-in, every 15 minutes while the app is running, and
on **Sync playlists now**. The app can run locally or in Docker; no Plex client
patch is needed for the copies to appear in each profile's Plex Playlists view.

Copies are created with each recipient's server token. Metadata access is checked
again with that token, so inaccessible items are excluded. Smart playlists become
ordered snapshots of the owner's current results, not new smart-filter rules.
Audio and photo playlists are outside this movie/TV feature.

Updates keep each copied playlist ID. Only copy IDs recorded in the private
`data/profiles/<profile-hash>/household-playlists.json` ledger may be changed.
A matching title never grants ownership over a personal playlist. Copies with
manual item/title edits are preserved and reported for review. Unconfirmed
creation is not blindly retried, which prevents accidental duplicate playlists.
Listweavarr-uploaded artwork is copied when the original playlist is linked to
its saved list. Other Plex artwork uses Plex's normal composite fallback.

Disabling sharing stops future updates; it does not delete copies. Removing an
owner playlist also leaves previous household copies intact. Members removed
from Plex Home are skipped on the next run. Their Plex library permissions
remain enforced by Plex. A portable workspace backup does not transfer sharing
credentials or adopt remote playlists on another installation; use a full private
configuration backup to preserve these installation-specific ledgers.
