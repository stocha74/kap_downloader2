from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import os
import re
import time
from utils import element_bul


def _guvenli_isim(isim: str) -> str:
    """Klasör adı olarak kullanılamayacak karakterleri temizler."""
    return re.sub(r'[\\/*?:"<>|]', "_", isim).strip()

KAP_ANA_URL = "https://www.kap.org.tr/tr"

# ── Olası selector listeleri ──────────────────────────────────────────────────

SIRKET_INPUT_SELECTORS = [
    (By.ID,           "search-input"),
    (By.XPATH,        "/html/body/main/section[1]/div/div/div[2]/div[3]/div/div/div/div[1]/div/div[1]/input"),
    (By.CSS_SELECTOR, "input[placeholder='Şirket Ünvanı']"),
]

ONERI_SELECTORS = [
    (By.CSS_SELECTOR, "#select-dropdown button"),
    (By.CSS_SELECTOR, "#select-dropdown ul li button"),
    (By.XPATH,        "(//*[@id='select-dropdown']//button)[1]"),
]

# Yıl dropdown açma butonu (div.select-button)
YIL_BUTON_SELECTORS = [
    (By.CSS_SELECTOR, "div.select-button"),
    (By.XPATH,        "//div[contains(@class,'select-button')]"),
]

INDIR_BTN_SELECTORS = [
    (By.XPATH, "//button[contains(text(),'ndir')]"),
    (By.XPATH, "//button[contains(text(),'NDIR')]"),
    (By.CSS_SELECTOR, "button.download-btn"),
    (By.CSS_SELECTOR, "button[type='submit']"),
    (By.XPATH, "//a[contains(text(),'ndir')]"),
]

FIN_TAB_MENU_SELECTORS = [
    (By.XPATH, "//*[contains(text(),'Finansal Tablolar') and (self::button or self::span or self::div or self::a or self::li)]"),
    (By.XPATH, "//*[contains(text(),'Finansal Tablo')]"),
    (By.CSS_SELECTOR, "a[href*='finansal-tablo']"),
]

# "Sonuç Bulunamadı" hata kutusu ve kapatma butonu
SONUC_BULUNAMADI_SELECTORS = [
    (By.XPATH, "//p[contains(text(),'Sonuç Bulunamadı')]"),
    (By.XPATH, "//p[contains(text(),'Sonuc Bulunamadi')]"),
    (By.CSS_SELECTOR, "div.MuiBox-root p.text-danger"),
]

HATA_KAPAT_SELECTORS = [
    (By.XPATH, "//p[contains(text(),'Sonuç Bulunamadı')]/following-sibling::button"),
    (By.XPATH, "//div[contains(@class,'css-11ekzkb')]//button"),
    (By.CSS_SELECTOR, "div.MuiBox-root button.MuiIconButton-root"),
    (By.CSS_SELECTOR, "button.MuiIconButton-sizeMedium"),
]

# ─────────────────────────────────────────────────────────────────────────────

# 2025'ten 2009'a kadar sabit yıl listesi (dropdown okumaya gerek yok)
TUM_YILLAR = list(range(2025, 2008, -1))  # [2025, 2024, ..., 2009]


def _sonuc_bulunamadi_mi(driver, kisa_bekleme: int = 3) -> bool:
    """Ekranda 'Sonuç Bulunamadı' hata kutusu var mı kontrol eder."""
    try:
        WebDriverWait(driver, kisa_bekleme).until(
            EC.visibility_of_element_located(
                (By.XPATH, "//p[contains(text(),'Sonuç Bulunamadı')]")
            )
        )
        return True
    except Exception:
        return False


def _hata_kutusunu_kapat(driver, bekleme: int = 5):
    """'Sonuç Bulunamadı' hata kutusunu köşedeki X ile kapatır."""
    try:
        kapat_btn = element_bul(driver, HATA_KAPAT_SELECTORS, bekleme)
        driver.execute_script("arguments[0].click();", kapat_btn)
        time.sleep(1)
        print("     🔴 'Sonuç Bulunamadı' kutusu kapatıldı.")
    except Exception as e:
        print(f"     ⚠️  Hata kutusu kapatılamadı: {e}")


