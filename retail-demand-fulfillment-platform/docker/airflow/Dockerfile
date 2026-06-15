FROM apache/airflow:2.7.1-python3.10

USER root

# Install Java (required for Spark)
RUN find /etc/apt -maxdepth 2 -type f \( -name 'sources.list' -o -name '*.list' -o -name '*.sources' \) -exec sed -i 's|http://deb.debian.org|https://deb.debian.org|g; s|http://archive.ubuntu.com|https://archive.ubuntu.com|g; s|http://security.ubuntu.com|https://security.ubuntu.com|g; s|http://security.debian.org|https://security.debian.org|g' {} + || true && \
    apt-get update && \
    apt-get install -y --no-install-recommends \
    ca-certificates \
    openjdk-11-jre-headless \
    && apt-get autoremove -yqq --purge \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

# Download PostgreSQL JDBC driver for Spark
RUN mkdir -p /opt/spark/jars && \
    curl -fsSL -o /opt/spark/jars/postgresql-42.6.0.jar \
    https://jdbc.postgresql.org/download/postgresql-42.6.0.jar

USER airflow

COPY requirements.txt .
RUN pip install -r requirements.txt

COPY docker/airflow/entrypoint.sh /entrypoint.sh

ENTRYPOINT ["/entrypoint.sh"]
