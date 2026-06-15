FROM apache/spark:3.4.1

USER root

# Install dependencies for PostgreSQL JDBC
RUN find /etc/apt -maxdepth 2 -type f \( -name 'sources.list' -o -name '*.list' -o -name '*.sources' \) -exec sed -i 's|http://deb.debian.org|https://deb.debian.org|g; s|http://archive.ubuntu.com|https://archive.ubuntu.com|g; s|http://security.ubuntu.com|https://security.ubuntu.com|g; s|http://security.debian.org|https://security.debian.org|g' {} + || true && \
    apt-get update && apt-get install -y --no-install-recommends ca-certificates wget && \
    wget https://jdbc.postgresql.org/download/postgresql-42.6.0.jar -P /opt/bitnami/spark/jars/ && \
    rm -rf /var/lib/apt/lists/*

USER spark
