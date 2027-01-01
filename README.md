![Kubogram — iPhone 6 · iOS 12 · Pixel Edition](assets/kubogram.png)

<p align="center">
  <strong>Неофициальный клиент Telegram для iPhone 6 на iOS 12</strong><br>
  <a href="https://github.com/qxxbqq/Kubogram/releases/download/appsync-11.12.1-8-pixel/Kubogram-Pixel-AppSync.ipa"><strong>Скачать IPA · 8.1 Pixel · 70,3 МиБ</strong></a>
  · <a href="https://github.com/qxxbqq/Kubogram/releases">Все версии</a>
  · <a href="BUILDING.md">Собрать самостоятельно</a>
</p>

## Установка

Версия **8.1 Pixel** проверена на iPhone 6 с iOS 12.5.8, джейлбрейком Amethyst и AppSync Unified. Основа клиента — Telegram 11.12.1.

1. Скачай `Kubogram-Pixel-AppSync.ipa` на iPhone. Для доступа к приватному релизу войди в GitHub.
2. Открой файл в **Filza** и нажми **Install**.
3. Запусти **Kubogram**. Если обновляешься с версии 8, устанавливай поверх неё без удаления приложения.

У Kubogram свой идентификатор `io.qxxbqq.kubogram`, поэтому его можно установить рядом с официальным Telegram.

## Что изменилось

| | Kubogram |
|---|---|
| Чаты | Предзагрузка одного чата вместо трёх. Буфер прокрутки уменьшен с 500 до 240 точек. |
| Медиа | На новой установке включено энергосбережение и выбрана минимальная автозагрузка. Видео запускаются по нажатию. |
| Профили | Убраны лента и вкладки историй. Подарки остались. |
| Запуск | Отключены обращения к CloudKit и Siri, из-за которых приложение вылетало при запуске и после входа. |
| Оформление | Пиксельный самолётик на чёрно-белом фоне. [Иконка в полном размере](https://github.com/qxxbqq/Kubogram/releases/download/appsync-11.12.1-8-pixel/Kubogram-white.png). |

### Если что-то пошло не так

- **Ошибка `application-identifier`** — проверь, что устанавливаешь IPA с пометкой `AppSync` из релиза. Файл из Actions не подписан.
- **Телефон нагревается** — дождись окончания первой синхронизации, затем проверь настройки энергосбережения и автозагрузки для Wi-Fi и мобильной сети.
- **Приложение вылетает** — [создай issue](https://github.com/qxxbqq/Kubogram/issues/new). Укажи модель iPhone, версию iOS, сборку Kubogram и последнее действие перед вылетом.

## Исходники

Репозиторий содержит [патч оптимизаций](iphone6.patch), [генератор иконки](icon.py) и [сценарий сборки](.github/workflows/build.yml). Исходный код Telegram загружается из [зафиксированной ревизии Swiftgram/Telegram-iOS](https://github.com/Swiftgram/Telegram-iOS/tree/8afaf50d59ffd7fbaf062ce99be4bde6f9979d1e).
