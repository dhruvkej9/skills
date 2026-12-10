---
name: disk-usage-charts
description: Use when asked for a disk usage pie/donut chart on a host.
---

# Disk usage charts

Render a clean two-donut PNG: filesystem totals (used/free) + top-level directories on the left, a drill-down directory on the right, legends with GiB and percent.

## Run

```bash
python3 scripts/disk_chart.py --path / --breakdown /home/ubuntu --out /tmp/disk.png --title "EC2 disk usage"
```

Flags:
- `--path` df target (default `/`)
- `--breakdown` directory for the second donut (default: largest child of `--path`)
- `--keep N` slices per donut before bucketing the rest into "everything else" (default 9)
- `--out` PNG path, `--title` heading text

Needs Pillow only. `du` runs under `sudo -n` when the caller is not root, so full-size numbers need passwordless sudo; otherwise the chart silently shows partial sizes.

## What it does

1. `shutil.disk_usage(path)` for total/used/free.
2. `du -x -B1 -d1` for direct children, sorted desc, top N kept, remainder summed as "everything else".
3. Same for the breakdown directory, plus a `free` slice on the filesystem donut.
4. Canvas height is computed from legend row count, so it never clips.

## Pitfalls

- `du` prints the root itself as its first row (`52.7G\t/`). Strip trailing slashes only when the string is longer than one char, then skip the row whose path equals the scanned path — otherwise you get an unlabeled slice equal to total used.
- Percentages must be computed against the filesystem total (including free), not against the sum of directories.
- `du -x` keeps the chart on one filesystem; dropping `-x` folds mounts into their parent and reports nonsense.
- Always look at the rendered PNG (vision check) before sending: missing font, clipped legend, or a blank label is only visible in the image.
- On a nearly full disk, write the PNG somewhere small (workspace or /tmp), not into a repo that gets committed.
