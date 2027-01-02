from app.services.analytics import AnalyticsService
from app.services.ocr_pipeline import decode_image
from PIL import Image
from io import BytesIO


def test_analytics_snapshot_and_repeated_labels_share_storage():
    service = AnalyticsService()
    snapshot = service.dataset
    assert service.dataset is snapshot
    rows = [r for r in snapshot.aggregates if r.region_id == "karnataka"]
    assert len(rows) > 1
    assert all(r.region_id is rows[0].region_id for r in rows)
    # Preserve exact decimal strings and the published monetary residual metadata.
    assert all(r.value_inr is None or isinstance(r.value_inr, str) for r in rows)
    assert snapshot.metadata.district_value_max_difference_inr


def test_opaque_and_transparent_screenshots_keep_color_compositing():
    for mode, color, expected in (("RGB", (12, 34, 56), (12, 34, 56)),
                                  ("RGBA", (0, 0, 0, 0), (255, 255, 255))):
        output = BytesIO()
        Image.new(mode, (120, 100), color).save(output, format="PNG")
        image, format_name = decode_image(output.getvalue())
        assert image.mode == "RGB" and image.getpixel((0, 0)) == expected
        assert format_name == "PNG"
