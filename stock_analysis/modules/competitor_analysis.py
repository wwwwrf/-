"""Competitor Comparison Engine - peer analysis with key metrics."""

import pandas as pd
import numpy as np
from typing import Optional
from .data_fetcher import DataFetcher


class CompetitorAnalysis:
    """Compare target company against sector peers."""

    def __init__(self):
        self.fetcher = DataFetcher()

    def analyze(self, target_data: dict, peer_symbols: list) -> dict:
        """Fetch peer data and build comparison table."""
        target_symbol = target_data.get("symbol", "TARGET")

        peers_data = {}
        for symbol in peer_symbols[:5]:  # Max 5 peers
            if symbol and symbol != target_symbol:
                try:
                    peer_raw = self.fetcher.fetch_all(symbol)
                    peers_data[symbol] = peer_raw
                except Exception:
                    pass

        comparison_table = self._build_comparison_table(target_data, peers_data)
        rankings = self._rank_company(target_data, peers_data, comparison_table)

        return {
            "target_symbol": target_symbol,
            "peers_analyzed": list(peers_data.keys()),
            "comparison_table": comparison_table,
            "rankings": rankings,
        }

    def _build_comparison_table(self, target: dict, peers: dict) -> pd.DataFrame:
        """Build a metrics comparison table."""
        all_companies = {"target": target}
        all_companies.update(peers)

        metrics = {
            "Symbol": lambda d: d.get("symbol", "N/A"),
            "Company": lambda d: (d.get("company_name") or d.get("symbol", "N/A"))[:25],
            "Market Cap ($B)": lambda d: self._safe_div(d.get("market_cap"), 1e9),
            "Revenue ($B)": lambda d: self._safe_div(d.get("revenue"), 1e9),
            "Revenue Growth %": lambda d: self._safe_pct(d.get("revenue_growth")),
            "Gross Margin %": lambda d: self._safe_pct(d.get("gross_margin")),
            "EBITDA Margin %": lambda d: self._safe_pct(d.get("ebitda_margin")),
            "Net Margin %": lambda d: self._safe_pct(d.get("profit_margin")),
            "ROE %": lambda d: self._safe_pct(d.get("roe")),
            "ROA %": lambda d: self._safe_pct(d.get("roa")),
            "P/E": lambda d: self._safe_round(d.get("pe_ratio")),
            "Forward P/E": lambda d: self._safe_round(d.get("forward_pe")),
            "EV/EBITDA": lambda d: self._safe_round(d.get("ev_ebitda")),
            "P/B": lambda d: self._safe_round(d.get("pb_ratio")),
            "PEG": lambda d: self._safe_round(d.get("peg_ratio")),
            "Debt/Equity": lambda d: self._safe_round(d.get("debt_to_equity")),
            "Current Ratio": lambda d: self._safe_round(d.get("current_ratio")),
            "FCF ($B)": lambda d: self._safe_div(d.get("free_cash_flow"), 1e9),
            "Beta": lambda d: self._safe_round(d.get("beta")),
            "Div Yield %": lambda d: self._safe_pct(d.get("dividend_yield")),
        }

        rows = []
        for key, comp_data in all_companies.items():
            row = {metric: func(comp_data) for metric, func in metrics.items()}
            row["_is_target"] = (key == "target")
            rows.append(row)

        df = pd.DataFrame(rows)
        return df

    def _rank_company(self, target: dict, peers: dict, table: pd.DataFrame) -> dict:
        """Rank target vs peers on key metrics."""
        all_data = [target] + list(peers.values())
        n = len(all_data)

        rankings = {}
        metrics_to_rank = [
            ("revenue_growth", "Revenue Growth", True),    # higher is better
            ("gross_margin", "Gross Margin", True),
            ("operating_margin", "Operating Margin", True),
            ("profit_margin", "Net Margin", True),
            ("roe", "ROE", True),
            ("pe_ratio", "P/E Ratio", False),              # lower is better
            ("ev_ebitda", "EV/EBITDA", False),
            ("debt_to_equity", "Debt/Equity", False),
            ("current_ratio", "Current Ratio", True),
            ("free_cash_flow", "Free Cash Flow", True),
        ]

        scores = {}
        for field, label, higher_better in metrics_to_rank:
            values = []
            for d in all_data:
                v = d.get(field)
                if v is not None:
                    try:
                        values.append((float(v), d.get("symbol", "?")))
                    except (TypeError, ValueError):
                        pass

            if len(values) < 2:
                continue

            values.sort(key=lambda x: x[0], reverse=higher_better)
            target_sym = target.get("symbol", "TARGET")
            target_rank = next(
                (i + 1 for i, (_, sym) in enumerate(values) if sym == target_sym),
                None
            )

            target_val = target.get(field)
            if target_val is not None:
                rankings[label] = {
                    "rank": target_rank,
                    "of": len(values),
                    "value": target_val,
                    "is_top": target_rank == 1,
                    "percentile": (1 - (target_rank - 1) / len(values)) * 100 if target_rank else None,
                }
                if target_rank:
                    scores[label] = (1 - (target_rank - 1) / len(values)) * 100

        # Overall competitive score
        if scores:
            avg_score = np.mean(list(scores.values()))
            if avg_score >= 70:
                competitive_position = "STRONG — Top-tier vs peers"
            elif avg_score >= 50:
                competitive_position = "AVERAGE — Mid-range vs peers"
            else:
                competitive_position = "WEAK — Below-average vs peers"

            rankings["overall_competitive_score"] = round(avg_score)
            rankings["competitive_position"] = competitive_position

        return rankings

    def _safe_div(self, val, divisor) -> Optional[float]:
        try:
            return round(float(val) / divisor, 2) if val is not None else None
        except (TypeError, ValueError):
            return None

    def _safe_pct(self, val) -> Optional[float]:
        try:
            return round(float(val) * 100, 1) if val is not None else None
        except (TypeError, ValueError):
            return None

    def _safe_round(self, val, decimals=1) -> Optional[float]:
        try:
            return round(float(val), decimals) if val is not None else None
        except (TypeError, ValueError):
            return None

    def _safe_div(self, val, divisor) -> Optional[float]:
        try:
            return round(float(val) / divisor, 2) if val is not None else None
        except (TypeError, ValueError):
            return None
