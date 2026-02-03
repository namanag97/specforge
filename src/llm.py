"""Enterprise LLM client with retry, caching, rate limiting, and audit logging."""

import time
import hashlib
import json
from typing import Optional, List, Dict, Any
from openai import OpenAI, RateLimitError, APIError
import structlog

from src.config import settings
from src.audit import AuditLogger

logger = structlog.get_logger()

# Initialize OpenAI client for GLM
client = OpenAI(
    api_key=settings.glm_api_key,
    base_url=settings.glm_base_url,
    timeout=settings.glm_timeout
)

# Simple in-memory cache (could be Redis in production)
_cache: Dict[str, tuple[str, float]] = {}


class RateLimiter:
    """Simple token bucket rate limiter."""

    def __init__(self, requests_per_minute: int):
        self.requests_per_minute = requests_per_minute
        self.tokens = requests_per_minute
        self.last_update = time.time()

    def acquire(self):
        """Acquire a token, blocking if necessary."""
        while True:
            now = time.time()
            elapsed = now - self.last_update

            # Refill tokens
            self.tokens = min(
                self.requests_per_minute,
                self.tokens + (elapsed * self.requests_per_minute / 60)
            )
            self.last_update = now

            if self.tokens >= 1:
                self.tokens -= 1
                return

            # Wait before retrying
            time.sleep(1)


# Global rate limiter
rate_limiter = RateLimiter(settings.rate_limit_requests_per_minute) if settings.rate_limit_enabled else None


def _cache_key(messages: List[Dict], temperature: float, model: str) -> str:
    """Generate cache key from request parameters."""
    key_data = {
        "messages": messages,
        "temperature": temperature,
        "model": model
    }
    key_str = json.dumps(key_data, sort_keys=True)
    return hashlib.sha256(key_str.encode()).hexdigest()


def _get_cached(cache_key: str) -> Optional[str]:
    """Get cached response if valid."""
    if not settings.cache_enabled:
        return None

    if cache_key in _cache:
        response, timestamp = _cache[cache_key]
        if time.time() - timestamp < settings.cache_ttl:
            logger.info("cache_hit", cache_key=cache_key[:8])
            return response
        else:
            # Expired
            del _cache[cache_key]

    return None


def _set_cache(cache_key: str, response: str):
    """Cache a response."""
    if settings.cache_enabled:
        _cache[cache_key] = (response, time.time())


def chat(
    messages: List[Dict[str, str]],
    temperature: float = 0.7,
    auditor: Optional[AuditLogger] = None,
    cache: bool = True
) -> str:
    """
    Send messages to GLM with retry, caching, rate limiting, and audit logging.

    Args:
        messages: List of message dicts with 'role' and 'content'
        temperature: Sampling temperature (0.0-1.0)
        auditor: Optional audit logger for tracking
        cache: Whether to use caching

    Returns:
        Response content as string

    Raises:
        APIError: If all retries fail
    """
    # Validate API key
    if not settings.validate_api_key():
        raise ValueError("GLM_API_KEY not set. Please set GLM_API_KEY environment variable.")

    # Check cache first
    cache_key = _cache_key(messages, temperature, settings.glm_model)
    if cache:
        cached_response = _get_cached(cache_key)
        if cached_response:
            if auditor:
                auditor.log_llm_call(
                    model=settings.glm_model,
                    prompt_tokens=0,
                    completion_tokens=0,
                    latency_ms=0,
                    cached=True
                )
            return cached_response

    # Rate limiting
    if rate_limiter:
        rate_limiter.acquire()

    # Retry logic
    last_error = None
    for attempt in range(settings.glm_max_retries):
        try:
            start_time = time.time()

            response = client.chat.completions.create(
                model=settings.glm_model,
                messages=messages,
                temperature=temperature
            )

            latency_ms = int((time.time() - start_time) * 1000)
            content = response.choices[0].message.content

            # Log to audit
            if auditor:
                auditor.log_llm_call(
                    model=settings.glm_model,
                    prompt_tokens=response.usage.prompt_tokens if hasattr(response, 'usage') else 0,
                    completion_tokens=response.usage.completion_tokens if hasattr(response, 'usage') else 0,
                    latency_ms=latency_ms,
                    success=True,
                    cached=False
                )

            # Cache successful response
            if cache:
                _set_cache(cache_key, content)

            logger.info(
                "llm_call_success",
                model=settings.glm_model,
                latency_ms=latency_ms,
                attempt=attempt + 1
            )

            return content

        except RateLimitError as e:
            last_error = e
            wait_time = (2 ** attempt) * 5  # Exponential backoff: 5s, 10s, 20s
            logger.warning(
                "llm_rate_limit",
                attempt=attempt + 1,
                wait_time=wait_time
            )
            time.sleep(wait_time)

        except APIError as e:
            last_error = e
            logger.error(
                "llm_api_error",
                error=str(e),
                attempt=attempt + 1
            )

            if attempt < settings.glm_max_retries - 1:
                time.sleep(2 ** attempt)  # Exponential backoff
            else:
                if auditor:
                    auditor.log_llm_call(
                        model=settings.glm_model,
                        prompt_tokens=0,
                        completion_tokens=0,
                        latency_ms=0,
                        success=False,
                        error_message=str(e)
                    )

        except Exception as e:
            last_error = e
            logger.error("llm_unexpected_error", error=str(e))

            if auditor:
                auditor.log_llm_call(
                    model=settings.glm_model,
                    prompt_tokens=0,
                    completion_tokens=0,
                    latency_ms=0,
                    success=False,
                    error_message=str(e)
                )
            raise

    # All retries failed
    error_msg = f"Failed after {settings.glm_max_retries} attempts: {last_error}"
    logger.error("llm_all_retries_failed", error=error_msg)
    raise APIError(error_msg)


def clear_cache():
    """Clear the LLM response cache."""
    global _cache
    _cache = {}
    logger.info("cache_cleared")
