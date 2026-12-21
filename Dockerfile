FROM python:3.11-slim
WORKDIR /app
COPY health.py dashboard.html ./
USER nobody
CMD ["python", "health.py", "--json"]
