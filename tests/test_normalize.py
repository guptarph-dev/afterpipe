from afterpipe.normalize import derive_classification, normalize_material


def test_unknown_is_never_normalized_as_non_lead():
    assert normalize_material("Unknown - Likely Lead") == "unknown_likely_lead"
    assert normalize_material("Unknown - Unlikely Lead") == "unknown_likely_non_lead"
    assert normalize_material("  UNKNOWN  ") == "unknown"
    assert normalize_material("Non-Lead - Copper") == "non_lead"
    assert normalize_material("Galvanized") == "galvanized_requires_review"
    assert normalize_material("Lead") == "lead"
    assert normalize_material("mystery alloy") == "unmapped"


def test_overall_classification_preserves_uncertainty():
    assert derive_classification("unknown_likely_lead", "non_lead") == "unknown"
    assert derive_classification("unknown", "galvanized_requires_review") == "unknown"
    assert derive_classification("lead", "non_lead") == "lead_reported"
    assert derive_classification("non_lead", "non_lead") == "non_lead_reported"
    assert derive_classification("galvanized_requires_review", "non_lead") == "galvanized_requires_review"
    assert derive_classification("unmapped", "non_lead") == "needs_review"
