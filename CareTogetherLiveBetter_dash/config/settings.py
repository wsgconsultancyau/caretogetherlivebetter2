"""Fixed settings shared by every layer: column lists, group names, file locations.
Copied from the constants in the HTML script. Risk thresholds are added in step 3.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
SAMPLE_DIR = DATA_DIR / "sample"
REFERENCE_DIR = DATA_DIR / "reference"
DB_PATH = ROOT / "caretogether.db"   # what people add while using the app (step 14); delete it to start the demo again

# Required CSV columns (WEAR_COLS / RES_COLS in the HTML)
WEAR_COLS = ["resident_id", "date", "steps", "avg_heart_rate", "resting_heart_rate",
             "gait_speed_mps", "sleep_hours", "skin_temp_c", "spo2_pct"]
RES_COLS = ["resident_id", "name", "age", "sex", "care_setting", "location_type", "site",
            "falls_last_12m", "walking_aid", "cognitive_impairment", "medication_count", "conditions"]
RES_OPTIONAL_COLS = ["state", "council", "postcode"]   # only for sites not in the site list

LOCS = ["Metro", "Regional", "Remote"]
LEVELS = ["High", "Moderate", "Low"]
TABS = ["overview", "falls", "steps", "residents", "history", "plans", "risk", "data", "emg"]

# ---- risk scoring (score() in the HTML; shown in the Risk details tab) ----
RECENT_DAYS = 2            # "recent" = readings at most 2 days before the latest reading (last 3 days)
BASELINE_MIN_DAYS = 7      # baseline = readings 7 or more days before the latest reading
OBS_WINDOW_DAYS = 6        # observations in the last 7 days (and up to 1 day ahead)
COMPLETENESS_GAP = 0.7     # under 70% of the last 7 days = "data gaps"
FALLS_CUTS = [(9, "High"), (5, "Moderate"), (0, "Low")]
INF_CUTS = [(5, "High"), (3, "Moderate"), (0, "Low")]
RANK = {"High": 3, "Moderate": 2, "Low": 1}
INFECTION_CONDITIONS = r"uti|copd|ckd|pneumonia"
NOT_LISTED = "Not in site list"

# "How falls / infection risk is scored" cards (renderRisk in the HTML): (rule, points)
RULES_FALLS = [("Age 85 or over", "+1"), ("1 fall in last 12 months", "+2"), ("2 or more falls in last 12 months", "+3"),
               ("Uses a walking aid", "+1"), ("Mild / moderate cognitive impairment", "+1 / +2"), ("5–8 / 9 or more medications", "+1 / +2"),
               ("Gait under 0.8 / under 0.6 m/s (last 3 days)", "+2 / +3"), ("Gait down 0.1 m/s or more from baseline", "+1"),
               ("Daily steps down 30% or more", "+2"), ("Fall or near miss recorded in last 7 days", "+2"), ("Reduced mobility recorded", "+1")]
RULES_INFECTION = [("Skin temperature up 0.3 / 0.5 °C or more", "+1 / +2"), ("Resting heart rate up 6 / 10 bpm or more", "+1 / +2"),
                   ("SpO₂ under 94% (last 3 days)", "+2"), ("SpO₂ down 3 points from baseline", "+1"), ("Daily steps down 30% or more", "+1"),
                   ("Condition that raises infection risk (UTI, COPD, CKD)", "+1"), ("Fever, unwell or confusion recorded in last 7 days", "+2"),
                   ("Measured temperature 37.8 °C or higher", "+2")]
