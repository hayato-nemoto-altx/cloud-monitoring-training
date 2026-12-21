"""Vol.4 第1コマ用サンプルDAG：NovaMart 日次データマート構築パイプライン"""
from datetime import datetime, timedelta
import json
from airflow import DAG
from airflow.models.param import Param
from airflow.operators.python import PythonOperator


def emit_task_log(task_id: str, status: str, try_number: int, message: str):
    payload = {
        "source": "airflow.task",
        "env": "prod",
        "dag_id": "novamart_daily_mart_etl",
        "task_id": task_id,
        "try_number": try_number,
        "status": status,
        "message": message,
    }
    print(json.dumps(payload, ensure_ascii=False))


def extract_orders(**context):
    ti = context["ti"]
    emit_task_log("extract_orders_s3", "info", ti.try_number, "S3から日次注文・在庫CSVファイルを取得完了")


def load_orders_raw(**context):
    ti = context["ti"]
    # 1回目の試行(try_number==1)では一時的な通信タイムアウトを起こし、自動リトライ(up_for_retry -> 2回目で成功)を体験する
    if ti.try_number == 1:
        emit_task_log("load_orders_snowflake_raw", "warn", ti.try_number, "一時的な通信応答遅延が発生。自動リトライを予約します")
        raise RuntimeError("Transient network timeout while connecting to Snowflake endpoint (will retry)")
    emit_task_log("load_orders_snowflake_raw", "info", ti.try_number, "リトライ2回目で Snowflake RAW.ORDERS へのロード完了")


def load_inventory_raw(**context):
    ti = context["ti"]
    should_fail = context["params"].get("fail_inventory_load", False)
    if should_fail:
        emit_task_log(
            "load_inventory_snowflake_raw",
            "error",
            ti.try_number,
            "CSVカラム数不一致(CSV_COLUMN_MISMATCH)のため Snowflake RAW.INVENTORY へのロード失敗",
        )
        raise RuntimeError("Fatal schema error: CSV_COLUMN_MISMATCH on warehouse inventory file")
    emit_task_log("load_inventory_snowflake_raw", "info", ti.try_number, "Snowflake RAW.INVENTORY へのロード完了")


def build_sales_mart(**context):
    ti = context["ti"]
    emit_task_log("build_daily_sales_mart", "info", ti.try_number, "MART.DAILY_SALES_SUMMARY の集計更新が正常完了しました")


with DAG(
    dag_id="novamart_daily_mart_etl",
    description="S3からSnowflake RAW層へロードし日次売上マートを更新するETLパイプライン",
    start_date=datetime(2026, 1, 1),
    schedule=None,
    catchup=False,
    params={
        "fail_inventory_load": Param(
            False,
            type="boolean",
            description="Trueにすると load_inventory_snowflake_raw を確定失敗(failed)させ、後続スキップ(upstream_failed)を再現します",
        )
    },
    default_args={"owner": "novamart-data", "retries": 1, "retry_delay": timedelta(seconds=8)},
    tags=["vol4", "novamart", "dwh"],
) as dag:

    t_extract = PythonOperator(task_id="extract_orders_s3", python_callable=extract_orders)
    t_load_orders = PythonOperator(task_id="load_orders_snowflake_raw", python_callable=load_orders_raw)
    t_load_inv = PythonOperator(task_id="load_inventory_snowflake_raw", python_callable=load_inventory_raw)
    t_build_mart = PythonOperator(task_id="build_daily_sales_mart", python_callable=build_sales_mart)

    t_extract >> [t_load_orders, t_load_inv] >> t_build_mart
