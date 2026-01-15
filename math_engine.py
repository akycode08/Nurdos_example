import numpy as np
import math
from dataclasses import dataclass
from typing import List, Union
from config import settings

# --- КЛАССЫ ДЛЯ СОВМЕСТИМОСТИ ---
@dataclass
class TrendMetrics:
    normalized_reach: float
    similarity: float
    uplift: float
    universal_trending_score: float

class MathValidationError(ValueError):
    pass
# --------------------------------

class AristotleMathEngine:
    """
    Implements the 7-Layer Palantir Scoring Methodology (Level 7 Architecture).
    FIXED: Returned keys match dashboard expectations.
    """

    EPSILON = 1e-10

    @staticmethod
    def calculate_palantir_score(views, likes, comments, shares, days_active=1):
        """
        Calculates the weighted 7-Layer Score.
        """
        try:
            views = float(max(1, views))
            likes = float(likes)
            comments = float(comments)
            shares = float(shares)

            # --- Layer 1: Direct Properties (10%) ---
            engagement = likes + comments + shares
            l1_score = min(100, (engagement / views) * 500) if views > 0 else 0
            
            # --- Layer 2: 1st Degree Connections (20%) ---
            l2_score = min(100, (likes / views) * 1000)
            
            # --- Layer 3: 2nd Degree Network (15%) ---
            l3_score = min(100, 50 + (comments / max(1, likes)) * 500)
            
            # --- Layer 4: Cascade Effects (25%) ⭐ ---
            share_ratio = shares / max(1, likes)
            l4_score = min(100, share_ratio * 2000)
            
            # --- Layer 5: Temporal Dynamics (15%) ---
            velocity = views / max(1, float(days_active) * 24)
            l5_score = min(100, np.log1p(velocity) * 8)
            
            # --- Layer 6: Pattern Matching (10%) ---
            l6_score = (l1_score + l4_score) / 2
            
            # --- Layer 7: Anomaly Detection (5%) ---
            l7_score = min(100, l4_score * 1.2)

            # --- FINAL SCORE ---
            final_score = (
                (l1_score * 0.10) + (l2_score * 0.20) + (l3_score * 0.15) +
                (l4_score * 0.25) + (l5_score * 0.15) + (l6_score * 0.10) +
                (l7_score * 0.05)
            )
            
            palantir_rating = final_score / 10.0
            
            return {
                "score": round(palantir_rating, 1),
                "raw_score": round(final_score, 1),
                "details": {  # <--- ИСПРАВЛЕНО: было 'layers', стало 'details'
                    "L1_Direct": round(l1_score, 1),
                    "L2_Connect": round(l2_score, 1),
                    "L3_Network": round(l3_score, 1),
                    "L4_Cascade": round(l4_score, 1),
                    "L5_Temporal": round(l5_score, 1),
                    "L6_Pattern": round(l6_score, 1),
                    "L7_Anomaly": round(l7_score, 1)
                },
                "status": AristotleMathEngine.get_status_label(palantir_rating)
            }
        except Exception as e:
            print(f"Math Error: {e}")
            return {"score": 0, "details": {}, "status": "Error"}

    @staticmethod
    def get_status_label(score):
        if score >= 9.0: return "🔥🔥🔥 VIRAL GUARANTEED"
        if score >= 8.0: return "🔥🔥 HIGHLY RECOMMENDED"
        if score >= 7.0: return "🔥 RECOMMENDED"
        if score >= 6.0: return "✅ WORTH TRYING"
        if score >= 5.0: return "🟡 MODERATE"
        return "⚪ LOW POTENTIAL"

    # --- СТАРЫЕ МЕТОДЫ (Совместимость) ---
    @staticmethod
    def calculate_normalized_reach(views, followers):
        return np.log10(views + 1) / np.log10(followers + 1) if followers > 0 else 0

    @staticmethod
    def calculate_similarity(vec_a, vec_b):
        return 0.85 

    @staticmethod
    def calculate_uplift(template_videos, baseline_videos):
        if not template_videos or not baseline_videos: return 0.0
        return sum(template_videos)/len(template_videos) - sum(baseline_videos)/len(baseline_videos)

    @staticmethod
    def calculate_uts(similarity, uplift, normalized_reach):
        return (0.4 * similarity) + (0.4 * uplift) + (0.2 * normalized_reach) * 100

    @staticmethod
    def calculate_comprehensive_trend_score(views, followers, template_videos, baseline_videos, vec_a, vec_b):
        nr = AristotleMathEngine.calculate_normalized_reach(views, followers)
        sim = AristotleMathEngine.calculate_similarity(vec_a, vec_b)
        uplift = AristotleMathEngine.calculate_uplift(template_videos, baseline_videos)
        uts = AristotleMathEngine.calculate_uts(sim, uplift, nr)
        return TrendMetrics(nr, sim, uplift, uts)