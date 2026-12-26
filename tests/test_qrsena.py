import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from qrsena import BrandConfig, build, check_scan, make_qr, review_link
from qrsena.links import describe_link, resolve_link
from qrsena.web import guide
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


def test_web_preview_endpoint():
    client = TestClient(app)
    config = json.loads(EXAMPLE.read_text(encoding="utf-8"))
    config.pop("logo")
    logo = (EXAMPLE.parent / "cafe-la-arepa-logo.png").read_bytes()
    response = client.post(
        "/api/preview",
        data={"config": json.dumps(config), "index": "1"},
        files={"logo": ("logo.png", logo, "image/png")},
    )
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["preview"].startswith("data:image/jpeg;base64,")
    assert data["scan"]["ok"]


def test_web_build_endpoint():
    client = TestClient(app)
    config = json.loads(EXAMPLE.read_text(encoding="utf-8"))
    config.pop("logo")
    response = client.post("/api/build", data={"config": json.dumps(config)})
    assert response.status_code == 200, response.text
    data = response.json()
    assert data["ok"]
    assert client.get(data["files"]["a4"][0]).status_code == 200
    assert client.get(data["zip"]).headers["content-type"] == "application/zip"
    assert client.get("/files/not-a-job/x.pdf").status_code == 404


def test_web_rejects_bad_input():
    client = TestClient(app)
    bad = [
        {"brand_name": "X", "locations": []},
        {"brand_name": "X" * 500, "locations": [{"name": "A", "link": "https://g.page/r/x/review"}]},
        {"brand_name": "X", "palette": {"primary": "red;"}, "locations": [{"name": "A", "link": "https://g.page/r/x/review"}]},
    ]
    for config in bad:
        response = client.post("/api/preview", data={"config": json.dumps(config)})
        assert response.status_code == 422, config
    response = client.post(
        "/api/preview",
        data={"config": json.dumps(bad[0] | {"locations": [{"name": "A", "link": "https://g.page/r/x/review"}]})},
        files={"logo": ("logo.png", b"not an image", "image/png")},
    )
    assert response.status_code == 422


def test_logo_only_reaches_allowed_image_parsers(monkeypatch):
    """Other formats, even renamed to .png, are refused before Pillow tries to parse them."""
    import io

    from PIL import GifImagePlugin, Image, TiffImagePlugin

    def boom(*args, **kwargs):
        raise AssertionError("a parser outside the allowlist was used")

    client = TestClient(app)
    files = {}
    for fmt in ("GIF", "TIFF", "BMP", "ICO"):
        buf = io.BytesIO()
        Image.new("RGB", (32, 32), "red").save(buf, format=fmt)
        files[fmt] = buf.getvalue()
    files["EPS"] = b"%!PS-Adobe-3.0 EPSF-3.0\n%%BoundingBox: 0 0 10 10\n%%EndComments\nshowpage\n"
    files["SVG"] = b'<svg xmlns="http://www.w3.org/2000/svg"><script>alert(1)</script></svg>'
    files["broken PNG"] = b"\x89PNG\r\n\x1a\n" + b"\x00" * 64
    monkeypatch.setattr(GifImagePlugin.GifImageFile, "_open", boom)
    monkeypatch.setattr(TiffImagePlugin.TiffImageFile, "_open", boom)
    for name, data in files.items():
        response = client.post("/api/palette", files={"logo": ("logo.png", data, "image/png")})
        assert response.status_code == 422, name

    for fmt in ("PNG", "JPEG", "WEBP"):
        buf = io.BytesIO()
        Image.new("RGB", (64, 64), "#1E6B52").save(buf, format=fmt)
        response = client.post("/api/palette", files={"logo": ("x", buf.getvalue(), "image/png")})
        assert response.status_code == 200, fmt


def test_expired_kits_are_deleted_on_a_timer(tmp_path, monkeypatch):
    import os
    import time

    from qrsena.web import app as web

    monkeypatch.setattr(web, "JOBS", tmp_path)
    monkeypatch.setattr(web, "CLEANUP_INTERVAL_SECONDS", 0.05)
    old, fresh = tmp_path / ("a" * 32), tmp_path / ("b" * 32)
    with TestClient(app):  # runs the startup hook, no request is made
        for job in (old, fresh):
            (job / "out").mkdir(parents=True)
        past = time.time() - web.JOB_TTL_SECONDS - 5
        os.utime(old, (past, past))
        deadline = time.time() + 5
        while old.exists() and time.time() < deadline:
            time.sleep(0.05)
    assert not old.exists() and fresh.exists()


