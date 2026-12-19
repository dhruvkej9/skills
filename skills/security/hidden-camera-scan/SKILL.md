---
name: hidden-camera-scan
description: Use when checking a WiFi/rental room for hidden cameras.
---

# Hidden-camera / rogue device scan

Network-first method from @Supriik_'s guide ("How to find every hidden camera and rogue device in your apartment with Claude", X article `2114470024840704001`, 2026-10-25; local Markdown copy: `/home/ubuntu/reports/supriik-hidden-camera-guide.md`).

A camera has to join the WiFi to upload — so it shows up as a device. Scan only a network you are allowed to use (own home, rental, hotel room).

## Steps

1. **List every device.** Find your subnet (`ip addr` / `ipconfig`), then `nmap -sn 192.168.1.0/24`. In a 2-room flat expect router + phones + laptop + maybe TV/speaker; name each or flag it.
2. **Read the MAC.** The first half of a MAC is the vendor (OUIs like Hikvision, Dahua, generic Shenzhen IoT show up as `nmap`'s vendor line). Unknown vendor + can't name the device = suspicious.
3. **Hunt open ports.** `nmap -sV -p 80,554,8000,8080,8554,37777 <ip>` — `554/tcp rtsp` is the biggest red flag (live video stream); `80/8000/8080` an admin page; `8554`/`37777` camera-style services.
4. **Traffic pattern.** Constant upload, even when the flat is empty (e.g. ~15 MB/min 24×7), = camera. A doorbell wakes only on motion.
5. **Map to the floor plan.** Give a rough floor plan + per-device signal strength (walk with a phone watching WiFi bars) → the room/corner where the device sits.
6. **Physical check** where the map points: lights off + phone camera (some lenses glow in IR); pinholes on smoke detectors, clocks, chargers, air purifiers, picture frames facing bed/shower; a device that is warm while "off"; clear line of sight + nearby power.
7. **If found:** photograph in place first (don't unplug if you need proof), cover the lens (sticker/sock), screenshot the nmap output, then report (police / Airbnb / hotel — hidden cameras in private spaces are banned).

## Rules / limits

- Finds **devices**, not who placed them; one clean scan doesn't keep the place clean — re-scan every new room/rental.
- No RF detector or thermal camera needed: `nmap` + a laptop.
