# TL Plugins · Release 4.0

Официальный каталог плагинов Toolgool для exteraGram: https://toolgool2021-coder.github.io/TL_Plugin/

## Как добавить плагин

Положи файл `.plugin` в `plugin/`. Имя файла может быть любым и не обязано содержать версию. Для карточки нужны строковые литералы `__id__` и `__version__`; остальные поля читаются автоматически:

```python
__id__ = "example.plugin"
__name__ = "Example"
__description__ = "Описание плагина"
__version__ = "1.0.0"
__author__ = "Toolgool"
__min_version__ = "13.1.1"
__category__ = ["Utilities"]
__icon__ = ""
```

Каталог не импортирует и не запускает Python-код. GitHub Actions читает только literal AST-значения и Git-историю, после чего обновляет `data/catalog.json`. Прошлые `.plugin` версии скачиваются по неизменяемому SHA коммита. Некорректные метаданные попадают в отчёт генератора и не ломают остальные карточки.

## Локальный просмотр и генерация

Открой сайт через локальный HTTP-сервер, чтобы проверить Service Worker:

```sh
python3 -m http.server 8000
```

Обновить каталог вручную в репозитории с полной историей:

```sh
python3 scripts/build_catalog.py
```

GitHub Pages публикует статические файлы. Сайт использует `data/catalog.json`, LocalStorage и Service Worker; сервер и сторонние платные сервисы не нужны.
