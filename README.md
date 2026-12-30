<div align="center">
  <img src="src-tauri/icons/icon.png" width="76" height="76" alt="NeoMap icon" />
  <h1>NeoMap</h1>
  <p><strong>Visual XML Prompt Studio</strong> — лёгкое нативное десктоп-приложение на <strong>Rust + Tauri v2</strong> для визуального проектирования структурированных XML-промптов и агентных пайплайнов.</p>

  <p>
    <a href="https://github.com/DrHush47/NeoMap/releases/latest">
      <img src="https://img.shields.io/github/v/release/DrHush47/NeoMap?style=flat-square&color=66788C&label=Download" alt="Download Latest Release" />
    </a>
    <img src="https://img.shields.io/badge/Rust-Tauri%20v2-5D6E87?style=flat-square" alt="Rust + Tauri v2" />
    <img src="https://img.shields.io/badge/Windows-3.7%20MB%20exe-577B69?style=flat-square" alt="Windows 3.7 MB" />
    <img src="https://img.shields.io/badge/Offline-100%25-73726E?style=flat-square" alt="100% Offline" />
    <a href="LICENSE">
      <img src="https://img.shields.io/badge/License-MIT-7C6B8E?style=flat-square" alt="MIT License" />
    </a>
  </p>
</div>

<br />

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/screenshots/preview-dark.png" />
  <source media="(prefers-color-scheme: light)" srcset="docs/screenshots/preview-light.png" />
  <img alt="NeoMap — Visual XML Prompt Studio" src="docs/screenshots/preview-light.png" width="100%" />
</picture>

<details>
  <summary>Показать обе темы (Светлая и Тёмная)</summary>
  <br />
  <img alt="NeoMap Light Theme" src="docs/screenshots/preview-light.png" width="100%" />
  <br /><br />
  <img alt="NeoMap Dark Theme" src="docs/screenshots/preview-dark.png" width="100%" />
</details>

---

## Скачать и запустить (Windows)

