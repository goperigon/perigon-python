"""Unit tests for single-string and multi-string social monitor queries."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from perigon import (
    SignalInstagramQuery,
    SignalLinkedInQuery,
    SignalPodcastQuery,
    SignalRedditQuery,
    SignalTikTokQuery,
    SignalXQuery,
    SignalYoutubeQuery,
    SocialQueryValue,
)


def test_signal_x_query_single_and_multi() -> None:
    single = SignalXQuery(version="V1", query="solar", search_type="LATEST")
    assert single.query == "solar"
    assert single.to_dict() == {
        "version": "V1",
        "query": "solar",
        "searchType": "LATEST",
    }
    assert SignalXQuery.from_json(single.to_json()) == single

    multi_value: SocialQueryValue = ["solar", "wind"]
    multi = SignalXQuery(version="V1", query=multi_value, search_type="TOP")
    assert multi.query == ["solar", "wind"]
    assert multi.to_dict() == {
        "version": "V1",
        "query": ["solar", "wind"],
        "searchType": "TOP",
    }
    assert SignalXQuery.from_dict(multi.to_dict()) == multi
    assert SignalXQuery.from_json(multi.to_json()) == multi

    empty = SignalXQuery(version="V1", query=None, search_type="MEDIA")
    assert empty.query is None
    assert empty.to_dict() == {
        "version": "V1",
        "query": None,
        "searchType": "MEDIA",
    }


def test_signal_reddit_and_linkedin_multi_queries() -> None:
    reddit = SignalRedditQuery.from_dict(
        {"version": "V1", "query": ["gpu", "tpu"], "subreddit": "hardware"}
    )
    assert reddit is not None
    assert reddit.query == ["gpu", "tpu"]
    assert reddit.subreddit == "hardware"
    assert reddit.to_dict() == {
        "version": "V1",
        "query": ["gpu", "tpu"],
        "subreddit": "hardware",
    }

    linkedin = SignalLinkedInQuery(version="V1", keyword=["OpenAI", "Anthropic"])
    assert linkedin.keyword == ["OpenAI", "Anthropic"]
    assert SignalLinkedInQuery.from_dict(linkedin.to_dict()) == linkedin

    linkedin_null = SignalLinkedInQuery.from_dict({"version": "V1", "keyword": None})
    assert linkedin_null is not None
    assert linkedin_null.keyword is None


def test_signal_podcast_youtube_and_oriane_queries() -> None:
    podcast = SignalPodcastQuery(version="V1", query=["ai chips", "gpu supply"])
    assert SignalPodcastQuery.from_json(podcast.to_json()) == podcast

    youtube = SignalYoutubeQuery(
        version="V1", query="battery tech", channel_handles=["mkbhd"]
    )
    assert SignalYoutubeQuery.from_json(youtube.to_json()) == youtube

    keywords = [f"kw{i}" for i in range(60)]
    instagram = SignalInstagramQuery(version=1, keywords=keywords)
    tiktok = SignalTikTokQuery(version=1, keywords=keywords)
    assert instagram.keywords == keywords
    assert tiktok.keywords == keywords


def test_social_query_rejects_non_string_values() -> None:
    with pytest.raises(ValidationError):
        SignalXQuery.model_validate(
            {"version": "V1", "query": 123, "searchType": "TOP"}
        )

    with pytest.raises(ValidationError):
        SignalRedditQuery.model_validate({"version": "V1", "query": ["ok", 42]})
