def get_customer_serials_query(customer_dep: str) -> str:
    return f"""
        SELECT *
        FROM `wedigg-dep-378008.dep_system.submissions_view`
        WHERE customer_dep = '{customer_dep}'
        ORDER BY submission_date DESC
    """
