from pyspark.sql import SparkSession
import pyspark.sql.functions as F

# ----------------------------
# 1. Spark Session
# ----------------------------
spark = SparkSession.builder \
    .appName("Staging_to_MinIO") \
    .config("spark.jars.packages",
            "org.postgresql:postgresql:42.7.3,org.apache.hadoop:hadoop-aws:3.3.4") \
    .getOrCreate()

# ----------------------------
# 2. MinIO Config (S3A)
# ----------------------------
hadoop_conf = spark._jsc.hadoopConfiguration()
# hadoop_conf.set("fs.s3a.endpoint", "http://minio:9000")
# hadoop_conf.set("fs.s3a.access.key", "minioadmin")
# hadoop_conf.set("fs.s3a.secret.key", "minioadmin")
# hadoop_conf.set("fs.s3a.path.style.access", "true")
# hadoop_conf.set("fs.s3a.connection.ssl.enabled", "false")

hadoop_conf.set("fs.s3a.endpoint", "http://minio:9000")
hadoop_conf.set("fs.s3a.access.key", "minio")
hadoop_conf.set("fs.s3a.secret.key", "minio123")
hadoop_conf.set("fs.s3a.path.style.access", "true")
hadoop_conf.set("fs.s3a.impl", "org.apache.hadoop.fs.s3a.S3AFileSystem")
hadoop_conf.set("fs.s3a.connection.ssl.enabled", "false")


# ----------------------------
# 3. PostgreSQL Config
# ----------------------------
jdbc_url = "jdbc:postgresql://postgres:5432/retail_analytics"
properties = {
    "user": "retail_user",
    "password": "retail_password",
    "driver": "org.postgresql.Driver"
}


# ----------------------------
# 4. Tables list
# ----------------------------
tables = [
    "staging.stg_orders",
    "staging.stg_inventory",
    "staging.stg_warehouse_events",
    "staging.stg_pricing_history"
]


# ----------------------------
# 5. Processing Loop
# ----------------------------
for table in tables:

    print(f"Processing: {table}")

    # Read from staging
    df = spark.read.jdbc(url=jdbc_url, table=table, properties=properties)

    # ----------------------------
    # Transformations
    # ----------------------------
    if table == "staging.stg_orders":
        df = df.withColumn("quantity", F.col("quantity").cast("int")) \
               .withColumn("sales", F.col("sales").cast("double")) \
               .withColumn("discount", F.col("discount").cast("double")) \
               .withColumn("profit", F.col("profit").cast("double")) \
               .withColumn("order_date", F.to_date(F.col("order_date"))) \
               .withColumn("ship_date", F.to_date(F.col("ship_date")))

        output_path = "s3a://datalake/cleaned/orders/"

    elif table == "staging.stg_inventory":
        df = df.withColumn("stock_quantity", F.col("stock_quantity").cast("int")) \
               .withColumn("reorder_point", F.col("reorder_point").cast("int")) \
               .withColumn("safety_stock", F.col("safety_stock").cast("int"))

        output_path = "s3a://datalake/cleaned/inventory/"

    elif table == "staging.stg_warehouse_events":
        df = df.withColumn("quantity", F.col("quantity").cast("int"))

        output_path = "s3a://datalake/cleaned/warehouse_events/"

    elif table == "staging.stg_pricing_history":
        df = df.withColumn("price", F.col("price").cast("double")) \
               .withColumn("discount", F.col("discount").cast("double"))

        output_path = "s3a://datalake/cleaned/pricing_history/"

    else:
        continue

    # ----------------------------
    # Write to MinIO (Parquet)
    # ----------------------------
    df.write \
        .mode("overwrite") \
        .parquet(output_path)

    print(f"Saved to: {output_path}")


spark.stop()