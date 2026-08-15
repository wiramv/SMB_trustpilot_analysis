import json
import sys
import os

def convert_netscape_to_auth_json(input_txt_path="cookies.txt", output_json_path="auth.json"):
    if not os.path.exists(input_txt_path):
        print(f"❌ File '{input_txt_path}' tidak ditemukan!")
        return

    cookies = []

    # Daftar nama cookie sensitif yang biasanya butuh flag httpOnly=True di Trustpilot/Cloudflare
    http_only_cookies = {"jwt", "tp-consumer-id", "aws-waf-token", "OptanonConsent", "TP.uuid"}

    with open(input_txt_path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            
            # Lewati baris kosong dan komentar header
            if not line or line.startswith("#"):
                continue

            parts = line.split("\t")
            if len(parts) >= 7:
                domain, include_subdomains, path, secure, expires, name, value = parts[:7]

                expires_val = int(expires)
                # Playwright menggunakan -1 untuk session cookies (di mana Netscape menggunakan 0)
                if expires_val == 0:
                    expires_val = -1

                cookie_entry = {
                    "name": name,
                    "value": value,
                    "domain": domain,
                    "path": path,
                    "expires": expires_val,
                    "httpOnly": True if name in http_only_cookies else False,
                    "secure": secure.upper() == "TRUE",
                    "sameSite": "Lax"
                }
                cookies.append(cookie_entry)

    # Format storageState Playwright
    storage_state = {
        "cookies": cookies,
        "origins": []
    }

    with open(output_json_path, "w", encoding="utf-8") as f:
        json.dump(storage_state, f, indent=2)

    print(f"✅ Berhasil mengonversi {len(cookies)} cookies dari '{input_txt_path}' ke '{output_json_path}'!")

if __name__ == "__main__":
    # Bisa menerima nama file dari argumen CLI: python convert_cookies.py my_cookies.txt
    input_file = sys.argv[1] if len(sys.argv) > 1 else "cookies.txt"
    output_file = sys.argv[2] if len(sys.argv) > 2 else "auth.json"
    
    convert_netscape_to_auth_json(input_file, output_file)