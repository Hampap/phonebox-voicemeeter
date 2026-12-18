# Voicemeeter AI pro PhoneBox

Widget na telefonu zobrazí aktuální polohu faderů, stav přepínačů a jednu radu v češtině od modelu Qwen. Například u špatně slyšitelného mikrofonu může upozornit na zapnuté ztlumení. Hodnoty čte z povolených přiřazení ve Voicemeeteru přes PhoneBox Control Deck. Zobrazené dB udávají polohu faderu. Plugin nenahrává zvuk ani nepřestavuje mix.

## Instalace na Windows

Potřebuješ spuštěný **Voicemeeter**, **PhoneBox Agent** s podporou pluginů na panelu (od 0.11.5), **Python 3** a **Ollamu** pro Windows. Python používá pouze standardní knihovnu. Na telefonu použij odpovídající verzi aplikace PhoneBox na Androidu 10 nebo novějším s podporovaným WebView, případně spárovaný panel v prohlížeči.

1. Rozbal distribuční balíček. Na počítači otevři nastavení PhoneBoxu (ve výchozím nastavení na `http://127.0.0.1:8765`). V **Plugins** vyber soubor `voicemeeter-ai.zip`, potvrď instalaci a zapni **Voicemeeter AI**. Pokud pracuješ přímo ze zdrojového kódu, v témže dialogu můžeš vybrat složku `voicemeeter-ai` obsahující `plugin.json`.
2. V **Pages / Stránky** přidej na aktivní stránku widget **Voicemeeter AI** z kategorie **Plugins** a ulož rozložení.
3. V nastavení **Control Deck → Volitelné audio integrace** nastav cestu k souboru `VoicemeeterRemote64.dll` ze své instalace Voicemeeteru. Obvyklá cesta je `C:\Program Files (x86)\VB\Voicemeeter\VoicemeeterRemote64.dll`.
4. V **Přiřazení ovládacích prvků** přidej a povol požadované ovladače podle tabulky níže. Ulož nastavení. Plugin použije i již existující povolená přiřazení.
5. Spusť Ollamu. V PowerShellu jednou stáhni lokální model příkazem `ollama pull qwen2.5:3b`. Poté v rozbalené složce spusť `py -3 bridge.py`. Pokud máš Python v systému jako `python`, použij `python bridge.py`. Okno nech během používání otevřené. Ukončíš ho pomocí **Ctrl+C**.

| Název ovladače | Druh | Cíl ve Voicemeeteru |
| --- | --- | --- |
| Mikrofon · zesílení | `mixer` | `Strip[0].Gain` |
| Mikrofon · ztlumení | `mixer-mute` | `Strip[0].Mute` |
| Mikrofon → B1 | `mixer-mute` | `Strip[0].B1` |

`Strip[0]` je první vstup. Zvol index odpovídající tvému mikrofonu. Název popisuje význam přepínače i pro AI, proto rozliš ztlumení od směrování B1. Pro ruční změny přímo z telefonu přidej vedle poradce vestavěný widget **External mixer**.

## První zkouška

Pohni ve Voicemeeteru faderem prvního vstupu. Během několika sekund se na telefonu má změnit údaj v dB. Po načtení modelu se objeví rada pro aktuální stav. Při další změně zmizí stará rada a nová se vygeneruje po krátké prodlevě. Jestli vidíš hodnoty a hlášku o nedostupné AI, ověř v `ollama list`, že máš `qwen2.5:3b`, a že Ollama běží. Jestli jsou všechny údaje nedostupné, ověř DLL, cíle přiřazení a zapnutý audio engine ve Voicemeeteru.

Při jiném portu PhoneBoxu spusť například `py -3 bridge.py --port 8767`. Výchozím jazykem rady je čeština. Angličtinu zapne `--language en`.

## Co se přenáší

Převodník na PC přibližně každých pět sekund čte místní rozhraní `/api/controls/state`. Vybere názvy, druh a hodnotu nejvýše 64 povolených přiřazení typu `mixer` a `mixer-mute`. Jen tyto údaje předá lokálnímu modelu v Ollamě na `127.0.0.1:11434`. Stejné údaje a radu zapíše do PhoneBoxu pod klíč `voicemeeter-ai.mix` s platností 30 sekund. PhoneBox ukládá přijatou hodnotu do vlastní mezipaměti a doručuje ji spárovaným panelům. Převodník si historii neukládá. Internet potřebuješ pro prvotní stažení programů a modelu.

K odebrání ukonči převodník a odeber widget a plugin v nastavení PhoneBoxu. Stažený model lze odebrat příkazem `ollama rm qwen2.5:3b`, pokud ho nepoužíváš jinde.
