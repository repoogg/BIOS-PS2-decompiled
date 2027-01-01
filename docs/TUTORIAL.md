# How it works

## 1. ROMDIR
The 4 MB ROM is a flat file system. A table of 16-byte records (name: 10 bytes, extra-info size: 2, file size: 4) starts at the `RESET` entry. Files are stored in order, aligned to 16 bytes.

## 2. Nested images
`TEXIMAGE`, `ICOIMAGE`, `FNTIMAGE` and `SNDIMAGE` are ROMDIR images themselves.

## 3. Compression
An LZ scheme: a 4-byte little-endian output size, then groups of up to 30 tokens. Each group starts with a 32-bit big-endian descriptor. Its top bits mark literal (0) or match (1); its low 2 bits (`n`) set the offset/length split of the 16-bit match word.

## 4. Assets
| Entry | Content | Format |
|---|---|---|
| `TEXOSCE` | Opening company name | 512x64, 8-bit gray |
| `TEXOPNG*` | "Insert disc" messages | 256x128, 8-bit gray |
| `TEXOFOG*`, `TEXOFLAR`, `TEXOREF`, `TEXOWAL0` | Effects and wall | TIM, 15-bit color |
| `ICOB*` | 3D browser icons | Vertex colors are editable |

## 5. Menu text
The packed menu starts at offset `0xD80` of the `OSDSYS` code segment. Strings are null-terminated. Accented letters use a custom `0x87`-prefixed code, not UTF-8. A replacement must fit in the original slot.

## 6. Rules for patching
Never change the ROM size. Each repacked file must fit in its original space.

## 7. Testing in an emulator
Select the themed file as BIOS, disable fast boot, restart the emulator and do not load old save states. Keep your original dump.
