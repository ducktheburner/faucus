<p align="center"><img src="faucus.png" width="128" alt="FAUCUS logo"></p>

# FAUCUS

A small Linux app that locks your keyboard and mouse for a set time, so you
can stay on one thing (a lecture, a video, a document). While locked, only a
few keys work (by default Space and the arrow keys, for pause and seek).
The mouse is fully blocked.

Built for Arch Linux. The lock reads input devices directly (evdev) instead
of talking to a window system, so it does not depend on X11 or Wayland.

## Install

You need `git` and `base-devel` (for `makepkg`):

```
sudo pacman -S --needed git base-devel
```

Then:

```
git clone https://github.com/ducktheburner/faucus.git
cd faucus
makepkg -si
```

This installs the dependencies (`python-evdev`, `tk`), the `faucus` command
and an app-menu entry, and enables the `uinput` kernel module.

Uninstall: `sudo pacman -Rns faucus`

## Use

Open **FAUCUS** from your app menu, or run `faucus`.

1. Enter the minutes to lock and a countdown length.
2. Press **Start focus** and enter your sudo password (needed to grab the
   input devices; it is only passed to `sudo` and never stored).
3. During the countdown, open the window you want and click it.
4. When the countdown ends the lock starts and a small timer appears in the
   top-right corner.

## Emergency exit

Hold **Left Ctrl + Left Alt + Esc for 10 seconds** to release everything.

If the keyboard is ever unresponsive, SSH in from another device and run:

```
sudo pkill -f faucus
```

Always try a 1-minute session first.

## Configuration

On first run `~/.config/faucus/config.json` is created:

```
{
  "minutes": 60,
  "countdown": 10,
  "allowed_keys": ["KEY_SPACE", "KEY_LEFT", "KEY_RIGHT", "KEY_UP", "KEY_DOWN"],
  "exit_hold_seconds": 10
}
```

Add key names such as `KEY_F` (fullscreen) or `KEY_J` / `KEY_L` (YouTube
skip) to `allowed_keys`.

## Tested on

| Desktop | Status |
|---|---|
| KDE Plasma (Wayland) | Works |
| Hyprland | Works |
| niri | Known issue: the countdown and timer open fullscreen instead of as small boxes |

## Known limitations

- Workspace and window switching are blocked while locked (planned: strict
  and free-navigation modes for Hyprland, niri and KDE).
- On niri, the countdown and timer windows open fullscreen instead of as
  small overlay boxes. KDE and Hyprland are fine.
- Anyone with root can bypass the lock. It is a self-discipline tool, not a
  security tool.

## License

MIT
