# AIO Player

A player for the episodes you saved with AIO Downloader. It plays files that are already on your
computer. It does not download anything or sign in to the Club.

This is a fan project. It is not made or endorsed by Focus on the Family.

## Screenshots

![The library](screenshots/library.jpg)

![An album page](screenshots/album.jpg)

![Audiobooks](screenshots/audiobooks.jpg)

![The expanded player with Up Next](screenshots/player.jpg)

![Themes](screenshots/themes.jpg)

![Listening stats (sample numbers)](screenshots/stats.jpg)

## What you need

- Python 3.10 or newer (on Windows, tick **Add python.exe to PATH** during install)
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

- Library sorted into Albums, Club Seasons, Audiobooks, Series & Story Arcs, Collections, and Playlists and other folders, with one tidy name per album however the files are tagged
- Buttons at the top of the library show one section at a time
- Sagas and series play in episode order
- Audiobooks get one card per book, with the time left; **Show as a list** lines them up in order
- Search by title or number
- Play, pause, back and forward 30 seconds, previous, next, speed and volume
- An expanded player with the cover and the Up Next queue (click the cover in the bottom bar)
- Up Next queue: play next, drag to reorder, autoplay, continuous play, remove completed
- Playlists you can reorder by dragging, including opening and saving `.aiopl` files
- If an opened `.aiopl` playlist has episodes you don't have, it lists them and points you to
  [AIO Downloader](https://github.com/davk-418/adventures-in-odyssey-downloader) (choose **Don't show this message again** to turn this off)
- With the AIO Downloader folder set (**Folders**, box 3), missing episodes open straight in the downloader:
  from a playlist, or from **Get the missing episodes** on an album, season or series page (downloads go to your episode folder; needs downloader 9.8 or newer)
- Listening stats by day, week, month and year: time listened, episodes finished and most played
- Light, dark or match-system themes in several colors or your own, and an optional cover glow
- **About this episode** shows its description (in the expanded player and each episode's menu)
- Text can be selected and copied
- Shrink the Up Next side of the expanded player, and clear "Continue listening"
- Favorites, your own star ratings, "listened" marks and resume where you stopped

Each episode's **...** button has play next, About this episode, add to Up Next, add to a playlist,
favorite, mark as listened and your rating.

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

Characters and crew are not shown.

The included episode list is updated with new versions of the player. For episodes newer than that, run
**Update from the Club** in AIO Downloader, choose its `app/catalog.json` under **A different catalog**,
and press **Read the folder again**.

## Linux note

The Linux window cannot play M4A or M4B files. Use `bash linux/start.sh --browser` for those.
MP3 and Opus play either way.
