"""3D sahneden README için animasyonlu GIF üretir.

Kullanım (proje kök dizininden):
    python araclar/sahne3d_gif.py                          (karıştırma -> results/sahne3d.gif)
    python araclar/sahne3d_gif.py --senaryo sensor_kaybi   (-> results/sahne3d_sensor_kaybi.gif)
    python araclar/sahne3d_gif.py --tema koyu --bas 196 --son 226 --cikti deneme.gif

Gereksinimler: Microsoft Edge ya da Google Chrome/Chromium ve Node.js 22+ (yerleşik
WebSocket için). Araç web arayüzünü geçici bir portta başlatır, tarayıcıyı görünmez
modda açar, 3D sahneyi sabit bir kamera açısıyla kare kare çeker (araclar/cdp_kareler.mjs)
ve kareleri ortak paletli bir GIF'e çevirir. Sahnedeki animasyonlar kayıt modunda sanal
bir saatle ilerlediği için çıktı her çalıştırmada aynıdır.
"""

import argparse
import json
import os
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

from PIL import Image

KOK = Path(__file__).resolve().parent.parent
TARAYICI_ADAYLARI = [
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
]

SENARYO_ADI = {"normal": "normal", "sis": "sis", "karistirma": "karıştırma", "sensor_kaybi": "sensör kaybı"}
# Her senaryo için varsayılan zaman aralığı, kamera açısı ve alt yazılar ([başlangıç anı, metin]).
# Kamera: three.js koordinatları (x doğu, y yükseklik, z güney; saha merkezi orijin).
GENEL_KAMERA = {"konum": [-2300, 6200, 7400], "hedef": [300, 0, 500]}
SENARYO_AYAR = {
    # 196-230 s: radar karıştırılırken İHA-1 sert sağa kırılır (210-222 s, 12 s'de 90°), karıştırma
    # 220. saniyede biter. Seed 42'de IMM dönüşü 218. saniyede fark eder, 228'de düz modele döner.
    # Kamera radar, karıştırıcı ve İHA-1'i aynı karede tutar.
    "karistirma": {
        "bas": 196.0, "son": 230.0, "cikti": "sahne3d.gif",
        "kamera": {"konum": [-500, 3100, 5600], "hedef": [650, 0, 650]},
        "olaylar": [
            [0, "radar karıştırılıyor; füzyon bunu NIS'ten fark etti, radara güveni düşük"],
            [210, "İHA-1 sert sağa kırılmaya başladı (12 s'de 90°); IMM henüz düz modelde"],
            [218, "<b>IMM dönüşü fark etti: dönüş modeline geçti (sarı halka), iz kopmadı</b>"],
            [221, "karıştırma bitti (220 s): radarın güveni yeniden yükseliyor"],
            [228, "İHA-1 düz uçuşa döndü: IMM yeniden düz modelde"],
        ]},
    # 146-178 s: radar 100-170 s kapalı; kamera da 150. saniyede düşer. Dost olmayan üç hedefi gören
    # sensör kalmaz, izleri 6 s sonra silinir; radar dönünce aynı hedefler yeni ID'yle izlenir
    # (seed 42: 156. saniyede silinir, 173-174'te T53-T55 olarak onaylanır).
    "sensor_kaybi": {
        "bas": 146.0, "son": 178.0, "cikti": "sahne3d_sensor_kaybi.gif", "kamera": GENEL_KAMERA,
        "olaylar": [
            [0, "radar kapalı (100-170 s); hedefleri kamera ve konum bildirimi izliyor"],
            [150, "<b>kamera da düştü: dost olmayan üç hedefi gören sensör kalmadı</b>"],
            [156, "6 s güncellenmeyen izler (T1-T3) silindi; dostlar konum bildirimiyle sürüyor"],
            [170, "radar geri geldi (170 s); yeni izler onay bekliyor"],
            [173, "<b>aynı üç hedef yeni ID'lerle (T53-T55) izleniyor: ID switch</b>"],
        ]},
}


def tarayici_bul():
    for yol in TARAYICI_ADAYLARI:
        if Path(yol).exists():
            return yol
    for ad in ("msedge", "google-chrome", "chromium", "chromium-browser", "chrome"):
        if shutil.which(ad):
            return shutil.which(ad)
    sys.exit("Edge ya da Chrome bulunamadı.")


def bos_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def bekle_url(url, sure=120):
    son = time.time() + sure
    while time.time() < son:
        try:
            with urllib.request.urlopen(url, timeout=600) as r:
                return r.read()
        except OSError:
            time.sleep(0.5)
    sys.exit(f"Yanıt alınamadı: {url}")


def surec_baslat(komut, **kw):
    """Alt süreçleriyle birlikte kapatılabilecek bir süreç başlatır (bkz. surec_agaci_kapat)."""
    if os.name != "nt":
        kw["start_new_session"] = True   # kendi süreç grubu: killpg ile çocuklarıyla kapanır
    return subprocess.Popen(komut, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, **kw)


