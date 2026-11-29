# Сборка приватного тестового порта

**Язык:** [English](BUILDING.md) · Русский

Это руководство описывает сборку **приватного пакета для личного тестирования**
из файлов и инструментов, которые пользователь получает отдельно. Оно не
создаёт готовый публичный порт. Публичный ZIP содержит только пример лаунчера и
настроек и не запускается без файлов игры и runtime.

Перед началом прочитайте [`legal.md`](legal.md). Соглашение Steam запрещает
реверс-инжиниринг, декомпиляцию, получение исходного кода и модификацию
содержимого Steam без письменного согласия Valve, кроме случаев, когда это
разрешено применимым законодательством. Это техническое руководство не является
разрешением или юридической консультацией.

## 1. Компьютер и свободное место

Скрипты рассчитаны на Linux или WSL2 с Python 3, Git и Bash. Потребуется
достаточно места для копии игры, промежуточных текстур и результата сборки.
Зарезервируйте несколько гигабайт: готовый приватный ZIP занимает примерно
420 МБ, распакованный порт — около 500 МБ. Не собирайте проект в синхронизируемой
или общедоступной папке.

Команды ниже предполагают, что вы находитесь в корне чистого клона:

```bash
git clone https://github.com/FringillaKurtekov/holy-grail-port.git
cd holy-grail-port
```

Дополнительные Python-пакеты устанавливать не нужно: скрипты используют
стандартную библиотеку Python. Внешние программы из списка ниже всё равно
необходимы.

## 2. Необходимые файлы и программы

Храните проприетарные и полученные отдельно файлы вне отслеживаемой части
репозитория. Скрипт сборки ничего не скачивает.

