FROM python:3.13-slim
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY gti_performance/ ./gti_performance/
COPY migrations/ ./migrations/
EXPOSE 8000
CMD ["sh", "-c", "flask --app gti_performance:create_app db upgrade && exec gunicorn --bind 0.0.0.0:${PORT:-8000} --workers 1 --access-logfile - --error-logfile - 'gti_performance:create_app()'"]
