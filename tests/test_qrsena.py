import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from qrsena import BrandConfig, build, check_scan, make_qr, review_link
from qrsena.links import describe_link, resolve_link
from qrsena.web.app import app

EXAMPLE = Path(__file__).parent.parent / "examples" / "cafe-la-arepa.json"
PLACE_ID = "ChIJN1t_tDeuEmsRUsoyG83frY4"


def test_review_link_from_place_id():
    link = review_link(PLACE_ID)
    assert link == f"https://search.google.com/local/writereview?placeid={PLACE_ID}"
    assert describe_link(link) == "google_review"


def test_resolve_link_keeps_urls_and_rejects_garbage():
    assert resolve_link("https://g.page/r/abc/review") == "https://g.page/r/abc/review"
    with pytest.raises(ValueError):
        resolve_link("not a place id")


def test_styled_qr_scans_with_logo():
    link = review_link(PLACE_ID)
    img = make_qr(link, Path(EXAMPLE).parent / "cafe-la-arepa-logo.png")
    report = check_scan(img, link, background="#FFFDF9")
    assert report.ok and report.ok_small


def test_low_contrast_qr_is_reported():
    link = review_link(PLACE_ID)
    img = make_qr(link, center_color="#FFF8E0", edge_color="#FFF4D0")
    assert not check_scan(img, link, background="#FFFFFF").ok


def test_config_requires_locations():
    with pytest.raises(ValueError):
        BrandConfig.from_dict({"brand_name": "X", "locations": []})


def test_build_from_example(tmp_path):
    result = build(BrandConfig.from_file(EXAMPLE), tmp_path)
    assert result.ok
    assert set(result.files) == {"a4", "a5", "png", "svg"}
    assert len(result.files["png"]) == 3
    for paths in result.files.values():
        for path in paths:
            assert Path(path).stat().st_size > 0


def test_web_build_endpoint():
    client = TestClient(app)
    config = json.loads(EXAMPLE.read_text(encoding="utf-8"))
    config.pop("logo")
    response = client.post("/api/build", data={"config": json.dumps(config)})
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["ok"]
    assert client.get(data["preview"]).status_code == 200
    assert client.get(data["zip"]).headers["content-type"] == "application/zip"


def test_web_rejects_bad_config():
    client = TestClient(app)
    response = client.post("/api/build", data={"config": json.dumps({"brand_name": "X", "locations": []})})
    assert response.status_code == 422
