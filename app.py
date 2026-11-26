"""Study Catalog: a small, self-contained Flask learning demo."""

import os
import secrets
from time import perf_counter

from flask import Flask, abort, g, render_template
from prometheus_client import CONTENT_TYPE_LATEST, REGISTRY, generate_latest

from auth import admin_required, connect_db, count_users, install_auth
from metrics import COURSES as COURSES_METRIC, LATENCY, LESSONS as LESSONS_METRIC, REQUESTS, USERS


app = Flask(__name__)
install_auth(app)


def lesson(title, lead, points, example, task, question, options, correct, answer):
    return {
        "title": title,
        "lead": lead,
        "points": points,
        "example": example,
        "task": task,
        "question": question,
        "options": options,
        "correct": correct,
        "answer": answer,
    }


COURSES = [
    {
        "slug": "programming",
        "name": "Программирование",
        "icon": "💻",
        "category": "Разработка",
        "color": "blue",
        "description": "От первой строки Python до простого алгоритма.",
        "intro": "Разберись, как программа хранит данные, принимает решения и повторяет действия. Все примеры можно попробовать самостоятельно.",
        "outcomes": ["Напишешь первый скрипт", "Поработаешь с переменными", "Соберёшь простой алгоритм"],
        "lessons": [
            lesson(
                "Первый скрипт на Python",
                "Программа — это последовательность команд. Python выполняет их сверху вниз, а print() показывает результат на экране.",
                ["Строковый текст записывают в кавычках.", "print() выводит значение в консоль.", "Файл программы обычно имеет расширение .py."],
                'print("Привет, мир!")\nprint(2 + 3)',
                "Замени приветствие своим именем и добавь ещё одну строку вывода.",
                "Что покажет команда print(2 + 3)?",
                ["5", "2 + 3", "Ошибку"],
                0,
                "Python сначала вычислит выражение 2 + 3, затем выведет число 5.",
            ),
            lesson(
                "Переменные и типы",
                "Переменная даёт значение понятное имя. Числа, строки и логические значения помогают описывать разные данные.",
                ["Имя переменной пишут слева от знака =.", "int хранит целые числа, str — текст.", "f-строка подставляет значения в текст."],
                'name = "Аня"\nscore = 10\nprint(f"{name}: {score} баллов")',
                "Создай переменные для своего имени и любимого числа, затем выведи их одной строкой.",
                "Какой тип у значения \"Аня\"?",
                ["int", "str", "bool"],
                1,
                "Текст в кавычках относится к типу str.",
            ),
            lesson(
                "Условия и циклы",
                "Условие выбирает действие, а цикл повторяет его. Вместе они превращают набор команд в алгоритм.",
                ["if проверяет логическое выражение.", "Блок после двоеточия выделяют отступом.", "range(3) даёт числа 0, 1 и 2."],
                'for score in range(3):\n    if score >= 2:\n        print("Цель достигнута")\n    else:\n        print("Продолжаем")',
                "Измени порог в условии и посмотри, сколько раз выводится каждое сообщение.",
                "Сколько раз выполнится тело цикла for i in range(3)?",
                ["2", "3", "4"],
                1,
                "range(3) создаёт три значения: 0, 1 и 2.",
            ),
        ],
    },
    {
        "slug": "databases",
        "name": "Базы данных",
        "icon": "🗄️",
        "category": "Данные",
        "color": "violet",
        "description": "Таблицы, SQL-запросы и связи между данными.",
        "intro": "Узнай, как хранить информацию так, чтобы её было удобно находить, изменять и связывать между собой.",
        "outcomes": ["Поймёшь устройство таблицы", "Напишешь запрос SELECT", "Свяжешь две таблицы"],
        "lessons": [
            lesson(
                "Таблицы и строки",
                "Реляционная база хранит однотипные записи в таблицах. Столбец описывает свойство, строка — один объект.",
                ["Каждая таблица имеет имя.", "Столбцы задают структуру данных.", "Первичный ключ отличает одну строку от другой."],
                'CREATE TABLE students (\n    id INTEGER PRIMARY KEY,\n    name TEXT NOT NULL\n);',
                "Придумай таблицу courses с полями id, title и duration.",
                "Для чего нужен первичный ключ?",
                ["Для уникальной идентификации строки", "Для цвета таблицы", "Для сортировки по алфавиту"],
                0,
                "Первичный ключ позволяет однозначно найти конкретную запись.",
            ),
            lesson(
                "Поиск данных с SELECT",
                "Запрос SELECT выбирает нужные столбцы и строки. Условие WHERE ограничивает результат.",
                ["SELECT перечисляет выбираемые столбцы.", "FROM указывает таблицу.", "WHERE задаёт условие отбора."],
                "SELECT name\nFROM students\nWHERE id > 10;",
                "Составь запрос, который выберет title из courses для записей с id меньше 5.",
                "Какое слово в SQL задаёт условие отбора?",
                ["FROM", "WHERE", "TABLE"],
                1,
                "Условие фильтрации строк записывают после WHERE.",
            ),
            lesson(
                "Связи и JOIN",
                "Связанные таблицы позволяют хранить данные без повторений. Внешний ключ указывает на запись в другой таблице.",
                ["Одна запись может относиться к другой таблице.", "Внешний ключ хранит идентификатор связанной строки.", "JOIN объединяет данные в результате запроса."],
                "SELECT students.name, courses.title\nFROM students\nJOIN courses ON students.course_id = courses.id;",
                "Назови поле, которое связывает студента с выбранным курсом.",
                "Что делает JOIN?",
                ["Удаляет таблицу", "Объединяет связанные данные", "Создаёт пользователя"],
                1,
                "JOIN собирает в одном результате строки из связанных таблиц.",
            ),
        ],
    },
    {
        "slug": "networks",
        "name": "Компьютерные сети",
        "icon": "🌐",
        "category": "Инфраструктура",
        "color": "mint",
        "description": "Путь запроса от адреса сайта до ответа сервера.",
        "intro": "Проследи, как устройства находят друг друга в сети и как браузер получает страницу веб-приложения.",
        "outcomes": ["Разберёшься с IP", "Узнаешь роль DNS", "Прочитаешь HTTP-ответ"],
        "lessons": [
            lesson(
                "IP-адрес и порт",
                "IP-адрес помогает найти устройство в сети, а порт — нужную программу на этом устройстве.",
                ["127.0.0.1 обозначает текущий компьютер.", "Порт 8080 часто используют для учебных веб-сервисов.", "Адрес и порт записывают через двоеточие."],
                "http://127.0.0.1:8080/",
                "Найди в адресе каталога IP-адрес и номер порта.",
                "Что означает :8080 в адресе приложения?",
                ["Версию сайта", "Номер порта", "Количество страниц"],
                1,
                "После двоеточия указан порт, через который доступно приложение.",
            ),
            lesson(
                "DNS: имена вместо чисел",
                "DNS сопоставляет удобное доменное имя с IP-адресом сервера. Благодаря этому не нужно запоминать цифры.",
                ["Браузер запрашивает адрес домена у DNS.", "Ответ содержит IP-адрес для подключения.", "DNS не заменяет сам веб-сервер."],
                "example.org  →  IP-адрес сервера  →  веб-страница",
                "Объясни другу, почему в адресной строке обычно вводят имя сайта, а не IP.",
                "Что возвращает DNS для доменного имени?",
                ["IP-адрес", "Пароль", "HTML-код страницы"],
                0,
                "DNS помогает узнать IP-адрес, по которому доступен нужный сервер.",
            ),
            lesson(
                "HTTP-запрос и ответ",
                "Браузер отправляет HTTP-запрос, сервер отвечает кодом состояния и содержимым страницы или данными JSON.",
                ["GET запрашивает ресурс.", "Код 200 означает успешный ответ.", "Маршрут /health позволяет проверить состояние сервиса."],
                "GET /health HTTP/1.1\n\nHTTP/1.1 200 OK\n{\"status\": \"ok\"}",
                "Открой /health у каталога и сравни ответ с примером.",
                "Какой код означает, что запрос выполнен успешно?",
                ["200", "404", "500"],
                0,
                "HTTP 200 сообщает об успешном выполнении запроса.",
            ),
        ],
    },
    {
        "slug": "systems",
        "name": "Информационные системы",
        "icon": "📊",
        "category": "Разработка",
        "color": "amber",
        "description": "Как превратить задачу пользователя в работающий сервис.",
        "intro": "Посмотри на приложение как на систему: у него есть пользователи, данные, правила работы и интерфейс.",
        "outcomes": ["Опишешь состав ИС", "Соберёшь требования", "Нарисуешь модель данных"],
        "lessons": [
            lesson(
                "Из чего состоит ИС",
                "Информационная система объединяет людей, данные, процессы и программные средства для решения конкретной задачи.",
                ["Пользователь выполняет действия через интерфейс.", "Приложение обрабатывает запросы по правилам.", "Данные сохраняют результат работы."],
                "Пользователь → интерфейс → логика приложения → данные",
                "Назови четыре части нашего учебного каталога как информационной системы.",
                "Какая часть ИС отвечает за взаимодействие с человеком?",
                ["Интерфейс", "Провод питания", "Сетевой кабель"],
                0,
                "Интерфейс показывает информацию и принимает действия пользователя.",
            ),
            lesson(
                "Требования пользователя",
                "Перед разработкой важно записать, что система должна делать и как проверить результат.",
                ["Функциональное требование описывает действие.", "Нефункциональное требование описывает качество работы.", "Критерий приёмки делает требование проверяемым."],
                "Требование: пользователь может найти курс по названию.\nПроверка: поиск «сети» показывает нужную карточку.",
                "Запиши два проверяемых требования к Study Catalog.",
                "Какое требование описывает действие системы?",
                ["Функциональное", "Цветовое", "Случайное"],
                0,
                "Функциональное требование говорит, какую задачу система выполняет.",
            ),
            lesson(
                "Модель данных",
                "Модель данных показывает сущности, их свойства и связи. Она помогает заранее продумать хранение информации.",
                ["Сущность — объект предметной области.", "Атрибут описывает свойство сущности.", "Связь показывает отношения между сущностями."],
                "Курс(id, название)\nУрок(id, курс_id, заголовок)\nКурс 1 → N Уроков",
                "Добавь сущность Пользователь и придумай связь с пройденными уроками.",
                "Какая связь между курсом и его уроками?",
                ["Один ко многим", "Один к одному", "Связи нет"],
                0,
                "Один курс содержит много уроков, поэтому связь — один ко многим.",
            ),
        ],
    },
]

