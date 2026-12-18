import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from drowsiguard import config
from drowsiguard.detector import eye_aspect_ratio, mar_from_pairs
from drowsiguard.engine import DrowsinessEngine
def calibrated_engine():
    config.TWO_STEP_CALIBRATION = False
    engine = DrowsinessEngine()
    t = 1000.0
    while engine.calibrating:
        engine.update(0.32, 0.05, 0.0, t)
        t += 0.1
    return engine, t
def test_eye_aspect_ratio_open_vs_closed():
    open_eye = [(0, 0), (1, 1), (2, 1), (3, 0), (2, -1), (1, -1)]
    closed_eye = [(0, 0), (1, 0.1), (2, 0.1), (3, 0), (2, -0.1), (1, -0.1)]
    assert eye_aspect_ratio(open_eye) > 0.5
    assert eye_aspect_ratio(closed_eye) < 0.1


def test_mar_zero_width_is_safe():
    assert mar_from_pairs([((0, 0), (0, 1))], ((1, 1), (1, 1))) == 0.0
def test_calibration_sets_baseline():
    engine, _ = calibrated_engine()
    assert abs(engine.ear_baseline - 0.32) < 0.01
    assert engine.ear_threshold < engine.ear_baseline
def test_long_eye_closure_raises_alarm():
    engine, t = calibrated_engine()
    snap = None
    for _ in range(40):
        snap = engine.update(0.10, 0.05, 0.0, t)
        t += 0.1
    assert snap["alert_level"] == 2
    assert engine.alarms == 1
def test_alert_driver_stays_low():
    engine, t = calibrated_engine()
    for _ in range(100):
        snap = engine.update(0.32, 0.05, 0.0, t)
        t += 0.1
    assert snap["level"] == "Low"
    assert engine.alarms == 0


def test_summary_grade_for_clean_session():
    engine, t = calibrated_engine()
    for _ in range(100):
        engine.update(0.32, 0.05, 0.0, t)
        t += 0.1
    assert engine.summary()["grade"] == "A"
