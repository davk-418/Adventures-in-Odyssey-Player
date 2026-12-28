# AIO Player

A player for the episodes you saved with AIO Downloader. It plays files that are already on your
computer. It does not download anything or sign in to the Club.

This is a fan project. It is not made or endorsed by Focus on the Family.

## Screenshots

![An album page](screenshots/album.jpg)

![The expanded player with Up Next](screenshots/player.jpg)

![The expanded player with cover glow](screenshots/cover-glow.jpg)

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

- Library sorted into Albums, Club Seasons, Audiobooks, Series & Story Arcs, Collections and other folders, with one tidy name per album however the files are tagged
- Search by title or number
- Play, pause, back and forward 30 seconds, previous, next, speed and volume
- An expanded player with the cover and the Up Next queue (click the cover in the bottom bar)
- Up Next queue: play next, drag to reorder, autoplay, continuous play, remove completed
- Playlists you can reorder by dragging, including opening and saving `.aiopl` files
- Listening stats by day, week, month and year: time listened, episodes finished and most played
- Light, dark or match-system themes in several colors or your own, and an optional cover glow
- "About this episode" shows its description
- Text can be selected and copied
- Shrink the Up Next side of the expanded player, and clear "Continue listening"
- Favorites, your own star ratings, "listened" marks and resume where you stopped

Each episode's **...** button has play next, add to a playlist, rating and mark as listened.

| Key | Does |
|---|---|
| Space | play or pause |
| Left / Right | back or forward 10 seconds |
| / | search |
| Esc | close the player view or clear the search |

Your history, stats and playlists are kept in your user folder, not in the program folder, so installing a
new version keeps them. That folder is `%APPDATA%\AIO Player` on Windows,
`~/Library/Application Support/AIO Player` on Mac and `~/.local/share/AIO Player` on Linux.
Your files and history are not sent anywhere. When you are online, two things come from the Club:
cover pictures, and an episode's description when you ask for it (no sign-in is used).

Characters and crew are not shown. Series are recognized once your catalog has been updated with
AIO Downloader's **Update from the Club**.

## Linux note

The Linux window cannot play M4A or M4B files. Use `bash linux/start.sh --browser` for those.
MP3 and Opus play either way.
