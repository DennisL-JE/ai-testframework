"""Ein Anbieterprotokoll für die beiden freigegebenen Standorte der lokalen Simulation."""

from dataclasses import dataclass
from typing import Any, Literal, Protocol, Self
from urllib.parse import urlsplit

from leitstand_rf.variants import Key
from pydantic import BaseModel, ConfigDict, Field, model_validator

from apps.api.security import vault

BASES = {
    "OpenAI": "http://model:8000/v1",
    "Amber Search": "http://model:8000/api/beta/openai/v1",
}


class Access(BaseModel):
    model_config = ConfigDict(
        frozen=True,
        strict=True,
        extra="forbid",
        allow_inf_nan=False,
        json_schema_extra={
            "examples": [
                {
                    "name": "Labor",
                    "provider": "OpenAI",
                    "base": BASES["OpenAI"],
                    "model": "text-local",
                }
            ]
        },
    )
    name: str = Field(pattern=r"^[\p{L}0-9][\p{L}0-9 _-]{0,47}$")
    provider: Literal["OpenAI", "Amber Search"]
    base: str = Field(min_length=1, max_length=512)
    version: Literal["v1"] = "v1"
    model: str = Field(pattern=r"^[a-zA-Z0-9][a-zA-Z0-9_./:@+-]{0,199}$")
    reference: Key = "model_key"
    active: bool = True
    input_bytes: int = Field(default=65536, ge=128, le=8000000)
    output_tokens: int = Field(default=1024, ge=8, le=64000)
    timeout: int = Field(default=8, ge=1, le=60)
    retries: int = Field(default=1, ge=0, le=4)
    parallel: int = Field(default=2, ge=1, le=16)
    text: bool = True
    images: bool = False
    price_in: float | None = Field(default=None, ge=0, le=10000)
    price_out: float | None = Field(default=None, ge=0, le=10000)
    limit: float | None = Field(default=None, gt=0, le=10000)

    @model_validator(mode="after")
    def location(self) -> Self:
        url = urlsplit(self.base)
        if (
            url.scheme not in ("http", "https")
            or not url.hostname
            or url.hostname.rstrip(".").lower().endswith(".invalid")
            or url.username is not None
            or url.port == 0
            or any(c.isspace() or ord(c) < 32 or c in "?#\\" for c in self.base)
        ):
            raise ValueError(
                "HTTP-Adresse ohne Anmeldedaten, Abfrage oder Fragment erforderlich"
            )
        if (self.price_in is None) != (self.price_out is None) or (
            self.limit and self.price_in is None
        ):
            raise ValueError("Bitte beide Preise ergänzen")
        return self


@dataclass(frozen=True)
class Reply:
    answer: str
    prompt: int | None
    completion: int | None


class ProviderAdapter(Protocol):
    def request(self, access: Access, parts: list[dict], probe: bool) -> Reply: ...


class ProviderError(Exception):
    def __init__(self, retry: bool):
        self.retry = retry


class OpenAICompatible:
    def request(self, access: Access, parts: list[dict], probe: bool) -> Reply:
        import httpx2
        import openai

        # Eine freie Konfigurationsadresse ist keine Freigabe für Netzwerkverkehr.
        if access.base != BASES[access.provider] or access.reference != "model_key":
            raise ProviderError(False)
        try:
            with openai.OpenAI(
                api_key=vault.resolve(access.reference).value,
                base_url=access.base,
                max_retries=0,
                timeout=access.timeout,
                http_client=httpx2.Client(follow_redirects=False, trust_env=False),
            ) as client:
                if probe and not any(
                    m.id == access.model for m in client.models.list().data
                ):
                    raise ProviderError(False)
                messages: Any = [{"role": "user", "content": parts}]
                reply = client.chat.completions.create(
                    model=access.model,
                    messages=messages,
                    max_completion_tokens=access.output_tokens,
                )
                if (
                    not reply.choices
                    or not reply.choices[0].message.content
                    or reply.choices[0].finish_reason != "stop"
                ):
                    raise ProviderError(False)
                usage = reply.usage
                return Reply(
                    reply.choices[0].message.content,
                    usage.prompt_tokens if usage else None,
                    usage.completion_tokens if usage else None,
                )
        except openai.APIStatusError as error:
            raise ProviderError(
                error.status_code in (408, 429) or error.status_code >= 500
            ) from None
        except openai.APIConnectionError:
            raise ProviderError(True) from None
        except (
            openai.OpenAIError,
            ValueError,
            KeyError,
            OSError,
            AttributeError,
            TypeError,
        ):
            raise ProviderError(False) from None
