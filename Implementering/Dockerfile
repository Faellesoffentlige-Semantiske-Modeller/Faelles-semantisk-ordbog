# Base images come from Docker Hub locally and through Harbor's proxy in the
# GitLab pipeline (it passes --build-arg DOCKERHUB=reg.sitcloud.dk/...-proxy-dockerhub/library).
ARG DOCKERHUB=docker.io/library
FROM ${DOCKERHUB}/python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# The platform requires a numeric, non-root user (Pod Security "restricted").
RUN useradd --uid 10001 --no-create-home --shell /usr/sbin/nologin app
USER 10001

EXPOSE 5000

# Production server. docker-compose.override.yml replaces this with
# `flask run --debug` for local development.
CMD ["gunicorn", "--bind", "0.0.0.0:5000", "--workers", "2", "--access-logfile", "-", "wsgi:app"]