| Входные данные | Требование | Для чего нужны |
| --- | --- | --- |
| Установленная игра | Ваша копия Steam, App ID `4435720`; проверенная сборка `26355069` | `data.win`, языковые JSON, музыка и видео |
| [UndertaleModCli](https://github.com/UnderminersTeam/UndertaleModTool/releases) | Использовалась версия `0.9.2.0`; исполняемый файл для хоста сборки | Применение скриптов изменения данных GameMaker |
| Runtime GameMaker для Android | ARM64 `libyoyo.so` версии `2024.14.x` (проверена `2024.14.1`); APK-обёртка или извлечённая библиотека из Release | Runtime в локальном игровом пакете |
| GMLoaderNext runner | ARM64-сборка, совместимая с обёрткой; рекомендуется собрать с патчем AAsset stream ниже | Запускает Android runner на устройстве |
| Библиотеки GMLoaderNext | `libm.so`, `libc++_shared.so`, `libcompiler_rt.so` из каталога `lib/arm64-v8a` | Слой совместимости Android |
| Видеоплагин FFmpeg для PortMaster | `libgmlvideo-ffmpeg.so`, совместимый с runner и устройством | Воспроизведение MP4-сцен |
| `astcenc` | Исполняемый файл для хоста сборки | Сжатие текстур игры в ASTC |

Проверенный плагин совпадает по SHA-256 и размеру (4 168 600 байт) с плагином
PortMaster для Deltarune. Сопроводительное уведомление указывает FFmpeg 4.4.5,
статическую линковку и LGPL-2.1-or-later. Для публикации приложите уведомления,
соответствующие исходники и материалы для перелинковки. См. [`legal.md`](legal.md).

### Сборка установочного пакета PortMaster

Сборщик создаёт один ZIP PortMaster с runner, runtime, инструментами подготовки
для консоли и уведомлениями, но без файлов игры. В runner должны быть включены
патчи AAsset stream и portable music; сборщик проверяет маркер portable music.
При необходимости извлеките `libyoyo.so`
из подходящей APK-обёртки:

```bash
unzip -p "/path/to/2024.14.x-wrapper.apk" lib/arm64-v8a/libyoyo.so \
  > local/libyoyo.so
```

Соберите self-contained UndertaleModCli для ARM64 из закреплённого upstream-тега:

```bash
bash scripts/build_utmt_arm64.sh "$ROOT/local/device-tools/utmt-linux-arm64"
```

Подготовьте остальные файлы сопровождающего: ARM64 NEON `astcenc`, ARM64 Info-ZIP
`zip` и каталог уведомлений с лицензиями GMLoaderNext,
UndertaleModCli, astcenc, Info-ZIP, .NET 10.0.15 и его зависимостей,
SDL_kitchensink и FFmpeg. Уведомления .NET и лицензию SDL_kitchensink проект
хранит в `licenses/third-party/`; сохраните их в пакете. Уведомления FFmpeg возьмите из
[PortMaster Deltarune](https://github.com/PortsMaster/PortMaster-New/tree/main/ports/deltarune/deltarune/license).
Затем соберите пакет:

```bash
python3 scripts/build_port_release.py \
  --runner "$RUNNER" \
  --libyoyo "$ROOT/local/libyoyo.so" \
  --guest-libs "$GUEST_LIBS" \
  --video-plugin "$VIDEO_PLUGIN" \
  --utmt-dir "/path/to/UndertaleModCli-linux-arm64" \
  --astcenc "/path/to/astcenc-neon" \
  --zip "/path/to/zip-aarch64" \
  --notices-dir "/path/to/third-party-notices" \
  --out "$ROOT/dist/release"
```

Результат `holygrail.zip` устанавливается как files-needed порт:
пользователь добавляет свои файлы Windows-игры в `holygrail/gamedata/`, а
первый запуск готовит порт прямо на устройстве. Скрипт C# сжимает по одной
странице текстур, чтобы снизить пиковое потребление памяти. Подготовка проверена
на RG40XX-V / KNULLI; пользователь подтвердил графику и музыку. Полная проверка
игрового процесса и сохранений ещё не завершена. До публикации проверьте
`RELEASE-MANIFEST.json`, лицензии, версии бинарников и содержимое ZIP.

### Проверьте файлы игры

В каталоге установленной игры должны быть как минимум:

```text
data.win
data/en.json
data/ru.json
data/video/story_en.mp4
data/video/story_ru.mp4
data/music/*.ogg
```

SHA-256 проверенного `data.win`:

```text
7e263f0f334ab15777ee5a2cb9338bb106642b47f8f6419afb32fe2b96785a48
```

Проверьте файл до сборки (замените путь на свой и заключите его в кавычки,
если в нём есть пробелы):

```bash
sha256sum "/path/to/HOLY GRAIL for DUMMIES/data.win"
```

Если хеш отличается, скрипт выдаст предупреждение. Это не означает, что другая
сборка игры совместима. Скрипты адаптации данных и проверки числа ресурсов
проверялись на сборке `26355069`; при несовпадении остановитесь и выясните
причину.

## 3. Соберите совместимый GMLoaderNext runner

В репозитории находятся GPL-2.0 патчи, но нет исходников или бинарного файла
GMLoaderNext. Для проверенного исправления музыки соберите runner из указанной
ревизии форка JeodC и примените `gmloader-aasset-streams.patch`. Происхождение
патчей и сведения об устаревшей альтернативе приведены в README каталога
`patches/`.

```bash
mkdir -p local/tool-src
git clone --recursive https://github.com/JeodC/gmloader-next.git \
  local/tool-src/gmloader-next
git -C local/tool-src/gmloader-next checkout \
  02ef2c15f8bb6b05cbc7c8375a7bacc6a073697c
git -C local/tool-src/gmloader-next submodule update --init --recursive
git -C local/tool-src/gmloader-next apply --check \
  "$PWD/patches/gmloader-aasset-streams.patch"
git -C local/tool-src/gmloader-next apply \
  "$PWD/patches/gmloader-aasset-streams.patch"
```

Для сборки понадобятся кросс-компилятор, целевые библиотеки разработки SDL2 и
zlib, а также файлы разработки LLVM/Clang, требуемые upstream-проектом. Пути к
инструментам зависят от дистрибутива. Ниже приведена форма команды из upstream
инструкций; замените `LLVM_FILE` и `LLVM_INC` на пути в вашей системе:

```bash
cd local/tool-src/gmloader-next
make -f Makefile.gmloader \
  ARCH=aarch64-linux-gnu \
  LLVM_FILE=/usr/lib/llvm-11/lib/libclang-11.so.1 \
  LLVM_INC=/usr/aarch64-linux-gnu/include/c++/10/aarch64-linux-gnu \
  -j"$(nproc)"
cd ../../..
```

Ожидаемый путь к собранному runner:

```text
local/tool-src/gmloader-next/build/aarch64-linux-gnu/gmloader/gmloadernext.aarch64
```

Соответствующие guest-библиотеки должны находиться в каталоге:

```text
local/tool-src/gmloader-next/lib/arm64-v8a/
```

Для сжатия текстур скачайте исполняемый файл для хоста из
[релизов astc-encoder](https://github.com/ARM-software/astc-encoder/releases).
Скрипт сборки вызывает CLI `astcenc` с параметром `-cl` и выбранным размером
блока.

Если кросс-сборка не проходит, сверяйтесь с
[инструкциями GMLoaderNext](https://github.com/JeodC/gmloader-next#building-and-deploying-example)
для вашего дистрибутива. Не подменяйте runner сборкой для другого ABI GameMaker:
несовпадение runner и обёртки может привести к сбою запуска или неправильному
рендерингу.

### Необязательный режим: переносимые пути к музыке

Обычная сборка записывает музыкальные алиасы с путём установки устройства. Чтобы
обойтись без них, соберите runner с обоими патчами — сначала
`gmloader-aasset-streams.patch`, затем `gmloader-aasset-portable-music.patch` — и
передайте сборщику порта параметр `--portable-music`. Этот режим проверялся
только на RG40XX H / KNULLI; другие устройства и пути установки не проверялись.
Не используйте устаревший `gmloader-aasset-seek.patch` вместо stream-патча.

## 4. Укажите пути и соберите порт

Используйте абсолютные пути, особенно в WSL. Например, каталог игры в
Windows-библиотеке Steam может выглядеть так:
`/mnt/c/Program Files (x86)/Steam/steamapps/common/HOLY GRAIL for DUMMIES`.
Укажите свои пути:

```bash
ROOT="$PWD"
GAME="/path/to/HOLY GRAIL for DUMMIES"
UTMT="/path/to/UndertaleModCli"
LIBYOYO="$ROOT/dist/runtime/runtime/lib/arm64-v8a/libyoyo.so"
RUNNER="$ROOT/local/tool-src/gmloader-next/build/aarch64-linux-gnu/gmloader/gmloadernext.aarch64"
GUEST_LIBS="$ROOT/local/tool-src/gmloader-next/lib/arm64-v8a"
VIDEO_PLUGIN="/path/to/libgmlvideo-ffmpeg.so"
ASTCENC="/path/to/astcenc"
DEVICE_GAMEDIR="/userdata/roms/ports/holygrail"
STAGE="$ROOT/local/stage-built-$(date +%Y%m%d-%H%M%S)"
```

Запустите сборщик приватного пакета:

```bash
python3 scripts/build_private.py \
  --game "$GAME" \
  --utmt "$UTMT" \
  --libyoyo "$LIBYOYO" \
  --runner "$RUNNER" \
  --guest-libs "$GUEST_LIBS" \
  --video-plugin "$VIDEO_PLUGIN" \
  --astcenc "$ASTCENC" \
  --device-gamedir "$DEVICE_GAMEDIR" \
  --astc-block 4x4 \
  --out "$ROOT/dist/private" \
  --stage "$STAGE"
```

Вместо `--libyoyo` можно передать `--wrapper` с APK, из которой сборщик извлечёт
`libyoyo.so`. Параметр `--stage` должен указывать на ещё не существующий каталог. Скрипт
откажется перезаписывать существующий; для каждой сборки задавайте новый путь с
временной меткой. Сборщик читает установку Steam, не изменяя её, создаёт
временные файлы данных и текстур и записывает:

* `dist/private/holygrail-private.zip` — **приватный архив** с данными купленной
  игры и проприетарными компонентами runtime;
* дерево PortMaster по пути `STAGE` — также **приватное**, содержит данные игры и
  компоненты runtime.

Обычная сборка использует ASTC 4×4 и записывает каждый OGG в `.port` под
абсолютным путём `--device-gamedir`. Этот путь должен соответствовать месту
установки порта на устройстве. Если не хватает памяти, `--astc-block 6x6`
сократит использование памяти текстурами за счёт качества изображения.
Параметр `--no-music-aliases` намеренно отключает алиасы; на стандартном runner
потоковая музыка работать не будет. Используйте его только для диагностики.

Для описанного выше runner с переносимыми путями к музыке добавьте:

```bash
  --portable-music
```

Не используйте `--portable-music`, если runner собран без обоих необходимых
патчей.

## 5. Проверьте приватную сборку

Проверьте целостность архива и запустите тесты на результатах именно этой
сборки. Эти команды только читают локальные файлы — не загружайте их в сеть:

```bash
python3 -m zipfile -t "$ROOT/dist/private/holygrail-private.zip"
GRAIL_PRIVATE="$ROOT/dist/private/holygrail-private.zip" \
GRAIL_STAGE="$STAGE" \
python3 tests/run_static_tests.py
```

Набор тестов проверяет структуру архива, хеши из приватного манифеста, заголовки
PVR-текстур, launcher и конфигурацию, а также список файлов публичного пакета.
После статических проверок всё равно нужно проверить порт на устройстве: тесты
сами по себе не доказывают, что игра запустится.

## 6. Установите порт и проверьте на устройстве

1. Сделайте резервную копию `<ports>/holygrail/saves/`, если каталог уже есть.
2. Передайте `holygrail-private.zip` на устройство или SD-карту приватным
   способом.
3. Распакуйте архив **в каталог `ports` PortMaster**. Лаунчер должен оказаться
   по пути `<ports>/HOLY GRAIL for DUMMIES.sh`; не создавайте дополнительный
   уровень вложенных каталогов.
4. Для обычной сборки с абсолютными алиасами проверьте, что путь установки
   совпадает со значением `--device-gamedir`.
5. Запустите порт из EmulationStation/PortMaster. Дождитесь первого запуска и
   проверьте `holygrail/log.txt`: основной цикл, видеоплагин и запуск аудио.
6. Проверьте начальное видео, игровой процесс и управление, музыку и эффекты,
   сохранение/загрузку и корректный выход. Базовая проверка выполнена на
   RG40XX H / KNULLI; совместимость с другими устройствами не подтверждена.

Если `XDG_RUNTIME_DIR` не задан, launcher устанавливает `/var/run`. На проверенной
прошивке это необходимо, чтобы SDL мог передавать звук в PipeWire. При ошибках
сохраните `holygrail/log.txt` и укажите модель устройства и версию прошивки;
дополнительные подсказки есть в таблице устранения неполадок README.

## 7. Сборка ZIP только с исходниками (необязательно)

Это **не** исполняемая сборка. ZIP включает только разрешённые launcher,
метаданные, настройки, инструкции и MIT-уведомление пакета:

```bash
python3 scripts/build_public.py --out "$ROOT/dist/public"
python3 -m zipfile -l "$ROOT/dist/public/holygrail.zip"
```

Сборщик прекращает работу, если список разрешённых файлов изменился. Не
добавляйте в Git или публичный ZIP каталоги `local/`, `dist/private/`, игровые
файлы, бинарники runtime или готовый запускаемый архив. Условия лицензирования
и Steam см. в [`legal.md`](legal.md).
