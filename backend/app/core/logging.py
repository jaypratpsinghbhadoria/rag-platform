
import logging
import sys
import uuid
from contextvars import ContextVar

trace_id_var: ContextVar[str] = ContextVar('trace_id', default='-')


class TraceFilter(logging.Filter):
    def filter(self, record):
        record.trace_id = trace_id_var.get('-')
        return True


def setup_logging(level: str = 'INFO'):
    handler = logging.StreamHandler(sys.stdout)
    fmt = logging.Formatter('%(asctime)s %(levelname)s [%(trace_id)s] %(name)s: %(message)s')
    handler.setFormatter(fmt)
    handler.addFilter(TraceFilter())
    root = logging.getLogger()
    root.handlers = [handler]
    root.setLevel(level)
    for name in ['uvicorn', 'uvicorn.error', 'uvicorn.access']:
        logging.getLogger(name).handlers = [handler]
    return root


def get_logger(name: str) -> logging.Logger:
    return logging.getLogger(name)


def new_trace_id() -> str:
    tid = str(uuid.uuid4())
    trace_id_var.set(tid)
    return tid
