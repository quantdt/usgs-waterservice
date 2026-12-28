"""The DCAT-US 3.0 record is valid and describes the current captures."""

from metadata import build_dcat


def test_record_is_valid_against_the_dcat_us_schema():
    assert build_dcat.validate(build_dcat.build_record()) == []


def test_committed_record_is_up_to_date():
    assert build_dcat.RECORD.read_text(encoding="utf-8") == build_dcat.render(build_dcat.build_record()), (
        "metadata/dcat-us.json is out of date: run python -m metadata.build_dcat"
    )


def test_each_saved_file_has_a_distribution_with_its_checksum():
    record = build_dcat.build_record()
    listed = {d["downloadURL"].split("/captures/", 1)[1]: d["checksum"]["checksumValue"] for d in record["distribution"] if "downloadURL" in d}
    for capture in sorted(build_dcat.CAPTURES.iterdir()):
        for line in (capture / "SHA256SUMS").read_text().splitlines():
            checksum, name = line.split("  ", 1)
            assert listed[f"{capture.name}/{name}"] == checksum


def test_validator_rejects_a_broken_record():
    record = build_dcat.build_record()
    record.pop("title")
    record["contactPoint"]["hasEmail"] = "not-an-email"
    assert len(build_dcat.validate(record)) == 2
