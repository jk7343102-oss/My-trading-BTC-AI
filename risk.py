def calculate_position(capital, risk_pct, entry, stop, fee_pct=0.0):
    distance = abs(entry - stop)
    risk_cash = capital * risk_pct / 100.0
    if distance <= 0 or entry <= 0:
        return {"risk_cash": risk_cash, "quantity": 0.0, "notional": 0.0}
    # Conservative rough adjustment for round-trip fee estimate on notional.
    fee_rate = max(0.0, fee_pct) / 100.0
    effective_loss_per_unit = distance + (entry * fee_rate)
    quantity = risk_cash / effective_loss_per_unit
    return {"risk_cash": risk_cash, "quantity": quantity, "notional": quantity * entry}
