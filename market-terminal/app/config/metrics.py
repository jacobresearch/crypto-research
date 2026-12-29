"""Candidate concepts only. Issuer mappings require a scoped, reviewed definition."""
GROUPS = {
    ("money", "flow"): """
        revenue gross_profit operating_income ebitda net_income operating_cash_flow
        free_cash_flow capex rd_expense segment_revenue segment_income cloud_revenue
        data_centre_revenue ai_accelerator_revenue semiconductor_revenue
        compute_networking_revenue hbm_revenue memory_revenue ai_revenue ai_capex
        robot_revenue robot_orders automation_revenue tpv gpv cross_border_volume
        transaction_revenue remittances stablecoin_settlement gmv credit_losses
        tokenized_subscriptions tokenized_redemptions tokenized_net_flows tokenized_trading
        repo_volume settlement_volume stablecoin_issuance stablecoin_redemptions
        net_deposits loan_originations net_interest_income trading_volume
    """,
    ("money", "stock"): """
        debt cash_equivalents cloud_backlog software_arr robot_backlog tokenized_aum
        traditional_aum custody_assets collateral_outstanding stablecoin_supply
        customer_deposits loans_outstanding
    """,
    ("count", "stock"): """
        employees active_accounts daily_active_people installed_robots warehouse_systems autonomous_vehicles active_customers
        merchants institutional_customers distribution_partners customers funded_accounts
        paid_subscriptions
    """,
    ("count", "flow"): """
        robot_shipments robot_placements surgical_procedures robotaxi_trips processed_transactions net_customer_additions
    """,
    ("percent", "ratio"): """
        revenue_growth_reported gross_margin operating_margin capex_to_revenue
        take_rate transaction_margin net_interest_margin cost_to_income
    """,
    ("money_per_customer", "ratio"): "arpu",
    ("products_per_customer", "ratio"): "products_per_customer",
    ("MW", "stock"): "data_centre_capacity power_capacity",
    ("robots_per_year", "stock"): "robot_production_capacity",
}


def definitions():
    for (unit, kind), names in GROUPS.items():
        for name in names.split():
            yield name, unit, kind
