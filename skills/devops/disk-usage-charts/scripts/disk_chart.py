#!/usr/bin/env python3
"""Disk usage donut chart: df totals + du top-level breakdown, rendered to PNG.

Usage:
  python3 disk_chart.py --out disk.png
  python3 disk_chart.py --path / --breakdown /home/ubuntu --out disk.png --title "EC2 disk usage"
"""
import argparse
import os
import shutil
import subprocess

from PIL import Image, ImageDraw, ImageFont

PALETTE = ["#2563eb", "#0ea5e9", "#14b8a6", "#f59e0b", "#a855f7",
           "#ec4899", "#64748b", "#ef4444", "#84cc16", "#94a3b8"]
GB = 1024 ** 3


def du_children(path, depth=1):
    """Return [(name, bytes)] for direct children of path, largest first."""
    cmd = ["du", "-x", "-B1", f"-d{depth}", path]
    if os.geteuid() != 0:
        cmd = ["sudo", "-n"] + cmd
    try:
        out = subprocess.run(cmd, capture_output=True, text=True, timeout=600).stdout
    except Exception:
        out = ""
    rows = []
    for line in out.splitlines():
        parts = line.split("\t")
        if len(parts) != 2:
            continue
        try:
            size = int(parts[0])
        except ValueError:
            continue
        child = parts[1].rstrip("/") or parts[1]
        if os.path.normpath(parts[1]) == os.path.normpath(path):
            continue  # du prints the root itself first
        rows.append((os.path.basename(child) or child, size))
    rows.sort(key=lambda r: -r[1])
    return rows


def demo_children(path):
    try:
        rows = [(e.name, 0) for e in os.scandir(path) if not e.is_symlink()]
    except Exception:
        return []
    return rows[:12]


def pack(rows, keep=9, rest_label="everything else"):
    """Top N entries as-is, remainder summed into one slice."""
    if not rows:
        return []
    kept = rows[:keep]
    rest = sum(s for _, s in rows[keep:])
    out = [(n, s) for n, s in kept if s > 0]
    if rest > 0:
        out.append((rest_label, rest))
    return out


def pick_font(size, bold=False):
    names = [
        "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf",
        "LiberationSans-Bold.ttf" if bold else "LiberationSans-Regular.ttf",
        "Arial Bold.ttf" if bold else "Arial.ttf",
    ]
    dirs = ["/usr/share/fonts/truetype/dejavu", "/usr/share/fonts/truetype/liberation",
            "/usr/share/fonts", "/Library/Fonts", "/System/Library/Fonts",
            os.path.expanduser("~/Library/Fonts"), "C:/Windows/Fonts"]
    for d in dirs:
        for n in names:
            p = os.path.join(d, n)
            if os.path.exists(p):
                try:
                    return ImageFont.truetype(p, size)
                except Exception:
                    pass
    return ImageFont.load_default()


def human(n):
    for unit in ("B", "KiB", "MiB", "GiB", "TiB"):
        if n < 1024 or unit == "TiB":
            return f"{n:.1f} {unit}" if unit != "B" else f"{int(n)} B"
        n /= 1024


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--path", default="/", help="filesystem path to measure (df target)")
    ap.add_argument("--breakdown", default=None, help="directory to break down in the second donut")
    ap.add_argument("--out", default="disk-usage.png")
    ap.add_argument("--title", default="Disk usage")
    ap.add_argument("--keep", type=int, default=9, help="slices kept per donut")
    args = ap.parse_args()

    total, used, free = shutil.disk_usage(args.path)
    rows = du_children(args.path)
    if not rows:
        rows = demo_children(args.path)
    top = pack(rows, args.keep)
    top.append(("free", free))
    covered = sum(s for _, s in top)
    if total > covered:
        top.append(("other/overhead", total - covered))

    bd_dir = args.breakdown
    if bd_dir is None and rows:
        bd_dir = os.path.join(args.path, rows[0][0])
    bd_rows = du_children(bd_dir) if bd_dir else []
    bd_total = sum(s for _, s in bd_rows) or 1

    f_title = pick_font(40, True)
    f_sub = pick_font(21)
    f_lbl = pick_font(23, True)
    f_item = pick_font(20)
    f_c = pick_font(30, True)
    f_cs = pick_font(18)

    row_h = 34
    legend_rows = max(len(top), len(bd_rows[: args.keep]) + (1 if len(bd_rows) > args.keep else 0))
    pie_area = 470
    H = 190 + pie_area + 60 + legend_rows * row_h + 60
    W = 1560
    img = Image.new("RGB", (W, H), "#ffffff")
    d = ImageDraw.Draw(img)

    d.text((60, 42), args.title, font=f_title, fill="#0f172a")
    pct = used / total * 100
    d.text((60, 96),
           f"{args.path}   ·   {human(total)} total   ·   {human(used)} used ({pct:.0f}%)   ·   {human(free)} free",
           font=f_sub, fill="#475569")

    def donut(cx, cy, r, data, center_big, center_small):
        tot = sum(s for _, s in data) or 1
        ang = -90.0
        for i, (_, size) in enumerate(data):
            sweep = size / tot * 360.0
            col = data[i][2] if len(data[i]) > 2 else PALETTE[i % len(PALETTE)]
            d.pieslice([cx - r, cy - r, cx + r, cy + r], ang, ang + sweep,
                       fill=col, outline="#ffffff", width=3)
            ang += sweep
        d.ellipse([cx - r * 0.45, cy - r * 0.45, cx + r * 0.45, cy + r * 0.45], fill="#ffffff")
        d.text((cx, cy - 18), center_big, font=f_c, fill="#0f172a", anchor="mm")
        d.text((cx, cy + 16), center_small, font=f_cs, fill="#64748b", anchor="mm")

    donut(360, 190 + pie_area // 2, 200, top, human(total), args.path)
    bd_name = os.path.basename(os.path.normpath(bd_dir)) or bd_dir if bd_dir else "-"
    bd_slices = [(n, s) for n, s in bd_rows[: args.keep]]
    rest = sum(s for _, s in bd_rows[args.keep:])
    if rest > 0:
        bd_slices.append(("everything else", rest))
    if bd_slices:
        donut(1140, 190 + pie_area // 2, 200, bd_slices, human(bd_total), bd_dir)

    def legend(x, y, heading, data, tot):
        d.text((x, y), heading, font=f_lbl, fill="#0f172a")
        yy = y + 40
        for i, item in enumerate(data):
            name, size = item[0], item[1]
            col = item[2] if len(item) > 2 else PALETTE[i % len(PALETTE)]
            d.rounded_rectangle([x, yy + 4, x + 18, yy + 22], 4, fill=col, outline="#cbd5e1")
            d.text((x + 30, yy), name[:26], font=f_item, fill="#1f2937")
            d.text((x + 300, yy), human(size), font=f_item, fill="#334155")
            d.text((x + 430, yy), f"{size / tot * 100:4.1f}%", font=f_item, fill="#64748b")
            yy += row_h
        return yy

    legend_y = 190 + pie_area + 30
    legend(60, legend_y, "by top-level directory", top, total)
    if bd_slices:
        legend(840, legend_y, f"{bd_dir} breakdown", bd_slices, bd_total)

    d.text((60, H - 34), "measured with df + du -x", font=f_cs, fill="#94a3b8")
    img.save(args.out, "PNG")
    print(f"wrote {args.out}  ({os.path.getsize(args.out) // 1024} KB)")


if __name__ == "__main__":
    main()
