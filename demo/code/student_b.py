def sum_costs(rows):
    result = 0
    for row in rows:
        result = result + row["cost"] * row["qty"]
    return result
