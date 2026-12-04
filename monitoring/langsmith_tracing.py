import os
from langsmith import Client
from langchain_core.tracers import LangChainTracer
from config import (
    LANGSMITH_TRACING,
    LANGSMITH_API_KEY,
    LANGSMITH_PROJECT,
    LANGSMITH_ENDPOINT
)

def setup_langsmith():
    os.environ["LANGSMITH_TRACING"] = str(LANGSMITH_TRACING).lower()
    os.environ["LANGSMITH_PROJECT"] = LANGSMITH_PROJECT

    if LANGSMITH_API_KEY:
        os.environ["LANGSMITH_API_KEY"] = LANGSMITH_API_KEY

    os.environ["LANGSMITH_ENDPOINT"] = LANGSMITH_ENDPOINT

    if not LANGSMITH_API_KEY:
        return None

    return Client(
        api_key=LANGSMITH_API_KEY,
        api_url=LANGSMITH_ENDPOINT
    )


def get_langsmith_tracer():
    if str(LANGSMITH_TRACING).lower() != "true":
        return None

    if not LANGSMITH_API_KEY:
        return None

    client = setup_langsmith()

    return LangChainTracer(
        project_name=LANGSMITH_PROJECT,
        client=client
    )


def get_trace_config():
    tracer = get_langsmith_tracer()

    if tracer is None:
        return {}

    return {
        "callbacks": [tracer],
        "tags": ["ResearchAssistance"],
        "metadata": {
            "project": LANGSMITH_PROJECT
        }
    }
