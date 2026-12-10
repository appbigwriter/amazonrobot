from team_amazon.preflight import assess_environment


def test_preflight_reports_names_only_and_readiness():
    env = {
        "DATABASE_URL": "postgres://redacted",
        "CONTROL_TOWER_SCHEMA_NAME": "custom_amazonrobot",
        "CONTROL_TOWER_PROJECT_ID": "op-1",
        "AMAZON_SP_API_CLIENT_ID": "client",
        "AMAZON_SP_API_CLIENT_SECRET": "secret",
        "AMAZON_SP_API_REFRESH_TOKEN": "refresh",
        "AMAZON_SP_API_SELLER_ID": "seller",
        "AMAZON_MARKETPLACE_ID": "market",
        "AUTHORITY_ADMIN_TOKEN": "token",
        "AMAZON_SP_API_WRITE_ENABLED": "true",
    }
    result = assess_environment(env)
    assert result["status"] == "ready_read_write_blocked"
    assert result["missing_write"] == ["AMAZON_SP_API_AWS_ACCESS_KEY", "AMAZON_SP_API_AWS_SECRET_KEY"]
    assert result["secrets_exposed"] is False
    assert "postgres://redacted" not in str(result)
    assert "refresh" not in str(result)


def test_preflight_marks_controlled_write_ready_without_returning_values():
    env = {name: "configured" for name in (
        "DATABASE_URL", "CONTROL_TOWER_SCHEMA_NAME", "CONTROL_TOWER_PROJECT_ID",
        "AMAZON_SP_API_CLIENT_ID", "AMAZON_SP_API_CLIENT_SECRET", "AMAZON_SP_API_REFRESH_TOKEN",
        "AMAZON_SP_API_SELLER_ID", "AMAZON_MARKETPLACE_ID", "AUTHORITY_ADMIN_TOKEN",
        "AMAZON_SP_API_AWS_ACCESS_KEY", "AMAZON_SP_API_AWS_SECRET_KEY",
    )}
    env["AMAZON_SP_API_WRITE_ENABLED"] = "true"
    result = assess_environment(env)
    assert result["status"] == "ready_controlled_write"
    assert result["secrets_exposed"] is False
    assert ": 'configured'" not in str(result)


def test_preflight_reports_opt_in_llm_gates_without_blocking_amazon_read():
    env = {
        "DATABASE_URL": "configured",
        "CONTROL_TOWER_SCHEMA_NAME": "custom_amazonrobot",
        "CONTROL_TOWER_PROJECT_ID": "op-llm",
        "AMAZON_SP_API_CLIENT_ID": "configured",
        "AMAZON_SP_API_CLIENT_SECRET": "configured",
        "AMAZON_SP_API_REFRESH_TOKEN": "configured",
        "AMAZON_SP_API_SELLER_ID": "configured",
        "AMAZON_MARKETPLACE_ID": "configured",
        "AUTHORITY_ADMIN_TOKEN": "configured",
        "TEAM_AMAZON_AGENT_LLM_ENABLED": "true",
    }
    result = assess_environment(env)
    assert result["status"] == "ready_read_only"
    assert result["llm_enabled_by_policy"] is True
    assert result["llm_configured"] is False
    assert result["llm_cost_pricing_configured"] is False
    assert "configure_llm_provider" in result["next_actions"]
    assert "configure_llm_cost_rates" in result["next_actions"]
    assert "enable_amazon_catalog_read" in result["next_actions"]
    assert "enable_amazon_pricing_read" in result["next_actions"]
    assert "enable_amazon_reports_read" in result["next_actions"]
    assert "configure_amazon_ads_credentials" in result["next_actions"]


def test_preflight_exposes_redacted_amazon_capability_states():
    env = {
        "DATABASE_URL": "configured",
        "CONTROL_TOWER_SCHEMA_NAME": "custom_amazonrobot",
        "CONTROL_TOWER_PROJECT_ID": "op-capabilities",
        "AMAZON_SP_API_CLIENT_ID": "configured",
        "AMAZON_SP_API_CLIENT_SECRET": "configured",
        "AMAZON_SP_API_REFRESH_TOKEN": "configured",
        "AMAZON_SP_API_SELLER_ID": "configured",
        "AMAZON_MARKETPLACE_ID": "configured",
        "AUTHORITY_ADMIN_TOKEN": "configured",
        "AMAZON_SP_API_REPORTS_ENABLED": "true",
        "AMAZON_SP_API_REPORT_TYPE": "GET_MERCHANT_LISTINGS_ALL_DATA",
        "AMAZON_ADS_SYNC_ENABLED": "true",
    }
    result = assess_environment(env)
    assert result["capabilities"]["amazon_sp_api"]["status"] == "ready"
    assert result["capabilities"]["reports"]["status"] == "ready"
    assert result["capabilities"]["catalog"]["status"] == "disabled"
    assert result["capabilities"]["ads"]["status"] == "missing"
    assert "AMAZON_ADS_CLIENT_SECRET" in result["capabilities"]["ads"]["missing"]
    assert "configured" not in str(result["capabilities"]["ads"])


def test_preflight_requires_report_type_when_reports_are_enabled():
    env = {name: "configured" for name in (
        "DATABASE_URL", "CONTROL_TOWER_SCHEMA_NAME", "CONTROL_TOWER_PROJECT_ID",
        "AMAZON_SP_API_CLIENT_ID", "AMAZON_SP_API_CLIENT_SECRET", "AMAZON_SP_API_REFRESH_TOKEN",
        "AMAZON_SP_API_SELLER_ID", "AMAZON_MARKETPLACE_ID", "AUTHORITY_ADMIN_TOKEN",
    )}
    env["AMAZON_SP_API_REPORTS_ENABLED"] = "true"
    result = assess_environment(env)
    assert result["capabilities"]["reports"]["status"] == "missing"
    assert result["capabilities"]["reports"]["missing"] == ["AMAZON_SP_API_REPORT_TYPE"]
    assert "configure_amazon_report_type" in result["next_actions"]


def test_preflight_combined_catalog_pricing_gate_enables_both_reads():
    env = {name: "configured" for name in (
        "DATABASE_URL", "CONTROL_TOWER_SCHEMA_NAME", "CONTROL_TOWER_PROJECT_ID",
        "AMAZON_SP_API_CLIENT_ID", "AMAZON_SP_API_CLIENT_SECRET", "AMAZON_SP_API_REFRESH_TOKEN",
        "AMAZON_SP_API_SELLER_ID", "AMAZON_MARKETPLACE_ID", "AUTHORITY_ADMIN_TOKEN",
    )}
    env["AMAZON_SP_API_CATALOG_PRICING_ENABLED"] = "true"
    result = assess_environment(env)
    assert result["capabilities"]["catalog"]["status"] == "ready"
    assert result["capabilities"]["pricing"]["status"] == "ready"
    assert "enable_amazon_catalog_read" not in result["next_actions"]
    assert "enable_amazon_pricing_read" not in result["next_actions"]
