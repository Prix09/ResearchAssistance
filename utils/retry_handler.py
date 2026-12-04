from tenacity import ( retry, stop_after_attempt, wait_random_exponential,
retry_if_exception_type)
from config import MAX_RETRIES

def with_retry(function):
    return retry(
        stop=stop_after_attempt(MAX_RETRIES),
        wait=wait_random_exponential(
            multiplier=1,
            max=4
        ),
        retry=retry_if_exception_type(
            (TimeoutError, ConnectionError)
        ),
        reraise=True
    )(function)