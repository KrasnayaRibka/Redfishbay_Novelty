FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /app

COPY requirements.txt /app/
RUN pip install --no-cache-dir -r requirements.txt

COPY . /app/

RUN mkdir -p /app/redfishbay/runtime

# Strip Windows CRLF so the entrypoint is valid inside Linux (avoids "no such file or directory").
RUN sed -i 's/\r$//' /app/docker/docker-entrypoint.sh && chmod +x /app/docker/docker-entrypoint.sh

EXPOSE 8000

ENTRYPOINT ["/bin/sh", "/app/docker/docker-entrypoint.sh"]
CMD ["gunicorn", "redfishbay.wsgi:application", "-c", "gunicorn.conf.py"]
