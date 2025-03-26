FROM python:3.9-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY requirements/ requirements/
RUN pip install --no-cache-dir -r requirements/dev.txt

COPY . .

RUN chmod +x docker/web/entrypoint.sh

EXPOSE 8000

ENTRYPOINT ["./docker/web/entrypoint.sh"]

CMD ["python", "manage.py", "runserver", "0.0.0.0:8000"]