def test_rate_limiter():
    from qrsena.web.app import RateLimiter

    limiter = RateLimiter()
    assert all(limiter.allow("1.2.3.4", "build", 3) for _ in range(3))
    assert not limiter.allow("1.2.3.4", "build", 3)
    assert limiter.allow("5.6.7.8", "build", 3)


def test_public_mode_only_accepts_google_links(monkeypatch):
    import qrsena.web.app as web

    monkeypatch.setattr(web, "PUBLIC", True)
    monkeypatch.setattr(web, "_limiter", web.RateLimiter())
    client = TestClient(app)
    config = {"brand_name": "X", "locations": [{"name": "Shop", "link": "https://evil.example/login"}]}
    response = client.post("/api/preview", data={"config": json.dumps(config), "lang": "en"})
    assert response.status_code == 422
    assert "only lead to Google" in response.json()["detail"]
    config["locations"][0]["link"] = "ChIJN1t_tDeuEmsRUsoyG83frY4"
    assert client.post("/api/preview", data={"config": json.dumps(config)}).status_code == 200


def test_landing_page():
    client = TestClient(app)
    html = client.get("/").text
    assert "No afiliado a Google" in html and "{{" not in html
    english = client.get("/en/").text
    assert 'lang="en"' in english and "Not affiliated with Google" in english and "{{" not in english
    assert client.get("/robots.txt").status_code == 200
    assert client.get("/healthz").text == "ok"


def test_guide_pages_link_to_each_other_and_to_the_app(monkeypatch):
    client = TestClient(app)
    monkeypatch.setattr("qrsena.web.app.BASE_URL", "https://example.com")
    sitemap = client.get("/sitemap.xml").text
    for lang, path in guide.PATHS.items():
        page = client.get(path)
        assert page.status_code == 200 and "{{" not in page.text and f'lang="{lang}"' in page.text
        assert all(other in page.text for other in guide.PATHS.values())
        home = "/" if lang == "es" else "/en/"
        assert f'class="btn" href="{home}"' in page.text
        assert f'href="{path}"' in client.get(home).text
        assert f"<loc>https://example.com{path}</loc>" in sitemap


def test_palette_from_logo_keeps_qr_scannable():
    from PIL import Image, ImageDraw

    from qrsena.palette import PRESETS, contrast, palette_from_logo

    link = review_link("ChIJN1t_tDeuEmsRUsoyG83frY4")
    for color in [(255, 221, 51), (30, 90, 200), (180, 220, 240), (10, 10, 10)]:
        logo = Image.new("RGBA", (200, 200), (255, 255, 255, 0))
        ImageDraw.Draw(logo).ellipse((20, 20, 180, 180), fill=color)
        palette = palette_from_logo(logo)
        assert contrast(palette.text_dark, palette.background) >= 4.5
        report = check_scan(make_qr(link, None, palette.primary, palette.secondary), link, palette.background)
        assert report.ok and report.ok_small, (color, palette)
    for palette in PRESETS.values():
        assert check_scan(make_qr(link, None, palette.primary, palette.secondary), link, palette.background).ok


def test_web_palette_endpoint():
    client = TestClient(app)
    logo = (EXAMPLE.parent / "cafe-la-arepa-logo.png").read_bytes()
    response = client.post("/api/palette", files={"logo": ("logo.png", logo, "image/png")})
    assert response.status_code == 200, response.text
    data = response.json()
    assert set(data["palette"]) >= {"primary", "secondary", "background"}
    assert data["logo_colors"]


def test_mcp_tools_are_documented(tmp_path):
    import asyncio
    import json

    from qrsena.mcp_server import mcp

    async def run():
        tools = await mcp.list_tools()
        for tool in tools:
            assert tool.title and tool.annotations and len(tool.description) > 200, tool.name
            for name, prop in tool.input_schema.get("properties", {}).items():
                assert prop.get("description"), f"{tool.name}.{name} has no description"
        result = await mcp.call_tool(
            "build_review_kit",
            {
                "brand_name": "Test",
                "locations": [{"name": "Centro", "link": PLACE_ID}],
                "palette": {"primary": "#1E6B52"},
                "formats": ["png"],
                "out_dir": str(tmp_path),
            },
        )
        return {t.name for t in tools}, json.loads(result.content[0].text)

    names, built = asyncio.run(run())
    assert "build_review_kit" in names and "get_review_link" in names
    assert built["ok"] and built["scans"]["Centro"]["ok"]
