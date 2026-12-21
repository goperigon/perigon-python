"""Unit tests for monitor dataSchema oneOf discriminator read/write round-trips."""

from __future__ import annotations

import json
from typing import Any

import httpx
import pytest
import respx
from pydantic import ValidationError

from perigon import (
    ArrayElementSpec,
    ArraySpec,
    BooleanSpec,
    DateSpec,
    DatetimeSpec,
    EnumSpec,
    IntegerProperty,
    MonitorResult,
    NumberProperty,
    ObjectSpec,
    PrimitiveSpec,
    SignalApiCreateBody,
    SignalMonitoringPlanDataSchema,
    SignalMonitoringPlanDataSchemaSchemaValue,
    StringSpec,
    UrlSpec,
    V1Api,
)


def _full_data_schema_payload() -> dict[str, Any]:
    return {
        "version": "V1",
        "allowExtra": False,
        "schema": {
            "company": {
                "type": "STRING",
                "description": "Company name",
                "nullable": False,
                "required": True,
            },
            "isPublic": {"type": "BOOLEAN", "description": "Public company"},
            "announcedDate": {"type": "DATE"},
            "publishedAt": {"type": "DATETIME"},
            "status": {"type": "ENUM", "values": ["ANNOUNCED", "COMPLETED"]},
            "headcount": {"type": "INTEGER", "minimum": 0},
            "dealValue": {"type": "NUMBER", "minimum": 0.0},
            "sourceUrl": {"type": "URL"},
            "tags": {
                "type": "ARRAY",
                "element": {"type": "STRING", "description": "Tag"},
            },
            "participants": {
                "type": "ARRAY",
                "element": {
                    "type": "OBJECT",
                    "shape": {
                        "name": {"type": "STRING"},
                        "role": {"type": "ENUM", "values": ["BUYER", "SELLER"]},
                    },
                },
            },
            "metadata": {
                "type": "OBJECT",
                "allowExtra": True,
                "shape": {
                    "region": {"type": "STRING"},
                    "confidence": {"type": "NUMBER"},
                    "verified": {"type": "BOOLEAN"},
                },
            },
        },
    }


def _assert_all_ten_variants(schema: SignalMonitoringPlanDataSchema) -> None:
    fields = schema.var_schema
    assert isinstance(fields["company"].actual_instance, StringSpec)
    assert fields["company"].actual_instance.description == "Company name"
    assert isinstance(fields["isPublic"].actual_instance, BooleanSpec)
    assert isinstance(fields["announcedDate"].actual_instance, DateSpec)
    assert isinstance(fields["publishedAt"].actual_instance, DatetimeSpec)
    assert isinstance(fields["status"].actual_instance, EnumSpec)
    assert fields["status"].actual_instance.values == ["ANNOUNCED", "COMPLETED"]
    assert isinstance(fields["headcount"].actual_instance, IntegerProperty)
    assert isinstance(fields["dealValue"].actual_instance, NumberProperty)
    assert isinstance(fields["sourceUrl"].actual_instance, UrlSpec)

    tags = fields["tags"].actual_instance
    assert isinstance(tags, ArraySpec)
    assert isinstance(tags.element.actual_instance, StringSpec)
    assert tags.element.actual_instance.description == "Tag"

    participants = fields["participants"].actual_instance
    assert isinstance(participants, ArraySpec)
    participant_obj = participants.element.actual_instance
    assert isinstance(participant_obj, ObjectSpec)
    assert isinstance(participant_obj.shape["name"].actual_instance, StringSpec)
    assert isinstance(participant_obj.shape["role"].actual_instance, EnumSpec)
    assert participant_obj.shape["role"].actual_instance.values == ["BUYER", "SELLER"]

    metadata = fields["metadata"].actual_instance
    assert isinstance(metadata, ObjectSpec)
    assert metadata.allow_extra is True
    assert isinstance(metadata.shape["region"].actual_instance, StringSpec)
    assert isinstance(metadata.shape["confidence"].actual_instance, NumberProperty)
    assert isinstance(metadata.shape["verified"].actual_instance, BooleanSpec)


