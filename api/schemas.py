"""Request and response models."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class AnalyzeRequest(BaseModel):
    """Text to analyze."""

    text: str = Field(description="Shona, English or mixed text.", examples=["Ndafara zvikuru"])


class Sentiment(BaseModel):
    """Overall sentiment of the text."""

    label: Literal["positive", "negative", "neutral", "unknown"] = Field(
        description=(
            "'unknown' means no word was recognized; 'neutral' means recognized words balanced out."
        )
    )
    score: float = Field(ge=-1, le=1, description="Mean score of the recognized terms.")
    method: str


class MatchedExpression(BaseModel):
    """A word that contributed to the score."""

    text: str
    language: str
    polarity: Literal["positive", "negative", "neutral"]
    score: float


class HeldExpression(BaseModel):
    """A word found in the lexicon but kept out of scoring until it is reviewed."""

    text: str
    reason: str


class AnalyzeResponse(BaseModel):
    """Result of analyzing one text."""

    input: str
    sentiment: Sentiment
    matched_expressions: list[MatchedExpression]
    held_expressions: list[HeldExpression]
    token_count: int
    coverage: float = Field(ge=0, le=1, description="Share of words that contributed to the score.")
    model_version: str
    data_version: str


class Health(BaseModel):
    """Liveness response."""

    status: Literal["ok"]


class Version(BaseModel):
    """Versions of the code and data in this deployment."""

    model_version: str
    data_version: str
