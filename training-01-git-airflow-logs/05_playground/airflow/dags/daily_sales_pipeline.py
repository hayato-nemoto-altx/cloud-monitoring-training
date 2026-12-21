"""第5コマ用サンプルDAG①：日次売上データ取り込みパイプライン（4つのTaskが順番に動く基本構成）"""
from datetime import datetime, timedelta
import json
from airflow import DAG
from airflow.operators.python import PythonOperator


def log_step(task_name: str, detail_msg: str):
    payload = {
        "source": "amazon_mwaa",
        "account_tag": "hubble",
        "env": "stg",
        "dag_id": "daily_sales_pipeline",
        "task_id": task_name,
        "status": "info",
        "message": detail_msg,
    }
    print(json.dumps(payload, ensure_ascii=False))


with DAG(
    dag_id="daily_sales_pipeline",
    description="S3からCSVを取得して検査・DWHロードを行う基本DAG",
    start_date=datetime(2026, 1, 1),
    schedule=None,
    catchup=False,
    default_args={"owner": "training", "retries": 1, "retry_delay": timedelta(seconds=10)},
    tags=["vol1", "hubble"],
) as dag:

    t1_extract = PythonOperator(
        task_id="extract_csv_from_s3",
        python_callable=log_step,
        op_kwargs={"task_name": "extract_csv_from_s3", "detail_msg": "S3から日次売上CSVを取得完了 (rows=12450)"},
    )

    t2_validate = PythonOperator(
        task_id="validate_csv_schema",
        python_callable=log_step,
        op_kwargs={"task_name": "validate_csv_schema", "detail_msg": "CSVカラム数・型チェックOK"},
    )

    t3_load = PythonOperator(
        task_id="load_to_snowflake",
        python_callable=log_step,
        op_kwargs={"task_name": "load_to_snowflake", "detail_msg": "Snowflake MART.DAILY_SALES へのロード完了"},
    )

    t4_notify = PythonOperator(
        task_id="notify_completion",
        python_callable=log_step,
        op_kwargs={"task_name": "notify_completion", "detail_msg": "日次売上バッチ完了通知を送信"},
    )

    t1_extract >> t2_validate >> t3_load >> t4_notify
