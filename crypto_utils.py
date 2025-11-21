import os, json, base64, time
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

def encrypt_file(input_path, output_path, key=None):
    if key is None:
        key = AESGCM.generate_key(bit_length=256)

    aes = AESGCM(key)
    nonce = os.urandom(12)

    with open(input_path, "rb") as f:
        data = f.read()

    # تبدیل bytes → base64 → string
    data_b64 = base64.b64encode(data).decode("utf-8")

    payload = {
        "exp": 1767225600,  # unix timestamp
        "model": data_b64
    }

    plaintext = json.dumps(payload).encode()

    ct = aes.encrypt(nonce, plaintext, None)

    # output_path = 'encrypted_model.bin'
    with open(output_path, "wb") as f:
        f.write(nonce + ct)

    return key


def decrypt_to_bytes(path, key):
    with open(path, "rb") as f:
        blob = f.read()

    nonce = blob[:12]
    ct = blob[12:]

    aes = AESGCM(key)
    plaintext = aes.decrypt(nonce, ct, None)

    payload = json.loads(plaintext.decode())

    # چک تاریخ انقضا
    if time.time() > payload["exp"]:
        raise Exception("Model license expired.")

    # برعکس base64 → bytes
    model_bytes = base64.b64decode(payload["model"])

    return model_bytes
