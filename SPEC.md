# SiteCapture: spec

Last updated: 2026-12-28

## Purpose

A desktop app that saves whole websites, with their pictures, videos and documents, so they can be read offline.

## Status

Working. Last changed on 21 October 2026; the first release was version 1.0.0. Whether it is in regular use is unknown.

## What it does

- Copies a website's pages and files into folders on the PC or Mac.
- Downloads embedded videos and links the saved pages to them.
- Fixes links, menus and buttons so pages work without the internet.
- Signs in with a form or imported cookies.
- Keeps projects, resumes after a stop and shows progress.
- Removes personal details from saved pages by default.

## How it works

- A Python desktop app: `main.py` is the window and `scraper.py` does the copying.
- `yt-dlp` downloads videos. `fix_links.py`, `build_media_map.py`, `check_links.py` and `strip_pii.py` tidy up afterwards.
- `ai_assistant.py` can ask Claude to suggest settings. That is optional and needs a key.
- It is based on the open-source website-downloader by PKHarsimran.
- Cookies and keys stay on the PC and must never be committed.

## Updating and releasing

- Install with `setup.bat` and start with `run.bat`.
- `build.bat` and `build_mac.sh` build the apps, and `installer.iss` the Windows installer. The default branch is `master`.

## Known limits

- Use it only on sites you own or are allowed to copy.
- Sites that rely heavily on scripts may not work fully offline.
- There are no automated tests.

## What's next

Not recorded in the repository.
