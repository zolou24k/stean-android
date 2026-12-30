from app.agent_factory import CATALOG, AgentCategory


def test_agent_catalog_has_creator_and_business_categories():
    assert "creator_ugc" in CATALOG
    assert "software_development" in CATALOG
    assert "workflow_automation" in CATALOG
    assert "business_operations" in CATALOG


def test_each_agent_template_has_provisioning_and_approval_metadata():
    for category, template in CATALOG.items():
        assert template["label"]
        assert template["goals"]
        assert template["tools"]
        assert template["dependencies"]
        assert template["connections"] is not None
        assert template["approval"]


def test_category_enum_matches_catalog():
    assert {category.value for category in AgentCategory} == set(CATALOG)


def test_ugc_template_requires_disclosure_and_owner_review():
    rules = CATALOG["creator_ugc"]["approval"]
    assert "synthetic_media_disclosure" in rules
    assert "rights_review" in rules
    assert "owner_review_before_export_or_publish" in rules
