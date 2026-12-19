# Ovladač Voicemeeteru pro PhoneBox

Samostatná stránka **Voicemeeter** na telefonu obsahuje posuvníky hlasitosti, přepínače **Mute** pro každý vstup a výstup a tlačítko **Restart Audio Engine**. Tlačítko na okamžik přeruší zvuk a znovu spustí zvukový engine. Ovladač pracuje lokálně přes Voicemeeter Remote API a PhoneBox. Potřebuješ Python 3, Voicemeeter na Windows a PhoneBox Agent (ověřeno s 0.11.7).

## Instalace a aktualizace

1. Pokud běží starý převodník, ukonči ho v jeho okně pomocí **Ctrl+C**. Rozbal nový distribuční ZIP do složky, kterou ponecháš na PC.
2. V místním nastavení PhoneBoxu otevři **Systém → Pluginy → Nainstalovat ze souboru .zip…**. Vyber vnitřní soubor **voicemeeter.zip**, potvrď aktualizaci nebo instalaci a zapni **Voicemeeter**. Identifikátor pluginu zůstává stejný kvůli aktualizacím.
3. Na stejném PC spusť Voicemeeter a dvojklikem **Spustit-Voicemeeter.cmd**. Nech okno otevřené. Po aktivaci pluginu převodník automaticky přidá stránku do **Stránky**. Na telefonu na ni přejeď. Pokud má telefon vlastní výběr stránek, přidej **Voicemeeter** do tohoto výběru v nastavení telefonu v PhoneBoxu.
4. Najdi například **Výstupy → A2**. Posuvník nastaví gain sběrnice v dB. **0 dB** nad posuvníkem obnoví jednotkové zesílení pouze tohoto kanálu. **Mute** samostatně přepíná ztlumení. Klepnutím na symbol pod označením kanálu vybereš ikonu; PhoneBox ji uchová pod klíčem daného vstupu či výstupu. Další kanály zobrazíš posunutím řady do strany. Změnu ověříš přímo v mixéru na PC.

## Jak se stránka vytváří

Převodník používá místní port PhoneBoxu (obvykle 8765). Po zapnutí pluginu přidá stránku se živým přehledem. Jakmile rozpozná Standard, Banana nebo Potato, přidá na stránku dva panely se svislými posuvníky, přiřazení pro gain a mute a místního zástupce pro restart enginu. Využije již existující shodná přiřazení. Aktuální hodnoty a názvy zařízení posílá do PhoneBoxu pod klíčem `voicemeeter-ai.mix` s platností 30 sekund. Při souběžné úpravě nastavení zopakuje zápis nad aktuální verzí.

Stránka, přiřazení a zástupce zůstanou v nastavení PhoneBoxu i po vypnutí pluginu. Pro úplné odebrání ukonči převodník, odeber stránku a plugin, vygenerované zástupce vm-bank-*, nově vytvořená přiřazení v Control Decku a zástupce **Restart Audio Engine**. Převodník nemění výchozí stránku ani seznam stránek vybraných pro jednotlivé telefony.

Pro vlastní port lze v rozbalené složce spustit `py -3 bridge.py --port 8767`. Volba `--dll` přijímá cestu k nainstalované knihovně Voicemeeter Remote odpovídající bitové šířce Pythonu. Nativní ovladače PhoneBoxu používají 64bitovou DLL. Při potížích ověř cestu v **Control Deck → Volitelné audio integrace**. Volba `--control-deck` ponechává čtení uživatelských přiřazení bez skenování a automatického přidání ovladačů.
