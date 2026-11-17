import pickle
import json
import numpy as np
import pytest

from backend.app import load_face_embedding, app
from core.database import get_db_connection


def test_load_face_embedding_formats():
    rng = np.random.RandomState(42)
    fake_embedding = rng.randn(128).astype(np.float64)

    # 1. Pickle binary bytes (starts with \x80)
    pickle_bytes = pickle.dumps(fake_embedding)
    assert pickle_bytes.startswith(b"\x80")
    decoded_pickle = load_face_embedding(pickle_bytes)
    assert decoded_pickle is not None
    assert decoded_pickle.shape == (128,)
    np.testing.assert_allclose(decoded_pickle, fake_embedding, rtol=1e-5)

    # 2. JSON string
    json_str = json.dumps(fake_embedding.tolist())
    decoded_json = load_face_embedding(json_str)
    assert decoded_json is not None
    assert decoded_json.shape == (128,)
    np.testing.assert_allclose(decoded_json, fake_embedding, rtol=1e-5)

    # 3. Raw numpy array or list
    decoded_arr = load_face_embedding(fake_embedding)
    assert decoded_arr.shape == (128,)

    decoded_list = load_face_embedding(fake_embedding.tolist())
    assert decoded_list.shape == (128,)

    # 4. Corrupt / invalid inputs
    assert load_face_embedding(None) is None
    assert load_face_embedding(b"not-a-pickle-nor-json") is None
    assert load_face_embedding("{invalid json") is None


def test_face_biometric_db_decoding_and_login_robustness():
    app.config["TESTING"] = True
    with app.test_client() as client:
        # Check that users table in aura.db can be queried and all face_embeddings decode safely
        conn = get_db_connection()
        cursor = conn.cursor()
        rows = cursor.execute("SELECT id, username, face_embedding FROM users WHERE face_embedding IS NOT NULL").fetchall()
        conn.close()

        for uid, uname, emb in rows:
            decoded = load_face_embedding(emb)
            assert decoded is not None, f"Failed to decode face embedding for user {uid} ({uname})"
            assert len(decoded) == 128
