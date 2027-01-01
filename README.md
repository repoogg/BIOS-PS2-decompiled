# PS2 BIOS Lab

Tools and notes for studying how the PlayStation 2 BIOS is organized, and for re-theming **your own dump** for use in an emulator.

> **Educational purposes only.** This project is not affiliated with or endorsed by Sony. It contains no BIOS, firmware or Sony assets. Do not upload or share BIOS dumps, original or modified.

## What it does
- Lists the modules inside the ROM
- Unpacks textures, icons, fonts, sounds and the menu
- Builds a themed copy (`crystal` or `eclipse`) with a custom opening title

This is unpacking and data patching, **not** a source-code decompilation.

## Quick start
```bash
pip install -r requirements.txt
python ps2bios.py list bios.bin
python ps2bios.py extract bios.bin -o extracted
python ps2bios.py theme bios.bin --theme crystal -o themed.bin
```
Read the [tutorial](docs/TUTORIAL.md) and try the [AI prompt](Prompts/example-prompt.md).

## Status
Experimental. Only the v2.00 USA layout (2004-06-14) is supported. Output is checked by unpacking it again, which does not guarantee it renders correctly in every emulator.
