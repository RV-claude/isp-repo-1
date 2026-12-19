FROM python:3.12-slim
WORKDIR /app
COPY pyproject.toml README.md ./
COPY tradeguard ./tradeguard
COPY site ./site
RUN pip install --no-cache-dir .
ENV TRADEGUARD_DATA_DIR=/data TRADEGUARD_SITE_DIR=/app/site PORT=8080
VOLUME /data
EXPOSE 8080
CMD ["tradeguard-web"]
