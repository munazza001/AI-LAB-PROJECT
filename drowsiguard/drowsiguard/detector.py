import math
import os
import platform
import cv2
import numpy as np
from . import config
try:
    import mediapipe as mp
    MEDIAPIPE_OK = True
except Exception:
    mp = None
    MEDIAPIPE_OK = False
RIGHT_EYE = [33, 160, 158, 133, 153, 144]
LEFT_EYE = [362, 385, 387, 263, 373, 380]
MOUTH_RING = [61, 146, 91, 181, 84, 17, 314, 405, 321, 375, 291,
              409, 270, 269, 267, 0, 37, 39, 40, 185]
MOUTH_VERTICAL = [(82, 87), (13, 14), (312, 317)]
MOUTH_HORIZONTAL = (78, 308)

GREEN = (80, 220, 80)
ORANGE = (0, 165, 255)
RED = (60, 60, 255)
LBF_RIGHT_EYE = [36, 37, 38, 39, 40, 41]
LBF_LEFT_EYE = [42, 43, 44, 45, 46, 47]
LBF_MOUTH_RING = list(range(48, 60))
LBF_MOUTH_VERTICAL = [(61, 67), (62, 66), (63, 65)]
LBF_MOUTH_HORIZONTAL = (60, 64)
POSE_MODEL = np.array([
    (0.0, 0.0, 0.0), (0.0, 330.0, 65.0),
    (-225.0, -170.0, 135.0), (225.0, -170.0, 135.0),
    (-150.0, 150.0, 125.0), (150.0, 150.0, 125.0)], dtype=np.float64)
LBF_POSE_POINTS = [30, 8, 36, 45, 48, 54]
def _dist(a, b):
    return float(np.linalg.norm(np.asarray(a) - np.asarray(b)))
def eye_aspect_ratio(p):
    vertical = _dist(p[1], p[5]) + _dist(p[2], p[4])
    horizontal = _dist(p[0], p[3])
    return vertical / (2.0 * horizontal) if horizontal > 0 else 0.0


def mar_from_pairs(pairs, width_pair):
    vertical = [_dist(a, b) for a, b in pairs]
    horizontal = _dist(*width_pair)
    return (sum(vertical) / len(vertical)) / horizontal if horizontal > 0 else 0.0
def head_pitch_mediapipe(pts):
    forehead, chin = pts[10], pts[152]
    dy = chin[1] - forehead[1]
    dz = chin[2] - forehead[2]
    return math.degrees(math.atan2(dz, dy))
def head_pitch_pnp(image_points, frame_shape):
    h, w = frame_shape[:2]
    cam = np.array([[w, 0, w / 2.0], [0, w, h / 2.0], [0, 0, 1]], dtype=np.float64)
    ok, rvec, _ = cv2.solvePnP(POSE_MODEL, np.asarray(image_points, dtype=np.float64),
                               cam, np.zeros((4, 1)), flags=cv2.SOLVEPNP_ITERATIVE)
    if not ok:
        return 0.0
    rot, _ = cv2.Rodrigues(rvec)
    angles = cv2.RQDecomp3x3(rot)[0]
    pitch = angles[0]
    while pitch > 90:
        pitch -= 180
    while pitch < -90:
        pitch += 180
    return float(pitch)


def face_from_mediapipe(pts):
    return {
        "right_eye": pts[RIGHT_EYE][:, :2],
        "left_eye": pts[LEFT_EYE][:, :2],
        "mouth_pairs": [(pts[a][:2], pts[b][:2]) for a, b in MOUTH_VERTICAL],
        "mouth_width": (pts[MOUTH_HORIZONTAL[0]][:2], pts[MOUTH_HORIZONTAL[1]][:2]),
        "rings": [pts[RIGHT_EYE][:, :2], pts[LEFT_EYE][:, :2], pts[MOUTH_RING][:, :2]],
        "pitch": head_pitch_mediapipe(pts),
        "nose": pts[1][:2],
    }
