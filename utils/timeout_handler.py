import asyncio
import inspect
from config import (
    SEARCH_TIMEOUT,
    EXTRACTION_TIMEOUT,
    LLM_TIMEOUT,
    DOCUMENT_TIMEOUT,
    RETRIEVAL_TIMEOUT,
    WORKFLOW_TIMEOUT)

async def run_with_timeout(function, *args, timeout=None, **kwargs):
    if timeout is None:
        raise ValueError("A timeout value must be provided.")

    if inspect.iscoroutinefunction(function):
        return await asyncio.wait_for(
            function(*args, **kwargs),
            timeout=timeout)
    return await asyncio.wait_for(
        asyncio.to_thread(function, *args, **kwargs), timeout=timeout)

async def run_search(function, *args, **kwargs):
    return await run_with_timeout(
        function,
        *args,
        timeout=SEARCH_TIMEOUT,
        **kwargs)

async def run_extraction(function, *args, **kwargs):
    return await run_with_timeout(
        function,
        *args,
        timeout=EXTRACTION_TIMEOUT,
        **kwargs)

async def run_llm(function, *args, **kwargs):
    return await run_with_timeout(
        function,
        *args,
        timeout=LLM_TIMEOUT,
        **kwargs)

async def run_document_processing(function, *args, **kwargs):
    return await run_with_timeout(
        function,
        *args,
        timeout=DOCUMENT_TIMEOUT,
        **kwargs)

async def run_retrieval(function, *args, **kwargs):
    return await run_with_timeout(
        function,
        *args,
        timeout=RETRIEVAL_TIMEOUT,
        **kwargs)

async def run_workflow(function, *args, **kwargs):
    return await run_with_timeout(
        function,
        *args,
        timeout=WORKFLOW_TIMEOUT,
        **kwargs)