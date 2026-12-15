import base64
import importlib.util
import io
import os
import sys

import numpy as np
from PIL import Image

try:
    import dlib
    _models = os.path.join(os.path.dirname(importlib.util.find_spec("face_recognition_models").origin), "models")
except Exception as e:
    sys.exit(f"ERROR: {e}\nRun this, then try again:\n  python -m pip install dlib-bin face_recognition_models")

import Database
from config import TOLERANCE

_detector = dlib.get_frontal_face_detector()
_landmarks = dlib.shape_predictor(os.path.join(_models, "shape_predictor_5_face_landmarks.dat"))
_encoder = dlib.face_recognition_model_v1(os.path.join(_models, "dlib_face_recognition_resnet_model_v1.dat"))

known_rolls, known_encs = [], []


def load_known():
    known_rolls.clear(); known_encs.clear()
    for roll, encodings in Database.all_encodings():
        for e in encodings:
            known_rolls.append(roll); known_encs.append(np.array(e))


def read_image(data_url):
    raw = base64.b64decode(data_url.split(",", 1)[1])
    return np.array(Image.open(io.BytesIO(raw)).convert("RGB"))


def face_locations(img, upsample=1):
    h, w = img.shape[:2]
    return [(max(r.top(), 0), min(r.right(), w), min(r.bottom(), h), max(r.left(), 0))
            for r in _detector(img, upsample)]


def face_encodings(img, locs, jitters=1):
    return [np.array(_encoder.compute_face_descriptor(img, _landmarks(img, dlib.rectangle(l, t, r, b)), jitters))
            for (t, r, b, l) in locs]


def face_distance(known, enc):
    return np.linalg.norm(np.array(known) - enc, axis=1)


def _area(loc):
    t, r, b, l = loc
    return (b - t) * (r - l)


def best_match(enc):
    if not known_encs:
        return None, 1.0
    dist = face_distance(known_encs, np.asarray(enc))
    i = int(np.argmin(dist))
    return (known_rolls[i] if dist[i] <= TOLERANCE else None), float(dist[i])


def encodings_from_photos(data_urls):
    encs = []
    for shot in data_urls:
        img = read_image(shot)
        locs = sorted(face_locations(img), key=_area, reverse=True)
        if not locs or (len(locs) > 1 and _area(locs[1]) > 0.6 * _area(locs[0])):
            continue
        encs.append(face_encodings(img, [locs[0]], 3)[0].tolist())
    return encs


def identify(data_url):
    img = read_image(data_url)
    h, w = img.shape[:2]
    locs = face_locations(img)
    out = []
    for (t, r, b, l), e in zip(locs, face_encodings(img, locs, 1)):
        roll, dist = best_match(e)
        out.append(dict(box=[l / w, t / h, (r - l) / w, (b - t) / h], roll=roll, dist=dist))
    return out