def face_from_lbf(p, frame_shape):
    return {
        "right_eye": p[LBF_RIGHT_EYE],
        "left_eye": p[LBF_LEFT_EYE],
        "mouth_pairs": [(p[a], p[b]) for a, b in LBF_MOUTH_VERTICAL],
        "mouth_width": (p[LBF_MOUTH_HORIZONTAL[0]], p[LBF_MOUTH_HORIZONTAL[1]]),
        "rings": [p[LBF_RIGHT_EYE], p[LBF_LEFT_EYE], p[LBF_MOUTH_RING]],
        "pitch": head_pitch_pnp(p[LBF_POSE_POINTS], frame_shape),
        "nose": p[30],
    }


class FaceTracker:
    def __init__(self, force_opencv=False):
        self.mesh = None
        self.prev = None
        if MEDIAPIPE_OK and not force_opencv:
            try:
                self.mesh = mp.solutions.face_mesh.FaceMesh(
                    max_num_faces=1,
                    refine_landmarks=True,
                    min_detection_confidence=0.5,
                    min_tracking_confidence=0.5,
                )
                self.backend = "MediaPipe Face Mesh"
                return
            except Exception:
                self.mesh = None
        if not hasattr(cv2, "face"):
            raise RuntimeError("MediaPipe is unavailable and opencv-contrib-python is not installed.")
        model = str(config.LANDMARK_MODEL)
        if not os.path.exists(model):
            raise RuntimeError("Landmark model not found: %s" % model)
        self.detector = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
        self.lbf = cv2.face.createFacemarkLBF()
        self.lbf.loadModel(model)
        self.backend = "OpenCV LBF (backup)"

    def process(self, frame_bgr):
        if self.mesh is not None:
            h, w = frame_bgr.shape[:2]
            rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
            result = self.mesh.process(rgb)
            if not result.multi_face_landmarks:
                return None
            lm = result.multi_face_landmarks[0].landmark
            pts = np.array([[p.x * w, p.y * h, p.z * w] for p in lm])
            return face_from_mediapipe(pts)
        gray = cv2.equalizeHist(cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2GRAY))
        faces = self.detector.detectMultiScale(gray, 1.2, 5, minSize=(80, 80))
        if len(faces) == 0:
            self.prev = None
            return None
        box = max(faces, key=lambda f: f[2] * f[3])
        ok, lm = self.lbf.fit(gray, np.array([box]))
        if not ok:
            return None
        pts = lm[0][0].astype(np.float64)
        if self.prev is not None and self.prev.shape == pts.shape:
            pts = 0.6 * pts + 0.4 * self.prev
        self.prev = pts
        return face_from_lbf(pts, frame_bgr.shape)

    def close(self):
        if self.mesh is not None:
            self.mesh.close()
def compute_features(face):
    ear = (eye_aspect_ratio(face["right_eye"]) + eye_aspect_ratio(face["left_eye"])) / 2.0
    mar = mar_from_pairs(face["mouth_pairs"], face["mouth_width"])
    return ear, mar, face["pitch"]
def enhance_low_light(frame):
    lab = cv2.cvtColor(frame, cv2.COLOR_BGR2LAB)
    l, a, b = cv2.split(lab)
    l = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8, 8)).apply(l)
    return cv2.cvtColor(cv2.merge((l, a, b)), cv2.COLOR_LAB2BGR)
def open_camera(index=0):
    if platform.system() == "Windows":
        cap = cv2.VideoCapture(index, cv2.CAP_DSHOW)
    else:
        cap = cv2.VideoCapture(index)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
    return cap


def draw_overlay(frame, face, status):
    color = {"DROWSY": RED, "WARNING": ORANGE}.get(status, GREEN)
    for ring in face["rings"]:
        poly = np.asarray(ring).astype(np.int32)
        cv2.polylines(frame, [poly], True, color, 1, cv2.LINE_AA)
        for x, y in poly:
            cv2.circle(frame, (int(x), int(y)), 2, color, -1)
    nose = np.asarray(face["nose"]).astype(int)
    cv2.circle(frame, (int(nose[0]), int(nose[1])), 3, (255, 200, 0), -1)
    return frame
def put_text(frame, text, y, color=(255, 255, 255), scale=0.6):
    cv2.putText(frame, text, (12, y), cv2.FONT_HERSHEY_SIMPLEX, scale, (0, 0, 0), 3, cv2.LINE_AA)
    cv2.putText(frame, text, (12, y), cv2.FONT_HERSHEY_SIMPLEX, scale, color, 1, cv2.LINE_AA)
    return frame
