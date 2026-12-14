FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# Dependencies change less often than the code, so they get their own layer.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# A new named volume copies the ownership of /data, so the app user can write to it.
RUN groupadd --gid 10001 piazza \
    && useradd --uid 10001 --gid 10001 --no-create-home --shell /usr/sbin/nologin piazza \
    && install -d -o 10001 -g 10001 /data

COPY app ./app

USER 10001:10001
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
