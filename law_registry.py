BASE_URL = "https://law.moj.gov.tw/LawClass/LawAll.aspx?pcode={}"

LAWS = [
    # 廢水
    {
        "slug": "water_pollution_act",
        "name": "水污染防治法",
        "url": BASE_URL.format("O0040001"),
        "domain": "廢水",
    },
    {
        "slug": "sewerage_act",
        "name": "下水道法",
        "url": BASE_URL.format("D0070058"),
        "domain": "廢水",
    },
    {
        "slug": "drinking_water_act",
        "name": "飲用水管理條例",
        "url": BASE_URL.format("O0040010"),
        "domain": "廢水",
    },
    # 廢氣
    {
        "slug": "air_pollution_act",
        "name": "空氣污染防制法",
        "url": BASE_URL.format("O0020001"),
        "domain": "廢氣",
    },
    {
        "slug": "climate_change_act",
        "name": "氣候變遷因應法",
        "url": BASE_URL.format("O0020098"),
        "domain": "廢氣",
    },
    # 廢棄物
    {
        "slug": "waste_disposal_act",
        "name": "廢棄物清理法",
        "url": BASE_URL.format("O0050001"),
        "domain": "廢棄物",
    },
    {
        "slug": "resource_circulation_act",
        "name": "資源循環推動法",
        "url": BASE_URL.format("O0050049"),
        "domain": "廢棄物",
    },
    # 土壤
    {
        "slug": "soil_groundwater_act",
        "name": "土壤及地下水污染整治法",
        "url": BASE_URL.format("O0110001"),
        "domain": "土壤",
    },
]

