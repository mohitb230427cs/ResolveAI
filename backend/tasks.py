"""Optional scheduled Redis/Celery worker for fictional SLA monitoring."""
import os
from celery import Celery
from .store import monitor_all
app=Celery("resolveai",broker=os.getenv("REDIS_URL","redis://localhost:6379/0"))
app.conf.beat_schedule={"sla-every-minute":{"task":"backend.tasks.sla_check","schedule":60.0}}
app.conf.task_serializer="json"
app.conf.accept_content=["json"]
app.conf.timezone="UTC"
@app.task(name="backend.tasks.sla_check")
def sla_check():return monitor_all()
