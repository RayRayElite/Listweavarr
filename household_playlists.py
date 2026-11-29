# SPDX-License-Identifier: AGPL-3.0-only
"""Owner-to-household Plex playlist copies, never shared playback state.

All reads of eligible media and all writes to a copy use the recipient's server
credentials. Only recorded copy IDs may be changed. Native personal playlists
are never matched by title, deleted, or adopted. Updates retain playlist IDs so
Companion bookmarks keep their profile/playlist identity.
"""
from collections import Counter, defaultdict, deque
import copy
import hashlib
import json
import re
import urllib.parse


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def query(cfg, remote, path, method="GET"):
    return remote(cfg["url"], path, cfg["key"], plex=True, method=method)


def pages(cfg, remote, path, tag, limit=100000):
    rows, start = [], 0
    while True:
        suffix = "&" if "?" in path else "?"
        tree = query(
            cfg,
            remote,
            path
            + suffix
            + urllib.parse.urlencode(
                {"X-Plex-Container-Start": start, "X-Plex-Container-Size": 500}
            ),
        )
        nodes = tree.findall(tag)
        total = int(tree.get("totalSize", start + len(nodes)))
        if not nodes and start < total:
            raise ValueError(
                "Plex returned an incomplete household playlist. Nothing was replaced."
            )
        rows.extend(dict(node.attrib) for node in nodes)
        if len(rows) > limit:
            raise ValueError("Household playlist sharing limit exceeded.")
        start += len(nodes)
        if start >= total:
            return rows


def keys(rows):
    result = [row.get("ratingKey", "") for row in rows]
    if any(not key.isascii() or not key.isdigit() for key in result):
        raise ValueError("Plex returned an invalid household playlist item.")
    return result


def accessible(cfg, remote, source_keys):
    """Ask Plex with the recipient token; a shared library is not blanket permission."""
    allowed = set()
    unique = list(dict.fromkeys(source_keys))
    for start in range(0, len(unique), 100):
        batch = unique[start : start + 100]
        try:
            tree = query(cfg, remote, "/library/metadata/" + ",".join(batch))
            allowed.update(keys([dict(n.attrib) for n in tree.findall("Video")]))
        except ValueError:
            # Some Plex versions reject a whole metadata batch for one restricted item.
            for key in batch:
                try:
                    tree = query(cfg, remote, "/library/metadata/" + key)
                    allowed.update(
                        keys([dict(n.attrib) for n in tree.findall("Video")])
                    )
                except ValueError as error:
                    # A transient outage must not look like permission to remove items.
                    if not re.search(r"HTTP (403|404)\b", str(error)):
                        raise
    return [key for key in source_keys if key in allowed]


def snapshot(cfg, remote):
    machine = query(cfg, remote, "/").get("machineIdentifier")
    if not machine:
        raise ValueError("Plex did not identify the household server.")
    rows = pages(cfg, remote, "/playlists?playlistType=video", "Playlist", 2000)
    result = []
    total = 0
    for row in rows:
        key = row.get("ratingKey", "")
        if not key.isascii() or not key.isdigit():
            raise ValueError("Invalid household source playlist.")
        items = pages(cfg, remote, "/playlists/" + key + "/items", "Video")
        total += len(items)
        if total > 100000:
            raise ValueError(
                "Household source exceeds 100,000 items. No copies were changed."
            )
        result.append(
            {
                "key": key,
                "title": row.get("title", "Playlist")[:200],
                "keys": keys(items),
                "smart": row.get("smart") == "1",
            }
        )
    return machine, result


