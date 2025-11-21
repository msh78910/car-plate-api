from model_loader import load_encrypted_torchscript
import sys

def main():
    key_hex = sys.argv[1]
    key = bytes.fromhex(key_hex)

    try:
        model = load_encrypted_torchscript("model/CharsYolo.enc", key)
    except Exception as e:
        print("Access denied.")
        return

    # مثال برای تست
    print("Model loaded successfully. Running inference...")
    # output = model(input_tensor)
    # print(output)

if __name__ == "__main__":
    main()
