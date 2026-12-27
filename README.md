# AIO Player

A player for the episodes you saved with AIO Downloader. It plays files that are already on your
computer. It does not download anything or sign in to the Club.

This is a fan project. It is not made or endorsed by Focus on the Family.

## What you need

- Python 3.10 or newer
- A folder with your downloaded episodes (subfolders are included)

## Set up and start

| | Set up once | Start |
|---|---|---|
| Windows | double-click `Setup (run once).bat` | double-click `AIO Player.pyw` |
| Linux | `bash linux/setup.sh` | `bash linux/start.sh` |
| Mac | `bash mac/setup.sh` | `bash mac/start.sh` |

The first time, choose your episode folder, then press **Read the folder**.
A large library can take a while the first time; later starts only read new or changed files.
Add new downloads with **Read the folder again** under **Folders**.

## What it does

- Library grouped by album, Club season and series, with cover art from your files
- Search by title or number
- Play, pause, back and forward 30 seconds, previous, next, speed and volume
- A large player view with the cover and the Up Next queue (click the cover in the bottom bar)
- Up Next queue: play next, drag to reorder, autoplay, continuous play, remove completed
- Playlists you can reorder by dragging, including opening and saving `.aiopl` files
- Favorites, your own star ratings, "listened" marks and resume where you stopped

Each episode's **...** button has play next, add to a playlist, rating and mark as listened.

| Key | Does |
|---|---|
| Space | play or pause |
| Left / Right | back or forward 10 seconds |
| / | search |
| Esc | close the player view or clear the search |

Everything is kept in the `data` folder next to the program (your lists and positions are in
`library.json`; keep that file if you move the program). Nothing is sent anywhere. The one
exception: if a file has no cover inside it, the cover is loaded from the web address in the catalog.

Episode descriptions, characters and crew are not shown, because the catalog does not include them.

## Linux note

The Linux window cannot play M4A or M4B files. Use `bash linux/start.sh --browser` for those.
MP3 and Opus play either way.
