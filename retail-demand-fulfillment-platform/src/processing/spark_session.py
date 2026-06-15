from pyspark import SparkContext
from pyspark.sql import SparkSession
import os
from dotenv import load_dotenv

load_dotenv()

def get_spark_session(app_name="RetailAnalytics"):
    master = os.getenv("SPARK_MASTER", "local[*]")
    jars_dir = os.getenv("SPARK_JARS_DIR", "/opt/spark/jars")

    # Try to find postgres jar in common locations if not in ENV
    if not os.path.exists(jars_dir):
        jars_dir = "/opt/bitnami/spark/jars"

    # Reset any stopped SparkContext so getOrCreate() can create a fresh session.
    try:
        sc = SparkContext._active_spark_context
        if sc is not None and sc._jsc is not None and sc._jsc.sc().isStopped():
            SparkContext._active_spark_context = None
            SparkSession._instantiatedSession = None
    except Exception:
        pass

    postgres_jar = f"{jars_dir}/postgresql-42.6.0.jar"

    builder = SparkSession.builder \
        .appName(app_name) \
        .master(master)

    if os.path.exists(postgres_jar):
        builder = builder \
            .config("spark.jars", postgres_jar) \
            .config("spark.driver.extraClassPath", postgres_jar)

    # Add configurations for Windows volume mount issues (rename failure)
    builder = builder \
        .config("spark.hadoop.mapreduce.fileoutputcommitter.algorithm.version", "2") \
        .config("spark.hadoop.mapreduce.fileoutputcommitter.cleanup-failures.ignored", "true") \
        .config("spark.speculation", "false")

    spark = builder.getOrCreate()

    return spark
