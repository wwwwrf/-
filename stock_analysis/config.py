"""Platform configuration."""

from pydantic import BaseModel


class Settings(BaseModel):
    app_name: str = "منصة تحليل الأسهم المؤسسي"
    app_version: str = "1.0.0"
    debug: bool = False

    # Scoring weights (must sum to 1.0)
    weight_earnings_quality: float = 0.30
    weight_growth: float = 0.25
    weight_financial_strength: float = 0.20
    weight_valuation: float = 0.15
    weight_risk: float = 0.10

    # Decision thresholds
    threshold_buy: float = 80.0       # > 80 → شراء
    threshold_watch: float = 60.0     # 60–80 → مراقبة
                                       # < 60 → تجنب

    # Data fetch period
    financials_period_years: int = 5


settings = Settings()
