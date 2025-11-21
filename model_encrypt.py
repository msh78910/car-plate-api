from crypto_utils import encrypt_file

key = encrypt_file("model/CharsYolo.pt", "model/CharsYolo.enc")

with open("aes_key.bin", "wb") as f:
    f.write(key)

print("DONE. key saved to aes_key.bin")




