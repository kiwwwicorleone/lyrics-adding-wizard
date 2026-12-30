# fetch_lrc_drop - lyrics-adding-wizard

Lehký Python skript pro hromadné stahování textů písní z [LRCLIB](https://lrclib.net/) a jejich ukládání jako UTF-8 `.lrc` souborů přímo vedle hudebních skladeb – bez zásahu do samotných audio souborů, ID3/FLAC tagů nebo názvů složek.

Navržen je pro rozsáhlé knihovny, kde názvy alb obsahují prefixy nebo roky vydání (např. `[1987][§] Bad` nebo `[§][2014] Název alba`), které běžným nástrojům komplikují automatické párování.

## Jak skript funguje

1. **Rekurzivní průchod složek:** Projede zadaný adresář i všechny podsložky a vyhledá soubory s příponami `.mp3`, `.flac`, `.m4a`, `.ogg`, `.opus`, `.wav` a `.aiff`.
2. **Kontrola existujících textů:** Pokud už vedle skladby existuje `.lrc` soubor, přeskočí ji.
3. **Načtení metadat:** Z každého souboru přečte `artist` / `albumartist`, `title`, `album` a délku skladby (`duration`) přes `mutagen`.
4. **Čištění názvu alba (`clean_album`):** Před dotazem na API odstraní úvodní bloky v hranatých závorkách (např. `[1987][§]`), prefixy typu `YYYY - ` i koncové `(YYYY)` / `[YYYY]`.
5. **Dvoufázové hledání v LRCLIB:**
   - Nejprve zkouší přesný endpoint `/api/get` (interpret, název skladby, zaokrouhlená délka a očištěné album).
   - Při neúspěchu padá na `/api/search` podle interpreta a názvu a vybírá shodu nejbližší délce skladby (s tolerancí ±6 s).
6. **Zápis `.lrc`:** Upřednostňuje synchronizované texty (`syncedLyrics`), případně vezme nesynchronizované (`plainLyrics`), a uloží je v kódování UTF-8.
7. **Zpracování cest z drag & drop:** Odstraní vnější uvozovky i zpětná lomítka, která při přetažení složky vkládá správce souborů (např. `\ `, `\[`, `\]`).

## Výstup v konzoli

- `[OK]` – Text byl uložen do `<skladba>.lrc`.
- `[MISS]` – V LRCLIB nebyl nalezen odpovídající text.
- `[SKIP/TAGS]` – Chybí metadata interpreta nebo názvu skladby.
- `[SKIP/NOINFO]` – Nepodařilo se načíst délku nebo metadata souboru.
- `[ERR]` – Neočekávaná chyba čtení, sítě nebo zápisu.

Na konci běhu vypíše souhrnný přehled zpracovaných souborů, uložených `.lrc`, přeskočených duplicit i nenalezených skladeb.



## Vše může jet v dočasném prostředí

```
mkdir -p ~/lrc_tool && cd ~/lrc_tool
python3 -m venv .venv
source .venv/bin/activate
pip install mutagen requests
```

pro běh stačí spustit
```
python3 ~/lrc_tool/fetch_lrc_drop.py
```
pro ukončení pak jednoduše
```
deactivate
rm -rf ~/lrc_tool
```
