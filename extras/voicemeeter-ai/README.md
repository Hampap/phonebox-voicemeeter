# Voicemeeter AI pro PhoneBox

Telefon ukazuje vstupy a výstupy běžícího Voicemeeteru, jejich názvy, polohu posuvníků v dB a ztlumení. Převodník sám najde nainstalovanou Remote DLL na Windows a přečte rozložení mixu. Každých pět sekund aktualizuje kanály i jejich názvy. Zobrazení funguje i při vypnuté Ollamě.

## Aktualizace z verze 1.0

Ve starém okně převodníku stiskni **Ctrl+C**. Rozbal nový balíček do vlastní složky. V PhoneBoxu aktualizuj plugin vnitřním ZIPem podle kroku 2 níže a znovu jej zapni. Widget už umístěný na stránce můžeš použít dál. Spusť nový převodník podle kroku 3.

## První spuštění na Windows

1. Spusť **Voicemeeter** a **PhoneBox Agent** (verze 0.11.5 nebo novější). Rozbal celý stažený distribuční archiv do složky. Soubor `voicemeeter-ai.zip` uvnitř ponech zabalený.
2. Na PC otevři nastavení PhoneBoxu, obvykle `http://127.0.0.1:8765`. V **Systém → Pluginy → Nainstalovat ze souboru .zip…** vyber vnitřní `voicemeeter-ai.zip`, potvrď a zapni **Voicemeeter AI**. Ve **Stránky** přidej stejnojmenný widget na aktivní stránku a ulož ji. Na telefonu otevři spárovaný panel (Android 10+ s podporovaným WebView, případně panel v prohlížeči).
3. Na stejném PC jako Voicemeeter dvakrát klikni na **Spustit-Voicemeeter-AI.cmd**. Potřebuješ Python 3. Okno nech otevřené. Vypíše rozpoznanou edici a seznam vstupů a výstupů. Pokud Voicemeeter spustíš později, převodník připojení sám zopakuje.
4. Pohni ve Voicemeeteru jedním posuvníkem. Do několika sekund se hodnota stejného kanálu změní na telefonu. Přepínač **Mute** u něj zobrazí stav **Ztlumeno**. Pro ruční ovládání mixu nabízí PhoneBox samostatný widget **Externí mixér** s přiřazeními Control Decku.

## Co sken zobrazuje

- **Vstupy** jsou jednotlivé kanály mixéru včetně virtuálních vstupů VAIO, AUX a VAIO3 podle edice.
- **Výstupy** jsou výstupní sběrnice mixéru. Standard má A a B, Banana má A1–A3 a B1–B2, Potato má A1–A5 a B1–B3.
- U fyzického kanálu převodník přečte také přiřazené zařízení, pokud jeho název ovladač poskytne. Zobrazí vlastní název kanálu, název zařízení nebo označení pozice. Součástí rozložení jsou i dosud nepřiřazené kanály.

## Volitelné AI rady

Spusť Ollamu pro Windows a jednou v PowerShellu stáhni lokální model příkazem `ollama pull qwen2.5:3b`. Převodník si během používání sám vyžádá radu v češtině. Když model není dostupný, widget dál zobrazuje údaje z mixéru.

## Další nastavení

Příkazy můžeš zadat v PowerShellu otevřeném v rozbalené složce. `py -3 bridge.py --port 8767` použije jiný port PhoneBoxu. Parametr `--language en` zapne angličtinu pro AI. Pro nestandardní instalaci lze zadat `--dll "D:\Audio\Voicemeeter\VoicemeeterRemote64.dll"`. Použij DLL odpovídající bitové šířce Pythonu. K původnímu čtení ručně vybraných ovladačů se přepneš pomocí `--control-deck`. Mimo Windows se používá režim Control Deck.

## Co se přenáší

Převodník čte místní Voicemeeter Remote API. Názvy kanálů, názvy přiřazených zařízení, pozice, hodnoty a stav ztlumení předá lokálnímu modelu v Ollamě na `127.0.0.1:11434`, pokud je dostupný. Tyto údaje a radu publikuje pod klíčem `voicemeeter-ai.mix` ve svém místním PhoneBoxu s platností 30 sekund. PhoneBox je uloží do své mezipaměti a zpřístupní spárovaným panelům. Převodník nenahrává zvuk, nemění mix a nezapisuje do nastavení Control Decku.
