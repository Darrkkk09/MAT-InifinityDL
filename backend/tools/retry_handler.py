import asyncio


# Used to retry an async function on temporary failures
async def retry_async(func, max_attempts: int = 3, delay_seconds: float = 1.0):
    last_error = None

    for attempt in range(1, max_attempts + 1):
        try:
            result = await func()
            return result, attempt
        except Exception as error:
            last_error = error
            if attempt < max_attempts:
                await asyncio.sleep(delay_seconds)

    raise last_error
