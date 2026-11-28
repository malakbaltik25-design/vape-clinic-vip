# syntax=docker/dockerfile:1
FROM python:3.14-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    HOST=0.0.0.0 \
    PORT=10000 \
    VAVE_SESSION_COOKIE_SECURE=1

WORKDIR /app

COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# data + uploads folders (mount a volume here in production for persistence)
RUN mkdir -p data app/static/uploads/products app/static/uploads/custom app/static/uploads/maintenance

EXPOSE 10000
CMD ["waitress-serve", "--listen=0.0.0.0:10000", "run:app"]
