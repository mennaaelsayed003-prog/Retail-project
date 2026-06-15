FROM python:3.10-slim-bookworm

# Install Java (required for Spark) and other tools
RUN find /etc/apt -maxdepth 2 -type f \( -name 'sources.list' -o -name '*.list' -o -name '*.sources' \) -exec sed -i 's|http://deb.debian.org|https://deb.debian.org|g; s|http://archive.ubuntu.com|https://archive.ubuntu.com|g; s|http://security.ubuntu.com|https://security.ubuntu.com|g; s|http://security.debian.org|https://security.debian.org|g' {} + || true && \
    apt-get update && \
    apt-get install -y --no-install-recommends \
    ca-certificates \
    openjdk-17-jre-headless \
    procps \
    wget \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

# Install PostgreSQL JDBC Driver
RUN mkdir -p /opt/spark/jars && \
    wget https://jdbc.postgresql.org/download/postgresql-42.6.0.jar -P /opt/spark/jars/

WORKDIR /app

COPY requirements.txt .
RUN pip install -r requirements.txt

ENV JAVA_HOME=/usr/lib/jvm/java-17-openjdk-amd64
ENV SPARK_JARS_DIR=/opt/spark/jars

COPY . .

CMD ["python", "-m", "src.main"]
