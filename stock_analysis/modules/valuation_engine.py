"""Valuation Engine - calculates fair value using multiple methodologies."""

import numpy as np
from typing import Optional


class ValuationEngine:
    """Calculates fair value using P/E, EV/EBITDA, DCF, PEG, FCF Yield methods."""

    def calculate(self, data: dict) -> dict:
        """Run all valuation models and return aggregated fair value."""
        results = {}

        # Run each model
        pe_val = self._pe_model(data)
        ev_val = self._ev_ebitda_model(data)
        dcf_val = self._dcf_model(data)
        peg_val = self._peg_model(data)
        fcf_val = self._fcf_yield_model(data)

        results["pe_model"] = pe_val
        results["ev_ebitda_model"] = ev_val
        results["dcf_model"] = dcf_val
        results["peg_model"] = peg_val
        results["fcf_yield_model"] = fcf_val

        # Aggregate valid estimates
        valid_estimates = [
            v["fair_value"] for v in [pe_val, ev_val, dcf_val, peg_val, fcf_val]
            if v and v.get("fair_value") and v["fair_value"] > 0
        ]

        if valid_estimates:
            results["consensus_fair_value"] = np.mean(valid_estimates)
            results["fair_value_low"] = min(valid_estimates)
            results["fair_value_high"] = max(valid_estimates)

            price = data.get("current_price") or 0
            if price > 0:
                upside = (results["consensus_fair_value"] - price) / price * 100
                results["upside_pct"] = upside
                if upside > 20:
                    results["verdict"] = "UNDERVALUED"
                    results["verdict_color"] = "green"
                elif upside > -10:
                    results["verdict"] = "FAIRLY VALUED"
                    results["verdict_color"] = "yellow"
                else:
                    results["verdict"] = "OVERVALUED"
                    results["verdict_color"] = "red"
        else:
            results["consensus_fair_value"] = None
            results["verdict"] = "INSUFFICIENT DATA"

        return results

    def _pe_model(self, data: dict) -> dict:
        """P/E based valuation."""
        eps = data.get("eps") or data.get("forward_eps")
        if not eps or eps <= 0:
            return {"model": "P/E Model", "fair_value": None, "reason": "No positive EPS"}

        # Sector-appropriate P/E multiples
        sector = (data.get("sector") or "").lower()
        sector_pe = {
            "technology": 28, "healthcare": 22, "financial services": 14,
            "consumer cyclical": 18, "consumer defensive": 20,
            "industrials": 16, "energy": 12, "utilities": 15,
            "real estate": 18, "materials": 14, "communication services": 22,
        }
        base_pe = 18
        for k, v in sector_pe.items():
            if k in sector:
                base_pe = v
                break

        # Adjust for growth
        rev_growth = data.get("revenue_growth") or 0
        growth_adj = 1 + min(rev_growth * 0.5, 0.5)
        fair_pe = base_pe * growth_adj

        fair_value = eps * fair_pe

        return {
            "model": "P/E Model",
            "fair_value": round(fair_value, 2),
            "assumed_pe": round(fair_pe, 1),
            "eps_used": round(eps, 2),
            "current_pe": data.get("pe_ratio"),
            "description": f"EPS × {fair_pe:.1f}x (sector-adjusted P/E)"
        }

    def _ev_ebitda_model(self, data: dict) -> dict:
        """EV/EBITDA based valuation."""
        ebitda = data.get("ebitda")
        shares = data.get("shares_outstanding")
        net_debt = data.get("net_debt") or 0

        if not ebitda or not shares or ebitda <= 0:
            return {"model": "EV/EBITDA Model", "fair_value": None, "reason": "No valid EBITDA"}

        # Sector-appropriate EV/EBITDA
        sector = (data.get("sector") or "").lower()
        sector_mult = {
            "technology": 20, "healthcare": 16, "financial services": 10,
            "consumer cyclical": 12, "consumer defensive": 14,
            "industrials": 11, "energy": 7, "utilities": 10,
            "real estate": 16, "materials": 9, "communication services": 15,
        }
        base_mult = 13
        for k, v in sector_mult.items():
            if k in sector:
                base_mult = v
                break

        # Adjust for growth
        rev_growth = data.get("revenue_growth") or 0
        growth_adj = 1 + min(rev_growth * 0.3, 0.4)
        fair_mult = base_mult * growth_adj

        enterprise_value = ebitda * fair_mult
        equity_value = enterprise_value - net_debt
        fair_value = equity_value / shares if shares > 0 else None

        if fair_value and fair_value <= 0:
            return {"model": "EV/EBITDA Model", "fair_value": None, "reason": "Negative equity value"}

        return {
            "model": "EV/EBITDA Model",
            "fair_value": round(fair_value, 2) if fair_value else None,
            "assumed_multiple": round(fair_mult, 1),
            "ebitda_used": ebitda,
            "current_ev_ebitda": data.get("ev_ebitda"),
            "description": f"EBITDA × {fair_mult:.1f}x (sector-adjusted)"
        }

    def _dcf_model(self, data: dict) -> dict:
        """Simplified Discounted Cash Flow model."""
        fcf = data.get("free_cash_flow")
        shares = data.get("shares_outstanding")
        rev_growth = data.get("revenue_growth") or 0.05
        market_cap = data.get("market_cap") or 0

        if not fcf or not shares or fcf <= 0:
            return {"model": "DCF Model", "fair_value": None, "reason": "Negative or missing FCF"}

        # DCF assumptions
        wacc = 0.10  # 10% WACC
        terminal_growth = 0.025  # 2.5% terminal growth
        years = 5

        # FCF growth schedule (decelerates over time)
        growth_rates = []
        base_growth = min(rev_growth * 1.1, 0.35)
        for i in range(years):
            decel = base_growth * (1 - i * 0.1)
            growth_rates.append(max(decel, 0.02))

        # Project FCFs
        projected_fcfs = []
        current_fcf = fcf
        for g in growth_rates:
            current_fcf *= (1 + g)
            projected_fcfs.append(current_fcf)

        # Discount projected FCFs
        pv_fcfs = sum(
            cf / (1 + wacc) ** (i + 1)
            for i, cf in enumerate(projected_fcfs)
        )

        # Terminal value
        terminal_fcf = projected_fcfs[-1] * (1 + terminal_growth)
        terminal_value = terminal_fcf / (wacc - terminal_growth)
        pv_terminal = terminal_value / (1 + wacc) ** years

        # Total equity value
        net_debt = data.get("net_debt") or 0
        total_equity = pv_fcfs + pv_terminal - net_debt
        fair_value = total_equity / shares if shares > 0 else None

        if fair_value and fair_value <= 0:
            return {"model": "DCF Model", "fair_value": None, "reason": "Negative DCF equity value"}

        return {
            "model": "DCF Model",
            "fair_value": round(fair_value, 2) if fair_value else None,
            "wacc": f"{wacc*100:.1f}%",
            "terminal_growth": f"{terminal_growth*100:.1f}%",
            "fcf_growth_y1": f"{growth_rates[0]*100:.1f}%",
            "pv_fcfs": round(pv_fcfs, 0),
            "pv_terminal": round(pv_terminal, 0),
            "description": f"5-year DCF (WACC: {wacc*100:.0f}%, TGR: {terminal_growth*100:.1f}%)"
        }

    def _peg_model(self, data: dict) -> dict:
        """PEG Ratio based valuation."""
        eps = data.get("eps") or data.get("forward_eps")
        earn_growth = data.get("earnings_growth") or data.get("revenue_growth") or 0

        if not eps or eps <= 0 or earn_growth <= 0:
            return {"model": "PEG Model", "fair_value": None, "reason": "No valid EPS/growth"}

        # Fair PEG = 1.0 (Lynch's rule: PEG = 1 is fairly valued)
        fair_peg = 1.0
        growth_pct = earn_growth * 100
        fair_pe = fair_peg * growth_pct
        fair_value = eps * fair_pe

        return {
            "model": "PEG Ratio Model",
            "fair_value": round(fair_value, 2),
            "assumed_peg": fair_peg,
            "growth_rate": f"{growth_pct:.1f}%",
            "fair_pe": round(fair_pe, 1),
            "current_peg": data.get("peg_ratio"),
            "description": f"Peter Lynch PEG = 1.0 methodology"
        }

    def _fcf_yield_model(self, data: dict) -> dict:
        """Free Cash Flow Yield based valuation."""
        fcf = data.get("free_cash_flow")
        shares = data.get("shares_outstanding")

        if not fcf or not shares or fcf <= 0:
            return {"model": "FCF Yield Model", "fair_value": None, "reason": "Negative or missing FCF"}

        # Target FCF yield by sector
        sector = (data.get("sector") or "").lower()
        target_yields = {
            "technology": 0.030, "healthcare": 0.040, "financial services": 0.060,
            "consumer cyclical": 0.045, "consumer defensive": 0.045,
            "industrials": 0.050, "energy": 0.065, "utilities": 0.055,
        }
        target_yield = 0.045  # Default 4.5%
        for k, v in target_yields.items():
            if k in sector:
                target_yield = v
                break

        fcf_per_share = fcf / shares
        fair_value = fcf_per_share / target_yield

        current_price = data.get("current_price") or 0
        current_fcf_yield = (fcf_per_share / current_price * 100) if current_price else None

        return {
            "model": "FCF Yield Model",
            "fair_value": round(fair_value, 2),
            "fcf_per_share": round(fcf_per_share, 2),
            "target_yield": f"{target_yield*100:.1f}%",
            "current_fcf_yield": f"{current_fcf_yield:.1f}%" if current_fcf_yield else "N/A",
            "description": f"Target FCF yield = {target_yield*100:.1f}% (sector benchmark)"
        }
