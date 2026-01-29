import os
import time
import requests

API_ENDPOINT = "https://commons.wikimedia.org/w/api.php"

# Category lớn chứa đủ bộ Rider–Waite trên Wikimedia
# (bản Yale chỉ là 1 subset nên bạn chỉ thấy ~10 file)
CATEGORY_TITLE = "Category:Rider-Waite tarot deck"

# Nơi lưu ảnh
OUTPUT_DIR = "tarot_images"

# Để tránh bị chặn, nên đặt User-Agent rõ ràng
HEADERS = {
    "User-Agent": "LichAI-Tarot-Image-Downloader/1.0 (https://example.com/)"
}


def fetch_category_files():
    """
    Lấy danh sách tất cả page (file) trong category Rider–Waite tarot deck (Yale).
    Trả về list các title kiểu 'File:Ace_of_Wands,_Waite-Smith_Tarot_Deck,_Yale_University.jpg'
    """
    titles = []
    cmcontinue = None

    while True:
        params = {
            "action": "query",
            "list": "categorymembers",
            "cmtitle": CATEGORY_TITLE,
            "cmtype": "file",
            "cmlimit": "100",
            "format": "json",
        }
        if cmcontinue:
            params["cmcontinue"] = cmcontinue

        resp = requests.get(API_ENDPOINT, params=params, headers=HEADERS, timeout=30)
        resp.raise_for_status()
        data = resp.json()

        members = data.get("query", {}).get("categorymembers", [])
        for m in members:
            titles.append(m["title"])

        cmcontinue = data.get("continue", {}).get("cmcontinue")
        if not cmcontinue:
            break

        time.sleep(0.5)  # nhẹ nhàng với API

    return titles


def fetch_image_url(title: str) -> str | None:
    """
    Với 1 title file, gọi imageinfo để lấy URL gốc của ảnh.
    """
    params = {
        "action": "query",
        "titles": title,
        "prop": "imageinfo",
        "iiprop": "url",
        "format": "json",
    }
    resp = requests.get(API_ENDPOINT, params=params, headers=HEADERS, timeout=30)
    resp.raise_for_status()
    data = resp.json()

    pages = data.get("query", {}).get("pages", {})
    for _, page in pages.items():
        imageinfo = page.get("imageinfo")
        if not imageinfo:
            continue
        return imageinfo[0].get("url")

    return None


def safe_filename_from_url(url: str) -> str:
    """
    Convert URL -> file name local an toàn (loại bỏ param query, ký tự lạ).
    """
    name = url.split("/")[-1].split("?")[0]
    # phòng trường hợp tên quá rối, bạn có thể cleanup thêm
    return name.replace(" ", "_")


def download_file(url: str, dest_path: str):
    """
    Tải 1 file về dest_path (nếu đã có thì skip).
    """
    if os.path.exists(dest_path):
        print(f"[SKIP] {dest_path} đã tồn tại")
        return

    print(f"[DOWN] {url} -> {dest_path}")
    with requests.get(url, headers=HEADERS, timeout=60, stream=True) as r:
        r.raise_for_status()
        with open(dest_path, "wb") as f:
            for chunk in r.iter_content(chunk_size=8192):
                if chunk:
                    f.write(chunk)
    time.sleep(0.3)  # tránh spam server


def main():
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    print("Đang lấy danh sách file trong category Wikimedia...")
    titles = fetch_category_files()
    print(f"-> Tìm thấy {len(titles)} file trong category '{CATEGORY_TITLE}'")

    for idx, title in enumerate(titles, start=1):
        print(f"\n[{idx}/{len(titles)}] Xử lý: {title}")
        url = fetch_image_url(title)
        if not url:
            print("  !! Không lấy được URL ảnh, bỏ qua.")
            continue

        filename = safe_filename_from_url(url)
        dest_path = os.path.join(OUTPUT_DIR, filename)
        try:
            download_file(url, dest_path)
        except Exception as e:
            print(f"  !! Lỗi khi tải {url}: {e}")

    print("\nHoàn tất. Ảnh được lưu trong thư mục:", OUTPUT_DIR)


if __name__ == "__main__":
    main()