def test_data_schema_model_validate_from_dict_and_from_json() -> None:
    payload = _full_data_schema_payload()

    via_validate = SignalMonitoringPlanDataSchema.model_validate(payload)
    _assert_all_ten_variants(via_validate)

    via_from_dict = SignalMonitoringPlanDataSchema.from_dict(payload)
    assert via_from_dict is not None
    _assert_all_ten_variants(via_from_dict)

    via_from_json = SignalMonitoringPlanDataSchema.from_json(json.dumps(payload))
    assert via_from_json is not None
    _assert_all_ten_variants(via_from_json)

    assert via_validate == via_from_dict == via_from_json


def test_create_monitor_api_serializes_and_deserializes_data_schema() -> None:
    wire_schema = {
        "version": "V1",
        "schema": {
            "company": {"type": "STRING", "description": "Company name"},
            "tags": {"type": "ARRAY", "element": {"type": "STRING"}},
            "meta": {
                "type": "OBJECT",
                "shape": {"owner": {"type": "ENUM", "values": ["A", "B"]}},
            },
        },
    }
    response_payload = {
        "data": {
            "id": "00000000-0000-0000-0000-000000000001",
            "name": "Deal Monitor",
            "status": "DRAFT",
            "classificationType": "EVENT",
            "dataSchema": wire_schema,
        }
    }

    route = respx.post("https://api.perigon.io/v1/api/monitors").mock(
        return_value=httpx.Response(200, json=response_payload)
    )

    body = SignalApiCreateBody(
        name="Deal Monitor",
        classification_type="EVENT",
        monitoring_objective="Track M&A deals",
        data_schema=SignalMonitoringPlanDataSchema(
            version="V1",
            var_schema={
                "company": SignalMonitoringPlanDataSchemaSchemaValue(
                    StringSpec(type="STRING", description="Company name")
                ),
                "tags": SignalMonitoringPlanDataSchemaSchemaValue(
                    ArraySpec(
                        type="ARRAY",
                        element=ArrayElementSpec(StringSpec(type="STRING")),
                    )
                ),
                "meta": SignalMonitoringPlanDataSchemaSchemaValue(
                    ObjectSpec(
                        type="OBJECT",
                        shape={
                            "owner": PrimitiveSpec(
                                EnumSpec(type="ENUM", values=["A", "B"])
                            )
                        },
                    )
                ),
            },
        ),
    )

    with V1Api(api_key="test-key") as api:
        result = api.create_monitor_api(signal_api_create_body=body)

    sent = json.loads(route.calls.last.request.content)
    assert sent["dataSchema"] == wire_schema
    assert "actual_instance" not in route.calls.last.request.content.decode()

    assert isinstance(result, MonitorResult)
    assert result.data is not None
    assert result.data.data_schema is not None
    returned_fields = result.data.data_schema.var_schema
    assert isinstance(returned_fields["company"].actual_instance, StringSpec)
    assert returned_fields["company"].actual_instance.description == "Company name"
    tags = returned_fields["tags"].actual_instance
    assert isinstance(tags, ArraySpec)
    assert isinstance(tags.element.actual_instance, StringSpec)
    meta = returned_fields["meta"].actual_instance
    assert isinstance(meta, ObjectSpec)
    assert isinstance(meta.shape["owner"].actual_instance, EnumSpec)
    assert meta.shape["owner"].actual_instance.values == ["A", "B"]


def test_data_schema_rejects_missing_or_unknown_discriminator() -> None:
    with pytest.raises((ValidationError, ValueError)):
        SignalMonitoringPlanDataSchemaSchemaValue.model_validate(
            {"description": "missing type"}
        )

    with pytest.raises((ValidationError, ValueError)):
        SignalMonitoringPlanDataSchemaSchemaValue.model_validate({"type": "UNKNOWN"})

    with pytest.raises((ValidationError, ValueError)):
        ArrayElementSpec.from_dict({"type": "ARRAY"})

    with pytest.raises((ValidationError, ValueError)):
        PrimitiveSpec.from_dict({"type": "OBJECT"})
