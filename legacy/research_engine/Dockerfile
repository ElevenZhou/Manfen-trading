FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 RESEARCH_DB=/data/reports.sqlite3
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && groupadd -g 10001 app && useradd -u 10001 -g app -M app && mkdir /data && chown app:app /data
COPY engine engine
COPY fixtures fixtures
COPY skills skills
COPY third_party third_party
COPY examples/browser.html examples/browser.html
COPY docs/upstream-sources.json docs/upstream-sources.json
USER app
EXPOSE 8000
CMD ["python","-m","uvicorn","engine.api:create_app","--factory","--host","0.0.0.0","--port","8000","--no-access-log","--workers","1"]