def finansal_tablolari_indir(driver, sirket_listesi: list, bekleme: int = 15, download_dir: str = "downloads"):

    # Ana sayfayı aç
    driver.get(KAP_ANA_URL)
    time.sleep(4)

    # Ana sayfadaki "Finansal Tablolar" tab'ına tıkla
    fin_tab_link = element_bul(driver, FIN_TAB_MENU_SELECTORS, bekleme=8)
    fin_tab_link.click()
    time.sleep(3)

    for sirket in sirket_listesi:
        print(f"\n>>> Şirket işleniyor: {sirket}")

        # Her şirket için ayrı indirme klasörü oluştur ve Chrome'a bildir
        sirket_klasoru = os.path.abspath(
            os.path.join(download_dir, _guvenli_isim(sirket))
        )
        os.makedirs(sirket_klasoru, exist_ok=True)
        driver.execute_cdp_cmd("Page.setDownloadBehavior", {
            "behavior": "allow",
            "downloadPath": sirket_klasoru,
        })
        print(f"  📂 İndirme klasörü: {sirket_klasoru}")

        try:
            # ── Şirket adını gir, dropdown'dan ilk öneriyi seç ───────────────
            sirket_input = element_bul(driver, SIRKET_INPUT_SELECTORS, bekleme)
            sirket_input.clear()
            time.sleep(0.5)
            sirket_input.send_keys(sirket)
            time.sleep(2)

            oneri = element_bul(driver, ONERI_SELECTORS, bekleme)
            oneri.click()
            time.sleep(2)

            # ── İÇ LOOP: 2025'ten 2009'a her yıl için dene ───────────────────
            art_arda_bos = 0  # Arka arkaya "Sonuç Bulunamadı" sayacı

            for yil in TUM_YILLAR:
                print(f"  -> Yıl: {yil}")

                # Yıl dropdown'ını aç ve ilgili yıla tıkla
                yil_buton = element_bul(driver, YIL_BUTON_SELECTORS, bekleme)
                driver.execute_script("arguments[0].scrollIntoView({block:'center'});", yil_buton)
                time.sleep(0.3)
                driver.execute_script("arguments[0].click();", yil_buton)

                yil_secim = WebDriverWait(driver, bekleme).until(
                    EC.element_to_be_clickable((
                        By.XPATH,
                        f"//ul[contains(@class,'pt-0')]//button[.//label[normalize-space()='{yil}']]"
                    ))
                )
                driver.execute_script("arguments[0].scrollIntoView({block:'center'});", yil_secim)
                driver.execute_script("arguments[0].click();", yil_secim)
                time.sleep(1)

                # İNDİR butonuna bas (periyot seçimi gerekmez, default "Tüm Dönemler" zaten seçili)
                indir_btn = element_bul(driver, INDIR_BTN_SELECTORS, bekleme)
                indir_btn.click()

                # Kısa bekleme sonrası "Sonuç Bulunamadı" kontrolü
                if _sonuc_bulunamadi_mi(driver, kisa_bekleme=3):
                    art_arda_bos += 1
                    print(f"     ⚠️  {yil} için sonuç bulunamadı (art arda: {art_arda_bos})")
                    _hata_kutusunu_kapat(driver, bekleme)

                    if art_arda_bos >= 2:
                        print(f"  🔁 Art arda 2 boş yıl → {sirket} atlanıyor.")
                        break  # Sıradaki şirkete geç
                else:
                    art_arda_bos = 0  # Başarılı indirmede sayacı sıfırla
                    time.sleep(20)   # ZIP inişini bekle
                    print(f"     ✅ ZIP indirildi: {sirket} - {yil}")

        except Exception as e:
            print(f"\n  ❌ {sirket} için hata: {e}")
            print("  → Sonraki şirkete geçiliyor...\n")
            continue
