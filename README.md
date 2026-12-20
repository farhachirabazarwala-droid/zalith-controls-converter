# Zalith Controls Converter

Convert your **PojavLauncher / MojoLauncher / Hyper Launcher** Minecraft control
layout into **Zalith Launcher 2** format — same buttons, same positions, same
sizes, no rebuilding your claw layout by hand.

Zalith can't import Pojav-style layouts directly, so switching launchers used
to mean re-placing every button from scratch. This tool does it in one command.

## Usage

```bash
python3 convert.py mycontrols.json --name "Crystal PvP"
```

That writes `Crystal-PvP-Zalith2.json`. Import it in Zalith Launcher 2:
**Settings → Control list → Import**, then select the layout.

Options:

| Flag | Meaning |
|---|---|
| `-o FILE` | Output filename |
| `--name NAME` | Layout name shown in Zalith |
| `--author NAME` | Author shown in Zalith |
| `--width DP` / `--height DP` | Your landscape screen size in dp (default 914×411, a 2400×1080 phone) |

No dependencies — just Python 3.8+.

## What it preserves

- Every button: name, position, size, opacity, toggle state
- Multi-key buttons (e.g. hotbar slot + right-click crystal/anchor buttons,
  `F3+B` hitboxes, `Ctrl+Q` drop)
- Mouse buttons (PRI/SEC), keyboard button, mouse-toggle, scroll buttons
- Joystick position and size

## Two bugs it deliberately avoids

1. **Dead SEC button** — Zalith silently filters out buttons that are both
   *penetrable* (pass-through) and *swipple*, which kills right-click buttons
   converted naively. Converted buttons are never penetrable.
2. **Joystick sprint-lock** — the joystick is plain WASD. No forward-lock,
   no toggle sprint appearing out of nowhere.

## Example

`examples/sample-pojav-layout.json` is a small Pojav-style layout. Convert it:

```bash
python3 convert.py examples/sample-pojav-layout.json --name "Sample"
```

## Tests

```bash
python3 -m unittest discover tests
```

## License

MIT — do whatever you want with it. Layouts you convert are yours.
