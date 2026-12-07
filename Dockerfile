# 1. Започваме от готов образ: малък Linux с Python 3.13
FROM python:3.13-slim

# 2. Python да не създава .pyc файлове в контейнера
ENV PYTHONDONTWRITEBYTECODE=1
# 3. Python да показва логовете веднага, без да ги задържа
ENV PYTHONUNBUFFERED=1

# 4. Работната папка вътре в контейнера (като "cd /app")
WORKDIR /app

# 5. Първо копираме САМО списъка с библиотеки...
COPY requirements.txt .
# 6. ...и ги инсталираме
RUN pip install --no-cache-dir -r requirements.txt

# 7. Чак сега копираме останалия код
COPY . .

# 8. Казваме, че сайтът ще слуша на порт 8000
EXPOSE 8000

# 9. Командата, която се пуска при старт на контейнера
CMD ["python", "manage.py", "runserver", "0.0.0.0:8000"]