"""第6コマ用サンプルDAG②：1つの親DAG配下に複数の連携先コンポーネント（Task）が並列でぶら下がる実践構成"""
from datetime import datetime, timedelta
import json
from airflow import DAG
from airflow.models.param import Param
from airflow.operators.python import PythonOperator


def fetch_data():
    print(json.dumps({
        "source": "amazon_mwaa",
        "account_tag": "hakuryuu",
        "dag_id": "delivery_system_integration",
        "task_id": "fetch_source_data",
        "status": "info",
        "message": "連携対象データ 5,200件を抽出しました",
    }, ensure_ascii=False))


def run_connector(component_name: str, **context):
    should_fail = context["params"].get("fail_rcspush", True)
    if component_name == "rcspush_mpf_api_executor" and should_fail:
        print(json.dumps({
            "source": "amazon_mwaa",
            "account_tag": "hakuryuu",
            "dag_id": "delivery_system_integration",
            "task_id": component_name,
            "status": "error",
            "message": "外部API認証トークン期限切れのため連携失敗",
        }, ensure_ascii=False))
        raise RuntimeError(f"[{component_name}] API authentication token expired")

    print(json.dumps({
        "source": "amazon_mwaa",
        "account_tag": "hakuryuu",
        "dag_id": "delivery_system_integration",
        "task_id": component_name,
        "status": "info",
        "message": f"{component_name} の外部連携が正常完了しました",
    }, ensure_ascii=False))


def update_audit():
    print(json.dumps({
        "source": "amazon_mwaa",
        "account_tag": "hakuryuu",
        "dag_id": "delivery_system_integration",
        "task_id": "update_audit_log",
        "status": "info",
        "message": "全コンポーネント連携成功・監査テーブル更新完了",
    }, ensure_ascii=False))


with DAG(
    dag_id="delivery_system_integration",
    description="1つのDAG内に複数の対向先連携Taskを持つマルチコンポーネントDAG",
    start_date=datetime(2026, 1, 1),
    schedule=None,
    catchup=False,
    params={
        "fail_rcspush": Param(
            True,
            type="boolean",
            description="Trueにすると rcspush_mpf_api_executor タスクを意図的に失敗させます（Falseで全タスク成功）",
        )
    },
    default_args={"owner": "training", "retries": 1, "retry_delay": timedelta(seconds=15)},
    tags=["vol1", "hakuryuu"],
) as dag:

    t_fetch = PythonOperator(task_id="fetch_source_data", python_callable=fetch_data)

    t_nexus = PythonOperator(
        task_id="nexus_connector",
        python_callable=run_connector,
        op_kwargs={"component_name": "nexus_connector"},
    )

    t_rcspush = PythonOperator(
        task_id="rcspush_mpf_api_executor",
        python_callable=run_connector,
        op_kwargs={"component_name": "rcspush_mpf_api_executor"},
    )

    t_offer = PythonOperator(
        task_id="offer_sync_worker",
        python_callable=run_connector,
        op_kwargs={"component_name": "offer_sync_worker"},
    )

    t_audit = PythonOperator(task_id="update_audit_log", python_callable=update_audit)

    t_fetch >> [t_nexus, t_rcspush, t_offer] >> t_audit
