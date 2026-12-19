---
name: fast-big-file-download
description: Use when downloading big media links to OCI for Jellyfin.
---

# Fast big-file download to OCI + Jellyfin import

Share-link movie/series download onto the OCI box (`ubuntu@100.114.75.104`, key `/home/ubuntu/.ssh/hermes_backup_ed25519`), then into Jellyfin.

## 1. Probe the link

- `curl -sI <url>` → `content-disposition` (real filename), `content-length`, `expires`.
- Presigned S3 (`*.s3.<region>.io.cloud.ovh.us/...?X-Amz-...`) answers **403 to HEAD**: the signature covers GET only. Probe with a range GET: `curl -s -r 0-1023 -o /dev/null -w '%{http_code}'` → 206.
- pixeldrain share `.../u/<id>` → direct link is `https://pixeldrain.com/api/file/<id>?download`.

## 2. Pick the transport

- **pixeldrain from OCI**: HTTP/2 gets `Recv failure: Connection reset by peer`; `curl --http1.1` works. `aria2c` fails at once (`ERR 0B/s`), and extra range curls stall while one transfer runs → single connection only, 0.3–0.6 MB/s (3.4 GB ≈ 2.5–3 h). No local magic fixes it; get a mirror.
- **presigned S3 / OVH object storage**: aria2c works with ranges: `aria2c -x16 -s16 -k1M --file-allocation=none -c -o out 'url'` → 5–6 MB/s.
  `-x` = connections per server, `-s` = segments of the file. `-x1 -s1` means one connection (~1–3.6 MB/s observed); `-x16 -s16` gave ~5–6 MB/s on the same link.
  Parallel connections are throttled per-host, so the gain is ~1.5–2x, not 16x.

## 3. Run it in tmux

- Long URL full of `&` breaks `tmux send-keys` quoting: write `/tmp/dl_x.sh` (URL inside double quotes), then `tmux send-keys -t <sess> -l 'bash /tmp/dl_x.sh'` and `tmux send-keys -t <sess> Enter`.
- aria2c preallocates the full size instantly → `ls -l` shows 100% early. Real progress = `CN:.. DL:..` in the pane; done = `(OK)` + the `.aria2` control file gone.
- If the output name already exists, aria2 writes `...Ag.1.mkv`. Delete any other-source partial first so Jellyfin gets one entry, not two.

## 4. Import with hdimport (never raw mv into movies/)

```bash
hdimport "/srv/media/movies/<file>.mkv"
```

- `--dry-run` first: shows parsed title/year and destination `movies/Name (Year)/Name (Year).mkv`.
- Remuxes (mkvmerge stream copy) only when SeekHead/cues are broken; 3.4 GB took ~1.7 min.
- Prints `jellyfin refresh: 204`.
- Verify: `GET /Items?Recursive=true&IncludeItemTypes=Movie&SearchTerm=<word>` with the `MediaBrowser Token` header — Jellyfin's matched title can differ from the filename (`Ramayana: Rise of a Legend` for `Ramayana.2026...mkv`).

## Pitfalls

- `HEAD` 403 on a presigned S3 URL is normal; do not call the link dead without a range GET.
- Do not `pkill -f <path>` inside an SSH one-liner whose own command line contains that path — it kills your SSH. Kill by PID or match a distinct host string.
- `aria2c` download of a resumable file: after `pkill`, re-run with `-c` on the same `-o` name; it resumes from the `.aria2` control file.
- Report completion only after hdimport finished (~100 s for 3.4 GB) and Jellyfin search shows the item.
