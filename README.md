<p align="center"><img src="docs/images/cover.jpg" alt="Call of Duty: World at War українською" width="100%"></p>

# Call of Duty: World at War українською

Повна українська локалізація Call of Duty: World at War для ПК.

**Версія:** 1.1.1  
**Гра:** 1.7, будь-яке видання  
**Автор:** Stepovyk

**[Завантажити інсталятор](../../releases/latest)**

Усі мої переклади: [stepovyk.github.io](https://stepovyk.github.io)  
Новини: [Telegram](https://t.me/stepovyk_ua)

[English below](#english)

## Що перекладено

- **Увесь текст гри.** Меню й налаштування, кампанія (субтитри, завдання, підказки, вступи до місій, цитати після загибелі), зомбі, кооператив, мультиплеєр, випробування, титри й системні вікна Windows. Понад 9 600 рядків.
- **Нові шрифти.** Усі шрифти гри перемальовано з повною кирилицею (і, ї, є, ґ, апостроф, «лапки»), рівні й чіткі навіть на великих екранах.
- **Жива мова.** Переклад пройшов окрему редактуру: військова лексика, звертання в кличному відмінку, природні репліки, а не дослівщина.

Голос і відеоролики лишаються англійськими, з українськими субтитрами.

## Як це виглядає

<p>
<img src="docs/images/screen-01.jpg" width="49%" alt="Головне меню">
<img src="docs/images/screen-02.jpg" width="49%" alt="Субтитри в кампанії">
<img src="docs/images/screen-04.jpg" width="49%" alt="Вибір місії">
<img src="docs/images/screen-05.jpg" width="49%" alt="Налаштування">
<img src="docs/images/screen-07.jpg" width="49%" alt="Мультиплеєр">
<img src="docs/images/screen-06.jpg" width="49%" alt="Зомбі">
</p>

## Встановлення

1. Завантажте `WaW-Ukrainian-1.1.1.zip` з [Releases](../../releases/latest) і розпакуйте.
2. Закрийте гру й запустіть `WaW-Ukrainian-Setup.cmd`. Якщо Windows спитає, чи запускати файл, натисніть «Запустити».
3. Перевірте теку гри (ту, де лежить `CoDWaW.exe`) і натисніть **«Встановити»**.

Щоб повернути англійську, запустіть інсталятор ще раз і натисніть **«Видалити»**.

Потрібна гра версії 1.7 з англійською мовою: Steam, диск, CB Launcher чи Plutonium. Exe гри інсталятор не чіпає, тож підходить будь-яка збірка. Він не містить файлів гри: акуратно змінює лише ваші власні архіви, перевіряє їх перед змінами й уміє все повернути назад. Це звичайний відкритий скрипт PowerShell (`WaW-Ukrainian.ps1`), його можна прочитати будь-яким редактором.

Граєте через Plutonium чи CB Launcher? Не запускайте там перевірку файлів гри: вона поверне англійську. Якщо таке сталося, просто встановіть переклад ще раз. Файл патча 1.7 (`patch.ff`) лишається оригінальним, бо Plutonium перевіряє саме його, тож кілька назв із нього (зомбі-карти з доповнень, покращена зброя, позивні мультиплеєра) – англійською.

Стояла версія 1.0? Спершу видаліть її старим інсталятором, а тоді встановіть нову. Версію 1.1.0 видаляти не треба: просто встановіть нову поверх неї.

## Підтримати

Переклад безкоштовний. Якщо хочете, щоб українською заговорили й інші частини Call of Duty, підтримайте роботу:

- **Monobank:** https://send.monobank.ua/jar/8aeC9dGFrn
- **Приват24:** https://www.privat24.ua/send/kkyqm

Новини, питання й нові переклади – у Telegram: [t.me/stepovyk_ua](https://t.me/stepovyk_ua). Помилку в перекладі можна надіслати і через [Issues](../../issues).

## Для розробників

```
python tools/build.py          # зібрати локалізацію з оригінальних файлів гри
python tools/install.py        # поставити в гру (оригінали зберігаються в backup/)
python tools/make_release.py   # зібрати інсталятор для гравців
```

Переклад лежить у `data/uk/*.json`, правила перекладу й глосарій – у `docs/guide.md` і `data/glossary.json`. Шрифти будує `tools/build_fonts.py`, рядки в архівах гри на місці англійських переписує `tools/relink.py`.

---

## English

A complete Ukrainian localization of Call of Duty: World at War (PC, v1.7): menus, campaign subtitles and objectives, Nazi Zombies, co-op, multiplayer, credits and Windows dialogs, with redrawn game fonts that include full Cyrillic. Voice-over stays English with Ukrainian subtitles.

**Install:** download `WaW-Ukrainian-1.1.1.zip` from [Releases](../../releases/latest), unpack it, close the game, run `WaW-Ukrainian-Setup.cmd`, pick the game folder and press «Встановити» (Install). Press «Видалити» (Remove) to restore English. Works with any v1.7 copy: Steam, retail, CB Launcher or Plutonium – the game executable is not touched. The installer is a plain, readable PowerShell script that ships no game files: it patches your own fastfiles in place, verifies them first and can revert every change. Plutonium / CB Launcher users: a game file verification restores English, just install again afterwards. `patch.ff` is left untouched because Plutonium checks it, so a few names from it (DLC zombie maps, upgraded weapons, multiplayer callsigns) stay English. Remove v1.0 with its own installer before installing this one; v1.1.0 can be updated in place.

More Ukrainian translations: [stepovyk.github.io](https://stepovyk.github.io)  
News: [Telegram](https://t.me/stepovyk_ua)

Unofficial fan project, not affiliated with Activision or Treyarch. Code and translation – MIT, see [LICENSE](LICENSE).