Перейдите на страницу **[Releases](https://github.com/DrHush47/NeoMap/releases/latest)** и выберите удобный вариант:

* **`NeoMap.exe`** *(~3.7 МБ)* — портативный бинарник, запускается сразу без установки.
* **`NeoMap_1.1.0_x64-setup.exe`** *(~1.5 МБ)* — стандартный установщик Windows с ассоциацией файлов `.neomap`.

> Приложение использует встроенный в Windows 10/11 системный WebView2, не тащит за собой Chromium/Electron и работает **полностью оффлайн** (шрифты `Inter` и `JetBrains Mono` вшиты внутрь).

---

## Ключевые возможности

* **Визуальный Mind-Map холст (15–165% zoom)** — плавное панорамирование, авто-раскладка дерева (`→`) и сбалансированная двусторонняя раскладка (`↔`), компактный режим карточек, фокус на выбранной ветке, интерактивная миникарта, массовое выделение рамкой и режим **Zen (`F`)**.
* **Быстрое добавление блоков** — выделение автоматически переключает цель на выбранный блок или все выбранные блоки; без выделения блоки добавляются в корень. Ручной выбор цели действует до изменения выделения.
* **Двусторонняя живая синхронизация с XML** — правки на карте мгновенно обновляют XML-код с мягкой подсветкой синтаксиса, а ручное редактирование XML сразу перестраивает дерево.
* **Семантические связи и циклы** — направленные переходы `<next>`, петли возврата `<loop>` и сверки `<ref>` с перетаскиваемыми кривыми Безье и редактором условий.
* **Оценка промпта и шаблоны** — оценка токенов, индикатор **Prompt Caching** (≥ 1024 токенов), сортировка под кэширование и готовые структуры (**Anthropic XML**, **Few-Shot**, **Long Context RAG**, **ReAct**, **PCRF**, **COSTAR**, **RACE**, **RCTFC**, **Workflow с треками S/M/L**).
* **Нативная работа с файлами (Rust)** — системные диалоги открытия/сохранения/экспорта `.xml`, мгновенное автосохранение без запросов разрешений, защита от конфликтов при внешних правках файла, история недавних файлов, пункт *«Показать в проводнике»*, drag-and-drop файлов прямо на окно и запуск из терминала (`NeoMap.exe prompt.xml`).
* **Формат сохранения по умолчанию** — в меню файла выберите XML (чистый переносимый промпт) или JSON (полная карта с цветами и геометрией стрелок). Выбор запоминается и применяется к новым промптам и «Сохранить как...»; Ctrl+S для уже открытого файла сохраняет его исходный формат.
* **Спокойный нативный интерфейс** — единый безрамочный titlebar (`40px`), светлая и тёмная темы с выверенной мягкой пастельной палитрой и сохранение размера/позиции окна.

---

## Горячие клавиши

| Действие | Сочетание |
|---|---|
| Новый / Открыть / Сохранить / Сохранить как | `Ctrl+N` / `Ctrl+O` / `Ctrl+S` / `Ctrl+Shift+S` |
| Копировать XML | `Ctrl+Shift+C` |
| Отменить / Повторить | `Ctrl+Z` / `Ctrl+Shift+Z` (`Ctrl+Y`) |
| Вместить всю карту | `Ctrl+0` |
| Навигатор-дерево / Поиск блока | `O` / `Ctrl+K` (`Ctrl+F`) |
| Режим руки / Рамка выделения / Связь | `H` / `V` / `E` |
| Скрыть стрелки / Панель XML / Весь HUD (Zen) | `A` / `D` / `F` |
| Раскладка `↔` / Компакт / Миникарта | `L` / `C` / `M` |
| Добавить дочерний блок / Соседний блок ниже | `Tab` (`Alt+Enter`) / `Ctrl+Enter` |

---

### Улучшенное управление

- Панорамирование: тянуть фон, удерживать пробел с ЛКМ или СКМ даже поверх карточек. Колесо масштабирует относительно курсора, Alt/Shift+колесо прокручивает карту; горизонтальный жест тачпада поддерживается.
- Обе боковые панели можно изменять по ширине: перетаскивание разделителя, стрелки с фокусом на разделителе, двойной клик или Home для сброса. Размеры сохраняются локально.
- Поиск навигатора учитывает названия тегов, текст и атрибуты; Enter / Shift+Enter переходят между непосредственными совпадениями.
- Незавершённый XML не перезаписывается при навигации. Завершите редактирование или явно восстановите корректную версию из карты.
- Панели управления адаптируются к ширине холста; скрытые быстрые блоки доступны в меню «Блоки».

## Структура проекта

```text
NeoMap/
├── frontend/                  # Оффлайн UI без сборщиков (HTML / CSS / JS)
│   ├── index.html             # Единый titlebar и разметка приложения
│   ├── fonts/                 # Вшитые Inter и JetBrains Mono (Кириллица + Латиница)
│   ├── styles/                # fonts.css, app.css, native-desktop.css
│   └── js/                    # desktop-bridge.js (Tauri IPC), app.js
├── src-tauri/                 # Нативный бэкенд на Rust (Tauri v2)
│   ├── src/lib.rs             # Файловый I/O, диалоги, CLI, метаданные, окно
│   ├── icons/                 # Иконки приложения (.ico / .png)
│   └── tauri.conf.json
├── docs/screenshots/          # Скриншоты для README
└── .github/workflows/         # Автосборка релизов через GitHub Actions
```

---

## Сборка из исходников

Требуется установленный [Rust](https://rustup.rs/) (на Windows также Visual Studio Build Tools и WebView2).

```bash
# 1. Портативный бинарник (target/release/neomap.exe)
cargo build --release --manifest-path src-tauri/Cargo.toml

# 2. Установщик (NSIS .exe / .dmg / .AppImage)
npx @tauri-apps/cli@2 build
```

---

## Проверка интерфейса

```bash
pip install playwright
# Укажите NEOMAP_TEST_BROWSER с путём до Chromium/Chrome при необходимости.
python tests/ui_regression.py
```

Тест использует отдельный headless-браузер и синтетическую карту; реальный профиль и проекты не затрагиваются.

## About (English)

**NeoMap** is a lightweight (~3.7 MB), 100% offline native desktop studio built with **Rust + Tauri v2** for visually designing structured XML prompts and agent workflows. Features an infinite zoomable mind-map canvas, real-time bidirectional XML editing, draggable semantic links (`<next>`, `<loop>`, `<ref>`), prompt templates & token estimates, native OS file I/O with instant autosave, and a calm native Light & Dark UI.

## Лицензия

[MIT](LICENSE) © 2026 [DrHush47](https://github.com/DrHush47)
