"""Configurable real-world trading-cost assumptions for virtual backtests.

Rates are illustrative presets, not a promise of any broker's current execution costs.
Replace them with the actual venue/account schedule before using a result as a forecast.
"""
from __future__ import annotations
from dataclasses import dataclass, asdict

@dataclass(frozen=True)
class TradingCostModel:
    name: str
    asset_class: str
    commission_bps: float = 0.0
    commission_per_share: float = 0.0
    minimum_commission_per_order: float = 0.0
    spread_bps: float = 2.0
    slippage_bps: float = 5.0
    fixed_order_fee: float = 0.0
    sec_section31_bps: float = 0.0
    finra_taf_per_share: float = 0.0
    finra_taf_cap_per_order: float = 0.0
    transfer_fee_per_withdrawal: float = 0.0
    withdrawal_count: int = 1
    transfer_description: str = "One modeled withdrawal; replace with actual bank or venue fee."

    def validate(self):
        numeric = (self.commission_bps, self.commission_per_share,
                   self.minimum_commission_per_order, self.spread_bps,
                   self.slippage_bps, self.fixed_order_fee, self.sec_section31_bps,
                   self.finra_taf_per_share, self.finra_taf_cap_per_order,
                   self.transfer_fee_per_withdrawal)
        if any(value < 0 for value in numeric):
            raise ValueError("Trading costs cannot be negative.")
        if self.withdrawal_count < 0:
            raise ValueError("withdrawal_count cannot be negative.")

    def estimate_order(self, *, notional: float, quantity: float, side: str) -> dict:
        self.validate()
        proportional_commission = notional * self.commission_bps / 10000.0
        share_commission = quantity * self.commission_per_share
        commission = max(self.minimum_commission_per_order,
                         proportional_commission + share_commission)
        spread = notional * self.spread_bps / 20000.0  # half-spread per execution
        slippage = notional * self.slippage_bps / 10000.0
        sec_fee = (notional * self.sec_section31_bps / 10000.0) if side == "SELL" else 0.0
        taf = min(quantity * self.finra_taf_per_share, self.finra_taf_cap_per_order) if side == "SELL" and self.finra_taf_cap_per_order else (quantity * self.finra_taf_per_share if side == "SELL" else 0.0)
        fixed = self.fixed_order_fee
        parts = {"commission": commission, "spread": spread, "slippage": slippage,
                 "sec_section31": sec_fee, "finra_trading_activity": taf,
                 "fixed_ticket": fixed}
        parts["total"] = sum(parts.values())
        return parts

    def withdrawal_cost(self) -> float:
        self.validate()
        return self.transfer_fee_per_withdrawal * self.withdrawal_count

    def as_dict(self):
        return asdict(self)

# Illustrative defaults for a retail-style market order. Spread and slippage are
# explicit assumptions; actual execution quality varies by instrument, time and venue.
# SEC Section 31: $20.60 per $1m covered sales = 0.206 bps from 2026-04-04.
# FINRA TAF 2026: $0.000195/share, max $9.79/trade for covered equity sales.
COST_PROFILES = {
    "equities": TradingCostModel(
        name="US listed equity / ETF retail baseline", asset_class="equities",
        commission_bps=0.0, spread_bps=2.0, slippage_bps=5.0,
        sec_section31_bps=0.206, finra_taf_per_share=0.000195,
        finra_taf_cap_per_order=9.79, transfer_fee_per_withdrawal=0.0,
        transfer_description="ACH assumed $0; wire fee is an optional scenario, not applied by default."),
    "equities_ibkr_pro_tiered": TradingCostModel(
        name="US equity illustrative IBKR Pro tiered", asset_class="equities",
        commission_per_share=0.0035, minimum_commission_per_order=0.35,
        spread_bps=1.0, slippage_bps=3.0, sec_section31_bps=0.206,
        finra_taf_per_share=0.000195, finra_taf_cap_per_order=9.79,
        transfer_fee_per_withdrawal=0.0,
        transfer_description="Broker commission schedule example; account and routing terms vary."),
    "foreign_exchange": TradingCostModel(
        name="Major FX illustrative spread account", asset_class="foreign_exchange",
        commission_bps=0.0, spread_bps=3.0, slippage_bps=2.0,
        transfer_fee_per_withdrawal=0.0,
        transfer_description="Bank/wire transfer fee excluded unless configured."),
    "commodities": TradingCostModel(
        name="Gold ETF / listed commodity proxy retail baseline", asset_class="commodities",
        commission_bps=0.0, spread_bps=3.0, slippage_bps=5.0,
        sec_section31_bps=0.206, finra_taf_per_share=0.000195,
        finra_taf_cap_per_order=9.79, transfer_fee_per_withdrawal=0.0,
        transfer_description="ACH assumed $0; wire fee is an optional scenario."),
    "digital_assets": TradingCostModel(
        name="Digital asset taker-fee illustrative low-volume tier", asset_class="digital_assets",
        commission_bps=60.0, spread_bps=10.0, slippage_bps=10.0,
        transfer_fee_per_withdrawal=10.0,
        transfer_description="$10 flat network/withdrawal placeholder; actual chain fee is dynamic and must be replaced."),
    "cross_asset": TradingCostModel(
        name="Cross-asset stress cost assumption", asset_class="cross_asset",
        commission_bps=10.0, spread_bps=10.0, slippage_bps=15.0,
        transfer_fee_per_withdrawal=0.0,
        transfer_description="Blended stress assumption; not a venue quote.")
}

TRANSFER_SCENARIOS = {
    "ach": {"fee": 0.0, "description": "ACH assumed $0 in this baseline; verify bank/provider."},
    "domestic_wire": {"fee": 25.0, "description": "$25 illustrative domestic wire fee; actual bank fee varies."},
    "crypto_network": {"fee": 10.0, "description": "$10 illustrative crypto withdrawal/network placeholder; actual network fee varies dynamically."}
}
