# Foodgram

## Описание проекта
«Фудграм» — сайт, на котором пользователи будут публиковать свои рецепты, добавлять чужие рецепты в избранное и подписываться на публикации других авторов. Зарегистрированным пользователям также будет доступен сервис «Список покупок». Он позволит создавать список продуктов, которые нужно купить для приготовления выбранных блюд.

## Как запустить 

### Установка Docker
Установите Docker, если еще не сделали этого:
- [Windows](https://docs.docker.com/docker-for-windows/install/)
- [Linux](https://docs.docker.com/engine/install/)
- [macOS](https://docs.docker.com/docker-for-mac/install/)

### Клонирование и настройка проекта
Клонируйте репозиторий проекта
```bash
git clone https://github.com/NikolaiShinkorenko/foodgram-st
cd foodgram-st
```

Создайте файл `.env` в корне проекта
```env
SECRET_KEY="ваш_секретный_ключ"
POSTGRES_DB=foodgram_db
POSTGRES_USER=foodgram_user
POSTGRES_PASSWORD=foodgram_password
DB_NAME=foodgram
DB_HOST=db
DB_PORT=5432
```

### Сборка и запуск контейнеров
Перейдите в директорию `infra`
```bash
cd infra
```

Выполните команду для сборки контейнеров
```bash
docker compose up -d --build
```

Выполните миграции
```bash
docker compose exec backend python manage.py migrate
```

Выполните команду для сборки статических файлов бэкенда
```
docker compose exec backend python manage.py collectstatic
```

Создайте суперпользователя
```bash
docker compose exec backend python manage.py createsuperuser
```

## Основные страницы
- Главная страница: http://localhost
- Админ-панель: http://localhost/admin/
- Документация API: http://localhost/api/docs/