STANDARDS = [
    # 廢水排放標準
    {
        "slug": "effluent_standards",
        "name": "放流水標準",
        "url": BASE_URL.format("O0040004"),
        "domain": "廢水",
        "strip_tables": False,
    },
    {
        "slug": "surface_water_standards",
        "name": "地面水體分類及水質標準",
        "url": BASE_URL.format("O0040005"),
        "domain": "廢水",
        "strip_tables": False,
    },
    {
        "slug": "drinking_water_quality_standards",
        "name": "飲用水水質標準",
        "url": BASE_URL.format("O0040019"),
        "domain": "廢水",
        "strip_tables": False,
    },
    # 廢氣排放標準
    {
        "slug": "fixed_source_air_standards",
        "name": "固定污染源空氣污染物排放標準",
        "url": BASE_URL.format("O0020006"),
        "domain": "廢氣",
        "strip_tables": False,
    },
    {
        "slug": "voc_standards",
        "name": "揮發性有機物空氣污染管制及排放標準",
        "url": BASE_URL.format("O0020030"),
        "domain": "廢氣",
        "strip_tables": False,
    },
    # 廢棄物處理標準
    {
        "slug": "industrial_waste_standards",
        "name": "事業廢棄物貯存清除處理方法及設施標準",
        "url": BASE_URL.format("O0050005"),
        "domain": "廢棄物",
        "strip_tables": False,
    },
    {
        "slug": "incinerator_emission_standards",
        "name": "廢棄物焚化爐空氣污染物排放標準",
        "url": BASE_URL.format("O0020010"),
        "domain": "廢棄物",
        "strip_tables": False,
    },
    # 土壤及地下水管制標準
    {
        "slug": "soil_control_standards",
        "name": "土壤污染管制標準",
        "url": BASE_URL.format("O0110005"),
        "domain": "土壤",
        "strip_tables": False,
    },
    {
        "slug": "groundwater_control_standards",
        "name": "地下水污染管制標準",
        "url": BASE_URL.format("O0110006"),
        "domain": "土壤",
        "strip_tables": False,
    },
    # 再生水
    {
        "slug": "reclaimed_water_act",
        "name": "再生水資源發展條例",
        "url": BASE_URL.format("J0110094"),
        "domain": "再生水",
        "strip_tables": False,
    },
    {
        "slug": "reclaimed_water_quality_standards",
        "name": "再生水水質標準及使用遵行辦法",
        "url": BASE_URL.format("J0110102"),
        "domain": "再生水",
        "strip_tables": False,
    },
    {
        "slug": "reclaimed_water_facility_inspection",
        "name": "再生水設施檢查及水量申報辦法",
        "url": BASE_URL.format("J0110099"),
        "domain": "再生水",
        "strip_tables": False,
    },
    {
        "slug": "reclaimed_water_developer_use",
        "name": "開發單位使用再生水辦法",
        "url": BASE_URL.format("J0110103"),
        "domain": "再生水",
        "strip_tables": False,
    },
    {
        "slug": "reclaimed_water_business_permit",
        "name": "再生水經營業籌設許可及再生水開發案興辦許可辦法",
        "url": BASE_URL.format("J0110097"),
        "domain": "再生水",
        "strip_tables": False,
    },
    {
        "slug": "reclaimed_water_fee_formula",
        "name": "再生水經營業收取再生水費計算公式準則",
        "url": BASE_URL.format("J0110095"),
        "domain": "再生水",
        "strip_tables": False,
    },
    # 廢水業別標準
    {
        "slug": "ocean_discharge_standards",
        "name": "海洋放流管線放流水標準",
        "url": BASE_URL.format("O0040013"),
        "domain": "廢水",
        "strip_tables": False,
    },
    # 廢氣科技業
    {
        "slug": "semiconductor_air_standards",
        "name": "半導體製造業空氣污染管制及排放標準",
        "url": BASE_URL.format("O0020032"),
        "domain": "廢氣",
        "strip_tables": False,
    },
    {
        "slug": "optoelectronics_air_standards",
        "name": "光電材料及元件製造業空氣污染管制及排放標準",
        "url": BASE_URL.format("O0020073"),
        "domain": "廢氣",
        "strip_tables": False,
    },
    # 廢棄物焚化爐
    {
        "slug": "incinerator_dioxin_standards",
        "name": "廢棄物焚化爐戴奧辛管制及排放標準",
        "url": BASE_URL.format("O0020031"),
        "domain": "廢棄物",
        "strip_tables": False,
    },
    {
        "slug": "small_incinerator_dioxin_standards",
        "name": "中小型廢棄物焚化爐戴奧辛管制及排放標準",
        "url": BASE_URL.format("O0020037"),
        "domain": "廢棄物",
        "strip_tables": False,
    },
    # 廢氣能源/重工業
    {
        "slug": "power_facility_air_standards",
        "name": "電力設施空氣污染物排放標準",
        "url": BASE_URL.format("O0020026"),
        "domain": "廢氣",
        "strip_tables": False,
    },
    {
        "slug": "cement_air_standards",
        "name": "水泥業空氣污染物排放標準",
        "url": BASE_URL.format("O0020041"),
        "domain": "廢氣",
        "strip_tables": False,
    },
    {
        "slug": "glass_air_standards",
        "name": "玻璃業空氣污染物排放標準",
        "url": BASE_URL.format("O0020018"),
        "domain": "廢氣",
        "strip_tables": False,
    },
    {
        "slug": "steel_furnace_particulate_standards",
        "name": "煉鋼及鑄造電爐粒狀污染物管制及排放標準",
        "url": BASE_URL.format("O0020017"),
        "domain": "廢氣",
        "strip_tables": False,
    },
    {
        "slug": "steel_sinter_air_standards",
        "name": "鋼鐵業燒結工場空氣污染物排放標準",
        "url": BASE_URL.format("O0020011"),
        "domain": "廢氣",
        "strip_tables": False,
    },
    {
        "slug": "boiler_air_standards",
        "name": "鍋爐空氣污染物排放標準",
        "url": BASE_URL.format("O0020113"),
        "domain": "廢氣",
        "strip_tables": False,
    },
    # 廢氣塗裝/VOC 業別
    {
        "slug": "auto_coating_air_standards",
        "name": "汽車製造業表面塗裝作業空氣污染物排放標準",
        "url": BASE_URL.format("O0020029"),
        "domain": "廢氣",
        "strip_tables": False,
    },
    {
        "slug": "pu_coating_voc_standards",
        "name": "聚氨基甲酸酯塗布業揮發性有機物空氣污染管制及排放標準",
        "url": BASE_URL.format("O0020071"),
        "domain": "廢氣",
        "strip_tables": False,
    },
    {
        "slug": "tape_voc_standards",
        "name": "膠帶製造業揮發性有機物空氣污染管制及排放標準",
        "url": BASE_URL.format("O0020077"),
        "domain": "廢氣",
        "strip_tables": False,
    },
    {
        "slug": "pvc_air_standards",
        "name": "氯乙烯及聚氯乙烯製造業空氣污染物管制及排放標準",
        "url": BASE_URL.format("O0020115"),
        "domain": "廢氣",
        "strip_tables": False,
    },
    # ── 第一批：施行細則 ──────────────────────────────────────────
    {
        "slug": "water_pollution_enforcement_rules",
        "name": "水污染防治法施行細則",
        "url": BASE_URL.format("O0040002"),
        "domain": "廢水",
        "strip_tables": False,
    },
    {
        "slug": "air_pollution_enforcement_rules",
        "name": "空氣污染防制法施行細則",
        "url": BASE_URL.format("O0020002"),
        "domain": "廢氣",
        "strip_tables": False,
    },
    {
        "slug": "waste_disposal_enforcement_rules",
        "name": "廢棄物清理法施行細則",
        "url": BASE_URL.format("O0050036"),
        "domain": "廢棄物",
        "strip_tables": False,
    },
    {
        "slug": "soil_remediation_enforcement_rules",
        "name": "土壤及地下水污染整治法施行細則",
        "url": BASE_URL.format("O0110002"),
        "domain": "土壤",
        "strip_tables": False,
    },
    # ── 第一批：許可申報辦法 ─────────────────────────────────────
    {
        "slug": "water_pollution_measures_reporting",
        "name": "水污染防治措施及檢測申報管理辦法",
        "url": BASE_URL.format("O0040054"),
        "domain": "廢水",
        "strip_tables": False,
    },
    {
        "slug": "fixed_source_permit_management",
        "name": "固定污染源設置操作及燃料使用許可證管理辦法",
        "url": BASE_URL.format("O0020012"),
        "domain": "廢氣",
        "strip_tables": False,
    },
    {
        "slug": "industrial_waste_plan_review",
        "name": "事業廢棄物清理計畫書審查管理辦法",
        "url": BASE_URL.format("O0050084"),
        "domain": "廢棄物",
        "strip_tables": False,
    },
    # ── 第二批：其他污染領域母法 ─────────────────────────────────
    {
        "slug": "noise_control_act",
        "name": "噪音管制法",
        "url": BASE_URL.format("O0030001"),
        "domain": "噪音",
        "strip_tables": False,
    },
    {
        "slug": "indoor_air_quality_act",
        "name": "室內空氣品質管理法",
        "url": BASE_URL.format("O0130001"),
        "domain": "廢氣",
        "strip_tables": False,
    },
    {
        "slug": "toxic_chemical_act",
        "name": "毒性及關注化學物質管理法",
        "url": BASE_URL.format("O0060012"),
        "domain": "毒化物",
        "strip_tables": False,
    },
    {
        "slug": "eia_act",
        "name": "環境影響評估法",
        "url": BASE_URL.format("O0090001"),
        "domain": "環評",
        "strip_tables": False,
    },
    {
        "slug": "basic_environment_act",
        "name": "環境基本法",
        "url": BASE_URL.format("O0100001"),
        "domain": "通用",
        "strip_tables": False,
    },
    # ── 第三批：移動污染源 ───────────────────────────────────────
    {
        "slug": "mobile_source_emission_standards",
        "name": "移動污染源空氣污染物排放標準",
        "url": BASE_URL.format("O0020003"),
        "domain": "廢氣",
        "strip_tables": False,
    },
]

ALL_LAWS = LAWS + STANDARDS