COURSE_BY_SLUG = {course["slug"]: course for course in COURSES}
COURSES_METRIC.set(len(COURSES))
LESSONS_METRIC.set(sum(len(course["lessons"]) for course in COURSES))


@app.before_request
def start_request_timer():
    g.request_started = perf_counter()


@app.after_request
def observe_request(response):
    from flask import request
    if request.endpoint not in {"metrics_endpoint", "static"}:
        endpoint = request.endpoint or "unknown"
        REQUESTS.labels(endpoint=endpoint, status=str(response.status_code)).inc()
        if hasattr(g, "request_started"):
            LATENCY.labels(endpoint=endpoint).observe(perf_counter() - g.request_started)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    return response


@app.context_processor
def shared_template_values():
    return {"deployment_mode": os.environ.get("DEPLOYMENT_MODE", "Локально"), "current_user": getattr(g, "user", None)}


@app.get("/")
def index():
    return render_template("index.html", courses=COURSES)


@app.get("/courses/<slug>")
def course_page(slug):
    course = COURSE_BY_SLUG.get(slug)
    if course is None:
        abort(404)
    return render_template("course.html", course=course)


@app.get("/courses/<slug>/lessons/<int:number>")
def lesson_page(slug, number):
    course = COURSE_BY_SLUG.get(slug)
    if course is None or not 1 <= number <= len(course["lessons"]):
        abort(404)
    return render_template(
        "lesson.html",
        course=course,
        lesson=course["lessons"][number - 1],
        number=number,
        previous=number - 1 if number > 1 else None,
        following=number + 1 if number < len(course["lessons"]) else None,
    )


@app.get("/progress")
def progress_page():
    return render_template("progress.html", courses=COURSES)


@app.get("/admin")
@admin_required
def admin_page():
    with connect_db() as db:
        total = db.execute("SELECT COUNT(*) FROM users WHERE is_active = 1").fetchone()[0]
        admins = db.execute("SELECT COUNT(*) FROM users WHERE is_active = 1 AND role = 'admin'").fetchone()[0]
    return render_template("admin.html", total_users=total, admin_users=admins)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/loaderio-<token>.txt")
def loader_verify(token):
    expected = os.environ.get("LOADER_IO_VERIFY_TOKEN", "")
    if not expected or not secrets.compare_digest(token, expected):
        abort(404)
    return f"loaderio-{token}\n", 200, {"Content-Type": "text/plain; charset=utf-8"}


@app.get("/metrics")
def metrics_endpoint():
    USERS.set(count_users())
    return generate_latest(REGISTRY), 200, {"Content-Type": CONTENT_TYPE_LATEST}


@app.errorhandler(404)
def not_found(_error):
    return render_template("404.html"), 404


@app.errorhandler(403)
def forbidden(_error):
    return render_template("403.html"), 403


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8080)
