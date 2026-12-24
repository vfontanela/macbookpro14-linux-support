# Touch Bar menu for T1Bridge

Settings for the Touch Bar that [touchid/](../touchid/) sets up. Run `touchbar`
as your normal user:

| Setting | Choices |
|---|---|
| Main row | brightness buttons, or F1 to F12 |
| Fn key | shows the other row while held, or switches the row with each press |
| Buttons | display brightness, keyboard light, and a button at the right end that switches the row |
| Screen pop-up | a square with the brightness level on the text console (off by default, asks for sudo) |

Changes apply at once. `Esc` is always shown.

## Install

Needs `t1bridge` from [touchid/](../touchid/).

```bash
sudo apt install ./t1bridge-touchbar-menu_1.0-1_amd64.deb
touchbar
```

The first change points `~/.config/t1bridge/renderer` to this package's
renderer, as [T1Bridge's interface](https://github.com/standardagents/t1bridge/blob/v0.1.12/docs/interfaces.md)
allows. An existing file there is kept as `renderer.old`. Settings are in
`~/.config/t1bridge/bar.conf`.

To go back, delete `~/.config/t1bridge/renderer` and run
`systemctl --user restart t1-touchbar`. If the package is removed, T1Bridge
uses its own renderer again.

## What it is made of

- `renderer.patch`: the change to T1Bridge's built-in renderer (0.1.12, the
  commit pinned in [touchid/UPSTREAM.md](../touchid/UPSTREAM.md)). MIT, as
  upstream.
- `touchbar`: the menu, a shell script using `whiptail`.
- `touchbar-level.py`: the square. It reads the brightness from sysfs and draws
  on `/dev/fb0`. Its service runs as a temporary user with access to the
  framebuffer only. With a desktop running it is not visible.

## Limits

- Volume and media buttons are not offered: T1Bridge needs a desktop provider
  for them.
- T1Bridge 0.1.12 keeps the Touch Bar dark on a text console login, see
  [t1bridge#83](https://github.com/standardagents/t1bridge/issues/83).

## Build

```bash
bash touchbar-menu/build.sh OUTDIR
```

License: MIT, the same as T1Bridge (its `LICENSE` is installed with the package).