def sync_one(source, machine, cfg, remote, record, checkpoint):
    """Checkpoint ownership before adding; preserve changed personal copies on conflict."""
    wanted = accessible(cfg, remote, source["keys"])
    if not wanted:
        return "unavailable", len(source["keys"])
    source_digest = digest(source)
    if record.get("pending"):
        raise ValueError(
            "A previous copy could not be confirmed. Review it in Plex before retrying."
        )
    key = record.get("key")
    created_copy = not key
    if key:
        if not str(key).isascii() or not str(key).isdigit():
            raise ValueError("Invalid saved household copy.")
        meta = query(cfg, remote, "/playlists/" + key).find("Playlist")
        before = pages(cfg, remote, "/playlists/" + key + "/items", "Video")
        if (
            meta is None
            or meta.get("title") != record.get("title")
            or keys(before) != record.get("keys")
        ):
            raise ValueError(
                "This household copy was edited or renamed in Plex; personal changes were preserved."
            )
    else:
        # This durable marker prevents blind retries after an ambiguous create response.
        record.update(pending=True)
        checkpoint()
        uri = "server://" + machine + "/com.plexapp.plugins.library/library/metadata/"
        args = {
            "type": "video",
            "title": source["title"],
            "smart": "0",
            "uri": uri + ",".join(wanted[:100]),
        }
        tree = query(cfg, remote, "/playlists?" + urllib.parse.urlencode(args), "POST")
        node = tree.find("Playlist")
        key = node.get("ratingKey", "") if node is not None else ""
        if not key.isascii() or not key.isdigit():
            raise ValueError(
                "Plex did not confirm the household copy. Check Plex before retrying."
            )
        record.clear()
        record.update(key=key, title=source["title"], keys=[])
        # Save the confirmed ID immediately; unverified contents are not adopted later.
        checkpoint()
        before = pages(cfg, remote, "/playlists/" + key + "/items", "Video")
        if keys(before) != wanted[:100]:
            raise ValueError("Plex did not confirm the household copy order.")
        record["keys"] = keys(before)
        checkpoint()
    changed = record["keys"] != wanted or record["title"] != source["title"]
    uri = "server://" + machine + "/com.plexapp.plugins.library/library/metadata/"
    counts = Counter(record["keys"])
    add = []
    for item in wanted:
        if counts[item]:
            counts[item] -= 1
        else:
            add.append(item)
    for start in range(0, len(add), 100):
        query(
            cfg,
            remote,
            "/playlists/"
            + key
            + "/items?"
            + urllib.parse.urlencode({"uri": uri + ",".join(add[start : start + 100])}),
            "PUT",
        )
        before = pages(cfg, remote, "/playlists/" + key + "/items", "Video")
        record["keys"] = keys(before)
        checkpoint()
    pools = defaultdict(deque)
    ids = set()
    for row in before:
        item_id = row.get("playlistItemID", "")
        if not item_id.isascii() or not item_id.isdigit() or item_id in ids:
            raise ValueError("Plex did not return unique playlist entry identifiers.")
        ids.add(item_id)
        pools[row["ratingKey"]].append(row)
    ordered = []
    for item in wanted:
        if not pools[item]:
            raise ValueError("Plex did not retain all requested household entries.")
        ordered.append(pools[item].popleft())
    # Remove only obsolete occurrences, never delete/recreate the playlist itself.
    for pool in pools.values():
        for row in pool:
            query(
                cfg, remote, f'/playlists/{key}/items/{row["playlistItemID"]}', "DELETE"
            )
            before = [
                item
                for item in before
                if item["playlistItemID"] != row["playlistItemID"]
            ]
            record["keys"] = keys(before)
            checkpoint()
    current = [row["playlistItemID"] for row in before]
    for index, row in enumerate(ordered):
        item_id = row["playlistItemID"]
        if current[index] == item_id:
            continue
        path = f"/playlists/{key}/items/{item_id}/move"
        if index:
            path += "?after=" + ordered[index - 1]["playlistItemID"]
        query(cfg, remote, path, "PUT")
        current.remove(item_id)
        current.insert(index, item_id)
        by_id = {item["playlistItemID"]: item for item in before}
        before = [by_id[value] for value in current]
        record["keys"] = keys(before)
        checkpoint()
    actual = pages(cfg, remote, "/playlists/" + key + "/items", "Video")
    if keys(actual) != wanted:
        raise ValueError("Plex did not confirm the updated household order.")
    if record["title"] != source["title"]:
        query(
            cfg,
            remote,
            "/playlists/"
            + key
            + "?"
            + urllib.parse.urlencode({"title": source["title"]}),
            "PUT",
        )
    record.update(keys=wanted, title=source["title"], source_digest=source_digest)
    checkpoint()
    return "updated" if changed or created_copy else "unchanged", len(
        source["keys"]
    ) - len(wanted)


def sync(machine, sources, cfg, remote, ledger, checkpoint, poster=None):
    """Each source has a stable server/owner-playlist identity, independent of title."""
    identity = query(cfg, remote, "/").get("machineIdentifier")
    if identity != machine:
        raise ValueError("Recipient is connected to a different Plex server.")
    result = {
        "updated": 0,
        "unchanged": 0,
        "unavailable": 0,
        "restricted_items": 0,
        "errors": [],
    }
    for source in sources:
        token = machine + ":" + source.get("origin", source["key"])
        record = ledger.setdefault(token, {})
        try:
            status, restricted = sync_one(
                source, machine, cfg, remote, record, checkpoint
            )
            result[status] += 1
            result["restricted_items"] += restricted
            if poster and record.get("key"):
                revision = poster(source, record, cfg, False)
                if revision and record.get("poster_revision") != revision:
                    poster(source, record, cfg, True)
                    record["poster_revision"] = revision
                    checkpoint()
        except (ValueError, OSError):
            result["errors"].append(
                {
                    "title": source["title"],
                    "message": "Copy needs review or Plex access could not be confirmed. Personal changes were preserved.",
                }
            )
    return result
