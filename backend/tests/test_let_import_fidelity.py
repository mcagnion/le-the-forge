"""Public LET IDs are fixed fixtures, independent of the decoder under test."""

import pytest
from marshmallow import ValidationError

from app.routes.import_route import _map_let_build
from app.schemas import BuildCreateSchema
from app.services.importers.lastepochtools_importer import LastEpochToolsImporter


def test_encoded_ring_and_affixes_are_not_guessed():
    missing = []
    gear = LastEpochToolsImporter()._parse_gear({"equipment": {"ring1": {
        "id": "IIwBgTKIMwrQ", "ir": [65, 229, 2], "ur": [],
        "affixes": [{"id": "AAwFgrEA", "tier": 1, "r": 35},
                    {"id": "AAwJgLEA", "tier": 2, "r": 84}],
    }}}, missing)
    assert gear[0]["item_name"] == "Silver Ring"
    assert gear[0]["slot"] == "ring"
    assert gear[0]["rarity"] == "magic"
    assert [(a["id"], a["name"], a["tier"]) for a in gear[0]["affixes"]] == [
        ("45", "Physical Resistance", 1), ("24", "Lightning Resistance", 2),
    ]
    assert gear[0]["affixes"][0]["roll"] == 35
    assert gear[0]["_raw"]["ir"] == [65, 229, 2]
    assert not missing


def test_unique_uses_verified_identity():
    missing = []
    gear = LastEpochToolsImporter()._parse_gear({"equipment": {
        "hands": {"id": "UAzCMoZlI", "ur": [69, 11], "affixes": []},
    }}, missing)
    assert gear[0]["item_name"] == "Avarice (Leather Gloves)"
    assert gear[0]["rarity"] == "unique"
    assert not missing


def test_unknown_encoded_item_is_preserved_without_guess():
    missing = []
    raw = {"id": "Uunknown", "ur": [1], "affixes": [{"id": "Abad", "tier": 2}]}
    gear = LastEpochToolsImporter()._parse_gear({"equipment": {"head": raw}}, missing)
    assert gear[0]["item_name"] is None
    assert gear[0]["affixes"][0]["name"] is None
    assert gear[0]["_raw"] == raw
    assert any(x.startswith("gear_base:") for x in missing)


def test_no_mastery_survives_both_import_paths_and_schema(app):
    raw = {"bio": {"characterClass": 2, "chosenMastery": 0, "level": 13},
           "skillTrees": [{"treeID": "sndr1", "level": 5, "selected": {"15": 4}}]}
    with app.app_context():
        preview = _map_let_build(raw)
    result = LastEpochToolsImporter()._map(raw, "fixture")
    assert result.success
    assert "mastery" not in result.missing_fields
    for mapped in [preview, result.build_data]:
        assert mapped["mastery"] == ""
        assert mapped["skills"][0]["skill_name"] == "Rive"
        assert not BuildCreateSchema().validate({
            "name": "Unmastered Sentinel", "character_class": "Sentinel", "mastery": mapped["mastery"],
        })


@pytest.mark.parametrize("mastery", ["Bogus", "Lich", None])
def test_no_mastery_does_not_relax_other_validation(mastery):
    with pytest.raises(ValidationError):
        BuildCreateSchema().load({
            "name": "Invalid Sentinel", "character_class": "Sentinel", "mastery": mastery,
        })


def test_preview_save_reload_keeps_items_and_no_mastery(client, db):
    raw = {"bio": {"characterClass": 2, "chosenMastery": 0, "level": 13},
           "equipment": {"ring1": {"id": "IIwBgTKIMwrQ", "affixes": []},
                         "weapon1": {"id": "IIwBmDYTKSA", "affixes": []}},
           "idols": [{"id": "IIwBgTAHC00A", "x": 3, "y": 4,
                      "affixes": [{"id": "AIzBMQ", "tier": 1, "r": 70}]}]}
    preview = client.post("/api/import/let/json", json={"build_info": raw})
    assert preview.status_code == 200
    payload = preview.get_json()["data"]["build"]
    payload.pop("_import_meta")
    payload["is_public"] = False
    created = client.post("/api/builds", json=payload)
    assert created.status_code == 201, created.get_json()
    saved = client.get("/api/builds/" + created.get_json()["data"]["slug"]).get_json()["data"]
    assert saved["mastery"] == ""
    assert saved["is_public"] is False
    assert [item["slot"] for item in saved["gear"]] == ["ring", "weapon", "idol_1x2"]
    assert saved["gear"] == payload["gear"]
    assert saved["gear"][2]["_raw"]["x"] == 3


@pytest.mark.parametrize("encoded,slot", [("IIwBgTKIMwrQ", "helmet"), ("Ibroken", "ring1")])
def test_invalid_or_wrong_slot_ids_remain_unresolved(encoded, slot):
    missing = []
    gear = LastEpochToolsImporter()._parse_gear({"equipment": {slot: {"id": encoded}}}, missing)
    assert gear[0]["item_name"] is None
    assert missing


def test_four_low_tier_affixes_do_not_make_an_exalted_item():
    gear = LastEpochToolsImporter()._parse_gear({"equipment": {"ring1": {
        "id": "IIwBgTKIMwrQ", "affixes": [{"id": "AAwFgrEA", "tier": 1}] * 4,
    }}}, [])
    assert gear[0]["rarity"] == "rare"


def test_four_digit_affix_id_resolves():
    missing = []
    gear = LastEpochToolsImporter()._parse_gear({"equipment": {"waist": {
        "id": "IIwBhCYykg", "affixes": [{"id": "AIwBjQ", "tier": 1, "r": 40}],
    }}}, missing)
    assert gear[0]["affixes"][0]["id"] == "1000"
    assert gear[0]["affixes"][0]["name"] == "Maximum Potion Slots and Missing Health gained as Ward on Potion Use"
    assert not missing


def test_update_mastery_round_trip_and_class_validation(client, sample_build, auth_headers):
    url = "/api/builds/" + sample_build.slug
    for mastery in ["", "Lich", ""]:
        updated = client.patch(url, json={"mastery": mastery}, headers=auth_headers)
        assert updated.status_code == 200
        assert client.get(url).get_json()["data"]["mastery"] == mastery
    for invalid in ["Paladin", "Bogus", None]:
        rejected = client.patch(url, json={"mastery": invalid}, headers=auth_headers)
        assert rejected.status_code == 422
        assert client.get(url).get_json()["data"]["mastery"] == ""
