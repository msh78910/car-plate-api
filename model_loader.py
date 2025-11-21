import torch
import tempfile
import io
from crypto_utils import decrypt_to_bytes

def load_encrypted_torchscript(enc_path, key):
    
    raw = decrypt_to_bytes(enc_path, key)

    with tempfile.NamedTemporaryFile(delete=True) as tmp:
        tmp.write(raw)
        tmp.flush()
        model = torch.jit.load(tmp.name, map_location="cpu")

    return model