def surec_agaci_kapat(surec):
    """Süreci çocuklarıyla birlikte kapatır. web.py'nin hesaplama havuzu (ProcessPoolExecutor) ve
    tarayıcının yardımcı süreçleri, sadece ana süreç kapatılırsa arkada sahipsiz kalıp belleği doldurur."""
    if surec.poll() is not None:
        return
    if os.name == "nt":
        subprocess.run(["taskkill", "/PID", str(surec.pid), "/T", "/F"], capture_output=True)
    else:
        try:
            os.killpg(surec.pid, signal.SIGTERM)
        except ProcessLookupError:
            pass
    try:
        surec.wait(timeout=10)
    except subprocess.TimeoutExpired:
        surec.kill()


def gif_yaz(kareler, yol, fps):
    """Kareleri ortak bir paletle GIF'e çevirir (titremesiz, değişmeyen bölgeler tekrar yazılmaz)."""
    goruntuler = [Image.open(k).convert("RGB") for k in kareler]
    ornek = goruntuler[:: max(1, len(goruntuler) // 8)]
    kolaj = Image.new("RGB", (ornek[0].width, ornek[0].height * len(ornek)))
    for i, g in enumerate(ornek):
        kolaj.paste(g, (0, i * g.height))
    palet = kolaj.quantize(colors=256, method=Image.Quantize.MAXCOVERAGE)
    paletli = [g.quantize(palette=palet, dither=Image.Dither.NONE) for g in goruntuler]
    paletli[0].save(yol, save_all=True, append_images=paletli[1:], duration=round(1000 / fps),
                    loop=0, optimize=True)


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description="3D sahneden animasyonlu GIF üretir")
    p.add_argument("--senaryo", default="karistirma", choices=list(SENARYO_ADI))
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--tema", default="acik", choices=["acik", "koyu"], help="arayüz teması")
    p.add_argument("--bas", type=float, help="başlangıç zamanı (s); varsayılan senaryoya göre")
    p.add_argument("--son", type=float, help="bitiş zamanı (s); varsayılan senaryoya göre")
    p.add_argument("--adim", type=float, default=0.25, help="kareler arası simülasyon süresi (s)")
    p.add_argument("--fps", type=float, default=10.0)
    p.add_argument("--genislik", type=int, default=880)
    p.add_argument("--yukseklik", type=int, default=540)
    p.add_argument("--cikti", help="çıktı dosyası; varsayılan senaryoya göre results/ altında")
    args = p.parse_args()
    ayar_s = SENARYO_AYAR.get(args.senaryo, {"bas": 0.0, "son": 30.0, "kamera": GENEL_KAMERA, "olaylar": [],
                                             "cikti": f"sahne3d_{args.senaryo}.gif"})
    args.bas = ayar_s["bas"] if args.bas is None else args.bas
    args.son = ayar_s["son"] if args.son is None else args.son
    args.cikti = args.cikti or str(KOK / "results" / ayar_s["cikti"])

    if not shutil.which("node"):
        sys.exit("Node.js bulunamadı (22 ya da üstü gerekli).")
    web_port, cdp_port = bos_port(), bos_port()
    gecici = Path(tempfile.mkdtemp(prefix="sahne3d_gif_"))
    sunucu = tarayici = None
    try:
        sunucu = surec_baslat([sys.executable, str(KOK / "web.py"), "--port", str(web_port), "--tarayici-acma"],
                              cwd=KOK)
        bekle_url(f"http://127.0.0.1:{web_port}/api/bilgi")
        print(f"{args.senaryo}, seed={args.seed} hesaplanıyor...")
        bekle_url(f"http://127.0.0.1:{web_port}/api/kos?senaryo={args.senaryo}&seed={args.seed}")

        tarayici = surec_baslat([
            tarayici_bul(), "--headless=new", "--use-angle=swiftshader", "--enable-unsafe-swiftshader",
            "--hide-scrollbars", f"--remote-debugging-port={cdp_port}", f"--user-data-dir={gecici / 'profil'}",
            f"--window-size={args.genislik},{args.yukseklik}", "about:blank"])
        bekle_url(f"http://127.0.0.1:{cdp_port}/json/version")

        (gecici / "kareler").mkdir()
        ayar = {"port": cdp_port, "dizin": str(gecici / "kareler"),
                "url": f"http://127.0.0.1:{web_port}/#senaryo={args.senaryo}&seed={args.seed}"
                       f"&t={args.bas}&gorunum=3d&tema={args.tema}",
                "t0": args.bas, "t1": args.son, "adim": args.adim,
                "genislik": args.genislik, "yukseklik": args.yukseklik, "kamera": ayar_s["kamera"],
                "baslik": f"Çok sensörlü füzyon · 3D sahne · {SENARYO_ADI.get(args.senaryo, args.senaryo)} senaryosu",
                "olaylar": ayar_s["olaylar"]}
        (gecici / "ayar.json").write_text(json.dumps(ayar, ensure_ascii=False), encoding="utf-8")
        print("Kareler çekiliyor...")
        subprocess.run(["node", str(KOK / "araclar" / "cdp_kareler.mjs"), str(gecici / "ayar.json")], check=True)

        kareler = sorted((gecici / "kareler").glob("kare_*.png"))
        gif_yaz(kareler, args.cikti, args.fps)
        boyut = os.path.getsize(args.cikti) / 1e6
        print(f"-> {args.cikti} kaydedildi ({len(kareler)} kare, {boyut:.1f} MB)")
    finally:
        for surec in (tarayici, sunucu):
            if surec:
                surec_agaci_kapat(surec)
        shutil.rmtree(gecici, ignore_errors=True)


if __name__ == "__main__":
    main()
