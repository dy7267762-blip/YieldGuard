FROM python:3.11-slim
WORKDIR /app
COPY pipelines/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY pipelines pipelines
CMD ["python", "-m", "pipelines.run_pipeline"]
