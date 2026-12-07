FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY pyproject.toml ./
COPY src ./src
RUN pip install --no-cache-dir . \
    && useradd --create-home --uid 1000 dawnarc \
    && mkdir -p /app/data && chown dawnarc /app/data
USER dawnarc
EXPOSE 8000
CMD ["uvicorn", "dawnarc.main:app", "--host", "0.0.0.0", "--port", "8000"]
