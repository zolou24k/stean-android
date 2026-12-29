from app.model_catalog import MODEL_CATALOG


def test_catalog_entries_are_metadata_only_and_never_auto_download():
    assert MODEL_CATALOG
    assert all(item["auto_download"] is False for item in MODEL_CATALOG)
    assert all(item["install_state"] in {"catalog_only", "provider_slot"} for item in MODEL_CATALOG)


def test_catalog_covers_product_branding_and_creation_tasks():
    tasks = {task for item in MODEL_CATALOG for task in item["task_families"]}
    assert "product_branding" in tasks
    assert "brand_naming" in tasks
    assert "image_generation" in tasks
    assert "video_script" in tasks
