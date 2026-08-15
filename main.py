import os
import sys
import time
import pandas as pd
from playwright.sync_api import sync_playwright
from playwright_stealth import Stealth 

BASE_URL = "https://www.trustpilot.com/review/smb.nz"
CSV_FILE = "trustpilot_reviews.csv"

def append_to_csv(data_list):
    """Menambahkan data baru langsung ke CSV (Mode Append)."""
    if not data_list:
        return
    df = pd.DataFrame(data_list)
    file_exists = os.path.exists(CSV_FILE)
    df.to_csv(CSV_FILE, mode='a', index=False, header=not file_exists)
    print(f"💾 {len(data_list)} review berhasil diexport ke '{CSV_FILE}'")

def get_review_data(page):
    page.wait_for_selector('[data-reviews-list-start="true"]', timeout=10000)
    
    element = page.locator('[data-reviews-list-start="true"]')
    reviews = element.locator('article, div[class*="styles_cardWrapper"]')
    
    count = reviews.count()
    print(f"-> Ditemukan {count} review di halaman ini.")
    
    page_data = []
    
    for item in reviews.all():
        client_name_el = item.locator("[data-consumer-name-typography]")
        client_name = client_name_el.inner_text().strip() if client_name_el.count() > 0 else "Unknown"
        
        client_review_el = item.locator("[data-consumer-reviews-count]")
        client_review = client_review_el.inner_text().strip() if client_review_el.count() > 0 else "0 review"
        
        client_rating_el = item.locator("[data-service-review-rating]")
        client_rating = client_rating_el.get_attribute('data-service-review-rating') if client_rating_el.count() > 0 else "0"
        
        review_date_el = item.locator('time[data-service-review-date-time-ago="true"]').first
        review_date = review_date_el.inner_text().strip() if review_date_el.count() > 0 else "Unknown"
        
        review_title_el = item.locator('[data-service-review-title-typography="true"]')
        review_title = review_title_el.inner_text().strip() if review_title_el.count() > 0 else ""
        
        review_message_el = item.locator('[data-service-review-text-typography="true"]')
        review_message = review_message_el.inner_text().strip() if review_message_el.count() > 0 else ""
        
        is_verified_el = item.locator('[data-name="review-label-tooltip-trigger"]')
        is_verified = is_verified_el.inner_text().strip() if is_verified_el.count() > 0 else "Not verified"
        
        data = {
            "name": client_name,
            "user_reviews_count": client_review,
            "rating": client_rating,
            "date": review_date,
            "title": review_title,
            "message": review_message,
            "verified": is_verified
        }
        
        page_data.append(data)
        print(f"   [+] Nama: {client_name} | Tanggal: {review_date} | Rating: {client_rating}")
        
    return page_data

def handle_login(page):
    """Membuka base URL dan memicu klik login agar session aktif."""
    print(f"🔑 Membuka Base URL untuk Login: {BASE_URL}")
    page.goto(BASE_URL, wait_until="domcontentloaded", timeout=30000)
    time.sleep(3)

    try:
        cookie_banner = page.locator('#onetrust-accept-btn-handler')
        if cookie_banner.is_visible(timeout=3000):
            cookie_banner.click()
            time.sleep(1)

        login_btn = page.locator('a[name="navigation-login-desktop"]')
        if login_btn.is_visible(timeout=3000):
            print("-> Mengklik tombol Log In...")
            with page.expect_navigation(timeout=5000, wait_until="domcontentloaded"):
                login_btn.click()
            time.sleep(2)
    except Exception as err_login:
        print(f"⚠️ Skip klik login: {err_login}")

def main():
    total_pages = 119

    # Mengambil target start_page dari argumen CLI
    if len(sys.argv) > 1 and sys.argv[1].isdigit():
        start_page = int(sys.argv[1])
    else:
        start_page = 1

    with Stealth().use_sync(sync_playwright()) as p:
        browser = p.chromium.launch(headless=True)

        context = browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36",
            viewport={"width": 1280, "height": 720},
            storage_state="auth.json"
        )

        page = context.new_page()


        # STEP 1: Selalu jalankan alur Login dulu di BASE_URL
        handle_login(page)

        # STEP 2: Mulai scraping dari start_page yang ditentukan
        print(f"\n🚀 Memulai scraping dari Halaman {start_page} hingga {total_pages}...")

        for i in range(start_page, total_pages + 1):
            target_url = BASE_URL if i == 1 else f"{BASE_URL}?page={i}"
            
            # Jika memicu resume (misal start_page = 35), kita perlu navigasi dari Base URL ke Halaman Target
            if i > 1 or start_page == 1:
                print(f"\n--- Membuka Halaman {i}: {target_url} ---")
                try:
                    page.goto(target_url, wait_until="domcontentloaded", timeout=30000)
                    time.sleep(3)
                except Exception as e_nav:
                    print(f"❌ Gagal membuka {target_url}: {e_nav}")
                    break

            try:
                page.evaluate("window.scrollBy(0, 400)")
                time.sleep(1)
                
                # Scrape dan langsung export per halaman
                page_reviews = get_review_data(page)
                append_to_csv(page_reviews)

            except Exception as e:
                print(f"\n❌ TERJADI KENDALA di Halaman {i}: {e}")
                print(f"🛑 Jalankan kembali dengan perintah: python main.py {i}")
                break

        browser.close()
        print("\nProses selesai/dihentikan.")

if __name__ == "__main__":
    main()