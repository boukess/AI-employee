FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN --mount=type=secret,id=ca if [ -f /run/secrets/ca ]; then export PIP_CERT=/run/secrets/ca; fi; pip install --no-cache-dir -r requirements.txt
COPY --chown=10001:10001 sample.csv *.py *.html *.css ./
USER 10001
CMD ["uvicorn","main:app","--host","0.0.0.0","--port","3000","--no-access-log","--no-proxy-headers"]
