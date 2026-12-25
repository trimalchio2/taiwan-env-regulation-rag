from law_registry import LAWS, STANDARDS, ALL_LAWS

VALID_DOMAINS = {"廢水", "廢氣", "廢棄物", "土壤", "再生水", "噪音", "毒化物", "環評", "通用"}


def test_all_laws_have_required_fields():
    for law in LAWS:
        assert law["slug"], f"missing slug: {law}"
        assert law["name"], f"missing name: {law}"
        assert law["url"].startswith("https://law.moj.gov.tw"), f"bad url: {law}"
        assert law["domain"] in VALID_DOMAINS, f"bad domain: {law}"


def test_no_duplicate_slugs():
    slugs = [law["slug"] for law in ALL_LAWS]
    assert len(slugs) == len(set(slugs)), "duplicate slugs found"


def test_all_four_core_domains_present():
    core = {"廢水", "廢氣", "廢棄物", "土壤"}
    domains = {law["domain"] for law in LAWS}
    assert core == domains, f"missing core domains: {core - domains}"


def test_reclaimed_water_domain_in_standards():
    domains = {s["domain"] for s in STANDARDS}
    assert "再生水" in domains, "STANDARDS should include 再生水 domain"


def test_reclaimed_water_standards_count():
    rw = [s for s in STANDARDS if s["domain"] == "再生水"]
    assert len(rw) == 6, f"expected 6 再生水 standards, got {len(rw)}"


def test_standards_total_count():
    # 9 通用 + 6 再生水 + 15 業別 + 7 施行細則/許可 + 5 新領域母法 + 1 移動污染源 = 43
    assert len(STANDARDS) == 43, f"expected 43 standards, got {len(STANDARDS)}"


def test_standards_have_required_fields():
    for s in STANDARDS:
        assert s["slug"], f"missing slug: {s}"
        assert s["name"], f"missing name: {s}"
        assert s["url"].startswith("https://law.moj.gov.tw"), f"bad url: {s}"
        assert s["domain"] in VALID_DOMAINS, f"bad domain: {s}"


def test_standards_keep_tables():
    for s in STANDARDS:
        assert s.get("strip_tables") is False, f"{s['slug']} should have strip_tables=False"


def test_all_laws_combines_laws_and_standards():
    assert len(ALL_LAWS) == len(LAWS) + len(STANDARDS)
    assert ALL_LAWS[:len(LAWS)] == LAWS
