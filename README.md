# Çok Sensörlü Veri Füzyonu

[![Testler](https://github.com/Goktugelbir/Cok-Sensorlu-Veri-Fuzyonu/actions/workflows/testler.yml/badge.svg)](https://github.com/Goktugelbir/Cok-Sensorlu-Veri-Fuzyonu/actions/workflows/testler.yml)

*Harekât sahasında durumsal farkındalığın artırılması*

Radar, EO/termal kamera ve konum bildirimi sensörlerinden gelen simüle edilmiş
konum ölçümlerini birleştirerek tek bir **ortak durum resmi** oluşturan ve
füzyonun tek sensöre göre kazancını ölçen bir Python projesi [1, 5]. Sonuçlar ayrıca
yerel bir web arayüzünde 2D harita ya da 3D sahne olarak etkileşimli izlenebilir
([Web arayüzü](#web-arayüzü)).

![3D sahne: karıştırma altında İHA-1'in sert kırılması](results/sahne3d.gif)

*Karıştırma senaryosu, 196-230 s (seed 42), web arayüzünün 3D sahnesi. Neye
bakmalı:*

- *Radar karıştırılıyor (kırmızı kubbe ve dalgalar). Füzyon bunu radarın
  ölçümleri ile izler arasındaki tutarsızlıktan (NIS) kendisi fark ediyor ve
  radara güvenini ~0.15'e indiriyor; etikette görülür.*
- *210. saniyede İHA-1 (sağdaki kırmızı iz, T3) 12 saniyede 90° sağa kırılıyor.
  Radar karıştırıldığı için ölçümler seyrek; IMM dönüşü 218. saniyede fark
  edip dönüş modeline geçiyor (sarı halka, etikette "dönüş %"). İz kopmuyor ve
  ID değişmiyor.*
- *Karıştırma 220. saniyede bitince radarın güveni adım adım yükseliyor
  (0.15 → ~0.6). İHA-1 228. saniyede düz uçuşa dönünce IMM de düz modele
  geri geçiyor.*

*Yükseklik görseldir; simülasyon 2 boyutludur (bkz. [3D sahne](#3d-sahne)).*

**İçindekiler:** [Amaç](#amaç) · [Saha ve sensörler](#saha-ve-sensörler) ·
[Yöntem](#yöntem) · [Kurulum](#kurulum) · [Çalıştırma](#çalıştırma) ·
[Web arayüzü](#web-arayüzü) · [3D sahne](#3d-sahne) ·
[Senaryo animasyonları](#senaryo-animasyonları-2d) · [Sonuçlar](#sonuçlar) ·
[Proje yapısı](#proje-yapısı) · [Ayar parametreleri](#ayar-parametreleri) ·
[Sınırlamalar](#sınırlamalar) · [Gelecek çalışmalar](#gelecek-çalışmalar) ·
[Kaynakça](#kaynakça)

> **Kısaca:** Bir sahada hareket eden beş hedefi üç farklı sensör izliyor:
> uzağı gören ama kaba ölçen bir radar, hassas ama sadece yakını gören bir
> kamera ve sadece dost birliklerin kendi konumunu bildirdiği bir sistem.
> Her biri tek başına eksik kalıyor: Radar gürültülü, kamera hedeflerin üçte
> birini hiç görmüyor, konum bildirimi dost olmayan hedefleri göremiyor. Bu proje, üç
> sensörün ölçümlerini birleştirip tek ve güvenilir bir "kim nerede" resmi
> çıkarıyor. Sis, radar karıştırma ve sensör arızası gibi durumlarda da
> çalışıyor; hedeflerden biri sert bir dönüş yaptığında izi kaybetmemek için
> iki hareket modelini birlikte kullanan bir IMM filtresinden yararlanıyor. Sonuç olarak füzyon, genel başarım ölçütü GOSPA'da (konum
> hatası, kaçırılan ve sahte hedefler birlikte), dört senaryonun hepsinde ve
> 30 tekrarın 30'unda tek başına en iyi sensörden daha iyi bir durum resmi
> veriyor. Sadece konum hatasına bakan RMSE'de ise yakın hedefleri gören kamera
> karıştırma ve sensör kaybı senaryolarında füzyona yakın ya da ondan düşük kalıyor (bkz. [Yorum](#yorum)). Bu bulgu, ayarlamada hiç kullanılmamış ikinci bir 30'luk tekrar setinde de
> doğrulandı. Füzyon izleri ayrıca dost/diğer etiketini de her koşuda
> doğru taşıyor ve bildirdikleri belirsizlik gerçek hatalarıyla uyumlu
> (filtre tutarlılığı, bkz. [NEES](#filtre-tutarlılığı-nees)). Proje bir **simülasyon demosudur**; gerçek sensör verisi
> kullanmaz (bkz. [Sınırlamalar](#sınırlamalar)).

> **In English:** A Python demo that fuses simulated radar, EO/IR camera and
> blue-force position reports into a single tactical picture. It covers time
> alignment of delayed measurements, online bias estimation, Mahalanobis gating
> with optimal assignment, IMM filtering (constant velocity + EKF coordinated
> turn) and NIS-based sensor trust. Across four scenarios (normal, fog,
> jamming, sensor loss) and 30 Monte Carlo runs, fusion beats the best single
> sensor in GOSPA in 30/30 runs per scenario. The result is confirmed on a
> held-out seed set. Two ablations show that sensor trust prevents false tracks
> under jamming, and that IMM beats a single constant-velocity filter in 119 of
> 120 runs by keeping track through a sharp 90° turn. A NEES
> consistency check shows that the IMM's reported uncertainty matches its
> actual error (ANEES 1.9, expected 2), while the constant-velocity filter's
> NEES on the manoeuvring UAV is about 5× the expected value (overconfident).

![Özet](results/ozet.png)

*Üst satır (başarılı örnek, sis): Kamera sisten etkilenince tek başına hedeflerin
%67'sini kaçırıyor. Füzyon radar ve konum bildirimiyle bu açığı kapatıyor ve en
düşük RMSE'yi veriyor. Alt satır (zorlu örnek, sensör kaybı): Radar ve kamera
150-170 s arasında aynı anda kapalı kalıyor. Bu sürede sadece dost birlikler
izlenebiliyor; diğer hedeflerin izleri kopuyor ve geri geldiklerinde yeni ID
alıyor. Kırmızı: dost olmayan iz, mavi: dost iz, gri: gerçek rota.
Figür seed=42 örnek koşusundandır; istatistikler için [Sonuçlar](#sonuçlar).*

## Amaç

- 10 km x 10 km'lik bir sahada hareket eden 5 hedefi (2'si dost) farklı
  özelliklere sahip üç sensörle izlemek,
- sensör ölçümlerini zaman, bias ve güven açısından hizalayıp tek bir iz
  listesinde birleştirmek,
- füzyonun tek sensörlere göre kazancını dört senaryoda (normal, sis,
  karıştırma, sensör kaybı) sayısal olarak göstermek.

## Saha ve sensörler

| Hedef | Tür | Rota |
|---|---|---|
| Araç-1 | diğer | düz, sabit 10 m/s |
| İHA-1 | diğer | 22 m/s, uzun sola dönüş ve ardından sert sağa kırılma (210-222 s, 12 s'de 90°) |
| İnsan Grubu | diğer | 1.15 m/s, hafif kıvrımlı (yaya grubu hızı: Moussaïd ve ark. [10]) |
| Dost Araç | **dost** | düz, hız değiştiren (8 → 16 → 5 m/s) |
| Dost İHA | **dost** | 18 m/s, 60° dönüş, ardından yavaşlama |

| Sensör | Konum / menzil | Gürültü (1σ) | Hız | Gecikme | Özel durum |
|---|---|---|---|---|---|
| Radar | (4, 4) km, 8 km | 12 m + 2 m/km | 1 Hz | 0.6-0.7 s | %90 tespit, tarama başına ~0.5 yanlış alarm; karıştırmada etki hedefin yönüne ve menziline bağlı (aşağıda) |
| EO/termal kamera | (5.5, 5) km, 3.5 km | 3 m + 4 m/km | 5 Hz | 0.3-0.35 s | tespit olasılığı hedef boyutu ve mesafeyle düşer (Johnson); sis: menzil x0.65, gürültü x3, tespit x0.5 |
| Konum bildirimi | sadece dostlar | 3 m | 0.5 Hz | 1.5-1.7 s | sabit bias (35, -20) m, kimlik taşır |

Sensörler aynı anda ölçmez (her birinin farklı bir faz kayması vardır). Her
ölçüm, sensörün beyan ettiği nominal gürültü kovaryansını taşır. Sis veya
karıştırma bu beyanı değiştirmez; bozulmayı füzyon merkezinin kendisi fark
etmek zorundadır.

**Kamera tespit modeli (Johnson kriterleri [11]).** Bir hedefin %50 olasılıkla
tespiti için kritik boyutu boyunca 1 çizgi çifti (~2 piksel) gerekir. Tespit
olasılığı P = x^E / (1 + x^E), E = 2.7 + 0.7x ile hesaplanır; x, hedefin
görüntüde kapladığı çizgi çifti sayısının bu eşiğe oranıdır. Kamera 1280 piksel
ve 10° yatay görüş açılı varsayılır. Kritik boyutlar: araç 2.3 m (NATO standart
araç hedefi), insan grubu 1.6 m, İHA 0.5 m. Bu yüzden kamera aracı 3.5 km'de
%98, İHA'yı 2 km'de %43 olasılıkla tespit eder. 3.5 km kameranın kapsama sınırı
olarak kalır.

**Radar karıştırma modeli (stand-off gürültü karıştırıcısı [12]).**
Karıştırıcı (7, 6.5) km'de, hedeflerden ayrı durur ve radarın gürültü tabanını
yükseltir.
- **Yöne bağlı:** Karıştırma/gürültü oranı (JNR) radarın karıştırıcıya bakan
  anten kazancına bağlıdır. Ana lobda 42 dB (2° hüzme, Gauss yaklaşımı), yan
  loblarda 30 dB daha düşük.
- **Menzile bağlı:** Hedefin SNR'ı radar denklemine göre menzilin 4. kuvvetiyle
  düşer (8 km'de 13 dB). Tespit olasılığı SINR'dan North yaklaşımıyla [13]
  hesaplanır; radara yakın hedefler karıştırmaya rağmen görülür (burn-through).
- **Ölçüm hatası:** √(1 + JNR) kat büyür; yan lobda ×4.1.
- **Sahte tespitler:** Karıştırıcı *yönündeki* gürültü şeridinde, rastgele
  menzillerde, tarama başına ortalama 6 sahte tespit oluşur.

## Yöntem

1. **Zaman senkronizasyonu:** Füzyon merkezi, en büyük gecikmeden uzun sabit
   bir pencere (2 s) kadar geriden çalışır. Pencere içindeki ölçümler alınış
   zamanına göre sıralanır, her taramadan önce bütün izler Kalman tahminiyle
   tam o ana taşınır ve sonunda 0.2 s'lik ortak zaman adımına hizalanır. Bu
   sayede gecikmeli ve sırası bozuk gelen ölçümler doğru anda işlenir [1].
2. **Bias düzeltme:** Konum bildirimindeki sabit sapma, radar ve/veya kamerayla
   desteklenen olgun izlere göre hesaplanan artıkların ağırlıklı ortalamasıyla
   kestirilir. Kestirim tamamlanana kadar bu ölçümler izi güncellemez; sadece
   kimlik etiketi ve bias örneği sağlar [1].
3. **İz ilişkilendirme:** Mahalanobis kapılama (χ², %99.9) [1] uygulanır;
   iz-ölçüm atama problemi `scipy.optimize.linear_sum_assignment` [4] ile
   çözülür. Bu fonksiyon Crouse'un [3] tarif ettiği en kısa artırma yolu
   yöntemini uygular; Macar algoritmasıyla aynı optimal atamayı bulur.
   Atanmayan ölçümden aday iz başlatılır; güven ağırlıklı 3 vuruşla iz onaylanır. Aday iz 2.5 s,
   onaylı iz 6 s güncellenmezse silinir. Çakışan çift izler birleştirilir [1].
4. **IMM filtresi** [1, 9]**:** Her iz, iki hareket modelini birlikte çalıştıran
   bir IMM (Interacting Multiple Model) filtresi taşır: sabit hız (CV, durum
   `[x, y, vx, vy]`, beyaz ivme σ = 1 m/s²) ve dönüş hızını da kestiren
   koordineli dönüş (CT, durum `[x, y, vx, vy, ω]`). CT modeli doğrusal
   olmadığı için genişletilmiş Kalman filtresiyle (EKF) [2] işlenir. Modellerin
   olasılıkları, Markov geçiş matrisi ve her ölçümün iki modele göre
   olabilirliğiyle güncellenir; çıktı iki modelin olasılık ağırlıklı
   birleşimidir. Füzyon merkezi tahmini düzensiz aralıklarla (her sensör
   taraması ve her 0.2 s'lik adımda) çağırdığı için geçiş matrisi 1 saniye
   için tanımlanır ve her adımda geçen süreye (dt) göre ölçeklenir. Böylece
   model olasılıkları tahmin sıklığından bağımsız kalır. Düz giden hedeflerde
   CV, İHA-1'in sert kırılmasında CT öne çıkar (bkz. [Yorum](#yorum)).
5. **Sensör güveni ve çelişki çözümü:** Her sensör için normalize inovasyon
   karesinin (NIS) [1, 6] hareketli ortalaması tutulur. Ortalama tolerans değerini (4)
   aşarsa sensörün güveni düşer ve ölçüm kovaryansı `R / güven` olarak
   büyütülür. Böylece karıştırılan radar ya da sisteki kamera, çelişkide daha
   az söz sahibi olur. Güveni düşük sensörün vuruşları da onaya daha az katkı
   verir, bu da karıştırmanın ürettiği sahte izleri engeller. Bu yaklaşım,
   ölçüm gürültüsü kovaryansını çevrimiçi kestiren uyarlamalı Kalman
   filtrelerinin [6] basitleştirilmiş bir biçimidir.
6. **İz güven skoru:** `1 - Π(1 - katkı_s · güven_s · e^{-Δt_s/5})`. Her iz, son
   3 saniyede kendisini destekleyen sensörlerin listesini taşır (animasyonda
   `[R,K,B]` = radar, kamera, konum bildirimi).

**Değerlendirme:** Füzyon zamanında her saniye onaylı izler gerçek hedeflere
optimal atamayla (`linear_sum_assignment`) eşlenir (eşik 250 m).

- **GOSPA** [8] (p = 2, α = 2, c = 250 m): Her anda eşleşen çiftlerin konum
  hatası ile kaçırılan ve sahte hedeflerin her biri için c²/2 cezası tek bir
  uzaklıkta toplanır; tablo zaman ortalamasını verir. Kapsama ve doğruluğu
  birlikte ölçtüğü için ana karşılaştırma ölçütüdür.
- **RMSE:** Sadece eşleşen iz-hedef çiftlerinin konum hatası (kaçırılan
  hedefleri cezalandırmaz).
- **Kaçırma oranı:** İz atanmamış (hedef, an) çiftlerinin oranı.
- **Yanlış iz:** Ömrünün yarısından fazlasında hiçbir hedefe eşlenmeyen iz.
- **ID switch:** Bir hedefi izleyen iz kimliğinin değişmesi.
- **Etiket doğruluğu:** Eşleşen (hedef, an) çiftlerinde izin dost/diğer
  etiketinin hedefin gerçek türüyle aynı olma oranı. Konum bildirimi desteği
  almamış bir iz "diğer" sayılır.
- **Filtre tutarlılığı (NEES)** [1]: Eşleşen her iz için konum hatası `e`,
  filtrenin kendi bildirdiği kovaryans `P` ile normalize edilir:
  `NEES = eᵀ P⁻¹ e`. Tutarlı bir filtrede bu değer 2 serbestlik dereceli
  ki-kare dağılır (ortalaması 2). 30 koşunun ortalaması (ANEES) için her anda
  %95'lik bir kabul bandı hesaplanır. Bandın üstü "filtre kendine fazla
  güveniyor", altı "fazla temkinli" demektir. Ayrıntılar:
  [`src/tutarlilik.py`](src/tutarlilik.py).

Tek sensör sonuçları, aynı füzyon hattının sadece o sensörle çalıştırılmasıyla
elde edilir.

## Kurulum

```bash
git clone https://github.com/Goktugelbir/Cok-Sensorlu-Veri-Fuzyonu.git
cd Cok-Sensorlu-Veri-Fuzyonu
python -m pip install -r requirements.txt
```

Python 3.10+ ile numpy, scipy, matplotlib ve pillow gerekir; testler için pytest.

## Çalıştırma

```bash
python main.py --senaryo sis        # tek senaryo: normal | sis | karistirma | sensor_kaybi
python main.py --hepsi              # tüm senaryolar, 30 seed (~7 dk, çok çekirdekli)
python main.py --hepsi --tekrar 5   # daha az koşu, daha hızlı
python main.py --hepsi --gif-yok    # animasyonsuz
python main.py --hepsi --ilk-seed 100 --gif-yok   # bağımsız doğrulama (seed 100-129)
python -m pytest                    # birim testleri
python web.py                       # web arayüzü: http://localhost:8000
python araclar/sahne3d_gif.py                          # README'nin başındaki 3D GIF (karıştırma)
python araclar/sahne3d_gif.py --senaryo sensor_kaybi   # sensör kaybı 3D GIF'i
```

`araclar/sahne3d_gif.py` için Microsoft Edge ya da Google Chrome ve Node.js 22+
gerekir; araç web arayüzünü görünmez bir tarayıcıda açıp 3D sahneyi kare kare
çeker (~5 dk). Zaman aralığı, kamera açısı ve alt yazılar her senaryo için
aracın başındaki `SENARYO_AYAR` sözlüğündedir; `--tema koyu`, `--bas`, `--son`
ve `--cikti` ile değiştirilebilir.

Çıktılar `results/` klasörüne yazılır: `<senaryo>.gif`, `karsilastirma.png`,
`ozet.png`, `nees.png`, `sonuclar.json`, `sonuclar.md`. Animasyonlar ve özet figür
`seed=42` örnek koşusundan, tablolar `seed=42…71` arasındaki 30 koşudan
üretilir. Tohumlar sabit olduğu için sonuçlar her çalıştırmada aynıdır.

**Hız:** 300 saniyelik bir senaryonun füzyonu tek çekirdekte IMM ile yaklaşık
2-5 s, sadece sabit hız (CV) filtresiyle 1-2 s sürer (Python 3.11, 12
çekirdekli bir dizüstü bilgisayar; en yavaşı yanlış alarmların yoğun olduğu
karıştırma). Bu, IMM ile gerçek zamandan yaklaşık 60-150 kat hızlı demektir.
Süre, örnek koşuda her senaryo için ekrana yazdırılır.

> **Not:** `--senaryo` ile tek senaryo çalıştırıldığında tablo ve grafik,
> dört senaryonun ortak dosyalarını ezmemek için senaryo adını taşıyan ayrı
> dosyalara yazılır: `karsilastirma_<senaryo>.png`, `sonuclar_<senaryo>.json`,
> `sonuclar_<senaryo>.md` (normal senaryoda ayrıca `nees_normal.png`). Bu
> dosyalar git'e eklenmez (`.gitignore`). Ortak
> `karsilastirma.png` ve `sonuclar.*` sadece `--hepsi` ile güncellenir.

## Web arayüzü

![Web arayüzü](results/web_arayuzu.png)

*Karıştırma senaryosu, seed 42, t = 150 s (açık tema). Radar "KARIŞTIRMA"
durumunda ve füzyonun ona verdiği güven 0.18'e düşmüş. Karıştırıcı yönündeki
şeritte oluşan sahte tespitler (turuncu noktalar) haritada görünüyor ama sahte
ize dönüşmüyor. Sağ alttaki tabloya göre aynı koşuda güven mekanizması
kapatılınca ("Güven kapalı") 44 sahte iz oluşuyor ve GOSPA 21 m'den 142 m'ye
çıkıyor; satıra tıklanınca bu izler haritada görülür. "Anlık izler" panelinde
o an dönüş yapan Dost İHA'nın izi (T5) dönüş modelinde (%54), diğer izler düz
modelde.*

```bash
python web.py              # tarayıcıda http://localhost:8000 açılır (Ctrl+C ile durur)
python web.py --port 8080  # farklı port
python web.py --tarayici-acma  # tarayıcıyı otomatik açma
```

Sadece Python standart kütüphanesiyle (`http.server`) çalışan yerel bir
arayüz; internet bağlantısı gerekmez:

- Senaryo kartlarından biri ve seed seçilip **Koştur**'a basılır. Altı
  konfigürasyon paralel koşturulur (~10 s); sonuçlar önbelleğe alınır.
- Sağ üstteki düğmeyle **açık** ve **koyu** tema arasında geçilir (2D harita ve
  3D sahne de temaya uyar). Seçim tarayıcıda saklanır; varsayılan açık temadır.
- Harita oynat/durdur ve zaman çubuğuyla oynar (boşluk tuşu da çalışır). Gerçek
  rotalar, son 3 saniyenin ham ölçümleri, füzyon izleri ve sensör menzilleri
  ayrı katmanlar olarak açılıp kapatılabilir.
- Bir izin ucuna gelince ID, dost/diğer bilgisi, güven skoru, IMM model
  olasılıkları (CV / CT), destekleyen sensörler, konum ve hız görünür. "Anlık
  izler" panelinde her izin baskın hareket modeli (Düz / Dönüş) yazar.
- Sağdaki panel her sensörün anlık durumunu (AÇIK / SİS / KARIŞTIRMA /
  KAPALI) ve füzyonun ona verdiği güveni gösterir. Kapalı bir sensöre ölçüm
  gelmediği için güveni donar; panel bunu "ölçüm yok" olarak soluk gösterir.
- Sonuç tablosunda bir satıra tıklayınca o konfigürasyonun izleri gösterilir.
  Her sütunun en iyi değeri vurgulanır. Örneğin "Güven kapalı" seçilince
  karıştırmadaki sahte izler haritada görülür.
- Belirli bir an doğrudan açılabilir:
  `http://localhost:8000/#senaryo=karistirma&t=150&konfig=fuzyon_guvensiz`
  (3D sahne için `&gorunum=3d`, tema için `&tema=koyu` ya da `&tema=acik` eklenir).

![Dört senaryoda sensör durumu paneli](results/web_sensor_durumu.png)

*Sensör durumu paneli, seed 42 (alt yazılar rapordaki İngilizce adlarla):
(a) normal, t = 150 s: bütün sensörler açık ve güvenleri 1. (b) Sis,
t = 150 s: kameranın beyan etmediği üç kat gürültü NIS'ten fark ediliyor ve
güveni 0.29'a düşüyor. (c) Karıştırma, t = 150 s: radarın güveni 0.18.
(d) Sensör kaybı, t = 160 s: radar ve kamera aynı anda kapalı, ölçüm
gelmediği için güvenleri "ölçüm yok" olarak soluk gösteriliyor; sadece konum
bildirimi çalışıyor.*

### 3D sahne

![3D sahne](results/web_3d.png)

*Karıştırma senaryosu, seed 42, t = 150 s, 3D sahne (açık tema). Karıştırıcı
"ETKİN"; çevresindeki kırmızı kubbe ve genişleyen dalgalar karıştırmayı,
radarın kırmızıya dönen menzil kubbesi ve 0.18'lik güveni de etkisini
gösteriyor. Kamera açık ve güveni 1.00. Dost İHA'nın izi (T5) dönüş
modelinde (%54).*

Haritanın üstündeki **3D sahne** sekmesi aynı koşuyu üç boyutlu gösterir. Zaman
çubuğu, oynatma, katmanlar ve sonuç tablosundaki konfigürasyon seçimi iki
görünümde ortaktır.

- **Sensörler:** Radar direği, menzil kubbesi ve dönen tarama ışını (kubbe
  karıştırmada kırmızıya döner); kamera direği ve görüş konisi (sisteyken
  koni daralır). Kapanan sensör grileşir.
- **Ortam:** Sis senaryosunda sahaya sis bulutları çöker; karıştırmada
  karıştırıcının çevresinde parazit bulutu ve dalgalar belirir.
- **Hedefler:** Kara araçları zeminde, İHA'lar havada. Hava araçlarından zemine
  inen çizgi, gerçek konumun zemindeki izdüşümünü gösterir.
- **Füzyon izleri:** Zeminde, eskiden yeniye belirginleşen 60 saniyelik
  şeritler ve iz işareti. IMM'de dönüş modeli baskın olan izin etrafında sarı
  bir halka döner. Etiketler ID, güven skoru, destekleyen sensörler ve dönüş
  modeli olasılığını gösterir.
- **Ölçümler:** Son 3 saniyenin ham ölçümleri sensör renginde noktalar;
  konum bildirimleri dost birliğin üstünde genişleyen mor halkalarla belirir.
- **Kamera:** Fareyle döndürme, kaydırma ve yakınlaştırma; "Takip" menüsüyle
  seçilen hedefi izleme (ör. İHA-1'in 210. saniyedeki sert kırılması);
  otomatik dönüş.

![Dört senaryonun 3D sahnesi](results/web_3d_senaryolar.png)

*Dört senaryo aynı kamera açısından, seed 42: (a) normal, t = 150 s.
(b) Sis, t = 150 s: sahaya sis bulutları çökmüş, kameranın menzili daralmış
ve güveni 0.29. (c) Karıştırma, t = 150 s. (d) Sensör kaybı, t = 160 s: radar
ve kamera kapalı ve grileşmiş; dost olmayan üç hedefin izleri silinmiş, sadece
konum bildirimiyle izlenen dost birlikler (T4, T5) kalmış.*

> **Not:** Simülasyon 2 boyutludur. Hava araçlarının yüksekliği (450 m)
> sadece görseldir ve hiçbir hesaba girmez. Füzyon izleri, kestirimin kendisi
> 2 boyutlu olduğu için zemin düzleminde çizilir. 3D sahne
> [three.js](https://threejs.org) (r170, MIT lisansı) ile çizilir; kütüphane
> `web/vendor/` klasöründedir, internet bağlantısı gerekmez. WebGL destekleyen
> güncel bir tarayıcı gerekir.

README'deki 3D animasyonlar (başta karıştırma, [Yorum](#yorum) bölümünde
sensör kaybı) bu sahneden `python araclar/sahne3d_gif.py` ile üretilir. Araç
sahneyi bir kayıt modunda çizer: radar taraması, karıştırıcı dalgaları gibi
animasyonlar gerçek saat yerine sabit adımlı bir sanal saatle ilerler, bu
yüzden GIF her üretimde aynı çıkar.

## Senaryo animasyonları (2D)

`python main.py` her senaryo için seed 42 koşusunun tamamını (0-300 s, 3
saniyede bir kare) 2D harita animasyonu olarak kaydeder.

| Normal | Sis |
|---|---|
| ![Normal senaryo](results/normal.gif) | ![Sis senaryosu](results/sis.gif) |
| Bozulma yok. Radar (turuncu) her hedefi görür ama kaba ölçer; kamera (yeşil) yakındakileri hassas ölçer; konum bildirimi (mor) sadece iki dostu görür. Füzyon izleri hepsini tek resimde birleştirir. | 60. saniyeden sonra kameranın menzil dairesi küçülür ve ölçümleri dağılır. Füzyon kameraya güvenini düşürür, izler radar ve konum bildirimiyle sürer. |
| **Karıştırma** | **Sensör kaybı** |
| ![Karıştırma senaryosu](results/karistirma.gif) | ![Sensör kaybı senaryosu](results/sensor_kaybi.gif) |
| 80-220 s arasında karıştırıcı yönündeki şeritte sahte radar tespitleri belirir. Güveni düşen radarın tespitleri sahte ize dönüşmez. | Radar 100-170 s, kamera 150-230 s, konum bildirimi 200-260 s kapalıdır (noktalı gri daire). 150-170 s arasında dost olmayan hedeflerin izleri kopar ve radar dönünce yeni ID alır. |

Gri çizgiler gerçek rotaları, küçük renkli noktalar son 3 saniyenin ham
ölçümlerini, kalın çizgiler füzyon izlerini (ID, güven skoru, destekleyen
sensörler) gösterir; mavi iz dost, kırmızı iz diğer hedeflerdir. Kesikli
daireler sensör menzilleridir. Alttaki satırlar her sensörün o anki durumunu ve
füzyonun ona verdiği güveni yazar.

## Sonuçlar

Her senaryo 30 farklı seed ile (42-71) koşturulmuştur; değerler
**ortalama ± standart sapma** olarak verilmiştir. Hedef rotaları sabit,
sensör gürültüsü, tespitler, yanlış alarmlar ve gecikmeler her seed'de
farklıdır. İki satır ablasyondur; aynı füzyon hattı tek bir bileşeni
kapatılarak çalıştırılmıştır:

- **Füzyon (güven ağırlıklandırma kapalı):** NIS tabanlı sensör güveni devre
  dışı (bütün sensörlerin güveni 1'de sabit).
- **Füzyon (IMM kapalı, sadece CV):** IMM yerine tek bir sabit hız Kalman
  filtresi.

Tabloyu okurken:

- Sis sadece kamerayı, karıştırma sadece radarı etkiler. Bu yüzden "sis / sadece
  radar" satırı "normal / sadece radar" ile, "karistirma / sadece kamera"
  satırı da "normal / sadece kamera" ile pratikte aynıdır.
- Konum bildirimi sadece dost birlikleri gördüğünden, beş hedeften üçünü hiç
  göremez. Kaçırma oranının alt sınırı bu yüzden %60'tır. Kameranın ~%32'lik
  kaçırması menzil dışında kalan hedeflerden ve uzaktaki küçük hedeflerin (İHA)
  düşük tespit olasılığından gelir.
- Radar ve kamera kimlik bilgisi taşımaz; bu sensörlerin izleri hep "diğer"
  etiketlidir. Etiket doğrulukları, gördükleri hedefler arasındaki dost
  olmayanların payıdır (radar: 3/5 = %60). Konum bildirimi sadece dostları
  gördüğü için %100 alır, ama hedeflerin %61'ini kaçırır.

| Senaryo | Konfigürasyon | RMSE (m) | GOSPA (m) | Kaçırma (%) | Yanlış iz | ID switch | Etiket doğruluğu (%) |
|---|---|---:|---:|---:|---:|---:|---:|
| normal | Sadece radar | 13.4 ± 0.7 | 34.2 ± 1.5 | 1.5 ± 0.1 | 0.0 ± 0.0 | 0.1 ± 0.3 | 60.0 ± 0.1 |
| normal | Sadece kamera | 9.4 ± 1.0 | 177.2 ± 2.0 | 31.8 ± 0.5 | 0.0 ± 0.0 | 0.6 ± 0.8 | 72.2 ± 0.3 |
| normal | Sadece konum bildirimi | 40.5 ± 0.2 | 313.3 ± 0.3 | 60.8 ± 0.1 | 0.0 ± 0.0 | 0.0 ± 0.2 | 100.0 ± 0.0 |
| normal | Füzyon (güven ağırlıklandırma kapalı) | 8.6 ± 0.6 | 21.1 ± 0.9 | 1.1 ± 0.1 | 0.0 ± 0.0 | 0.0 ± 0.0 | 100.0 ± 0.0 |
| normal | Füzyon (IMM kapalı, sadece CV) | 12.7 ± 0.8 | 26.2 ± 1.1 | 1.2 ± 0.1 | 0.0 ± 0.0 | 1.0 ± 0.0 | 100.0 ± 0.0 |
| normal | **Füzyon** | 8.6 ± 0.6 | 21.1 ± 0.9 | 1.1 ± 0.1 | 0.0 ± 0.0 | 0.0 ± 0.0 | 100.0 ± 0.0 |
| sis | Sadece radar | 13.4 ± 0.7 | 34.2 ± 1.5 | 1.5 ± 0.1 | 0.0 ± 0.0 | 0.1 ± 0.3 | 60.0 ± 0.1 |
| sis | Sadece kamera | 17.0 ± 2.2 | 322.0 ± 3.7 | 67.1 ± 1.5 | 0.0 ± 0.2 | 0.9 ± 0.5 | 84.6 ± 2.6 |
| sis | Sadece konum bildirimi | 40.5 ± 0.2 | 313.3 ± 0.3 | 60.8 ± 0.1 | 0.0 ± 0.0 | 0.1 ± 0.3 | 100.0 ± 0.0 |
| sis | Füzyon (güven ağırlıklandırma kapalı) | 12.6 ± 1.1 | 37.2 ± 6.1 | 1.2 ± 0.1 | 1.6 ± 1.4 | 1.0 ± 1.3 | 100.0 ± 0.0 |
| sis | Füzyon (IMM kapalı, sadece CV) | 15.0 ± 0.9 | 34.8 ± 1.7 | 1.5 ± 0.2 | 0.0 ± 0.0 | 1.0 ± 0.0 | 100.0 ± 0.0 |
| sis | **Füzyon** | 11.2 ± 0.9 | 27.6 ± 1.5 | 1.2 ± 0.1 | 0.0 ± 0.0 | 0.1 ± 0.3 | 100.0 ± 0.0 |
| karistirma | Sadece radar | 35.1 ± 3.3 | 115.3 ± 6.7 | 10.6 ± 1.7 | 0.1 ± 0.3 | 1.6 ± 0.8 | 65.6 ± 0.9 |
| karistirma | Sadece kamera | 9.5 ± 1.2 | 177.3 ± 1.4 | 31.8 ± 0.4 | 0.0 ± 0.0 | 0.6 ± 0.7 | 72.1 ± 0.3 |
| karistirma | Sadece konum bildirimi | 40.4 ± 0.2 | 313.3 ± 0.5 | 60.9 ± 0.2 | 0.0 ± 0.0 | 0.0 ± 0.2 | 100.0 ± 0.0 |
| karistirma | Füzyon (güven ağırlıklandırma kapalı) | 11.5 ± 2.3 | 155.4 ± 10.0 | 1.3 ± 0.2 | 45.4 ± 4.2 | 1.0 ± 1.5 | 100.0 ± 0.0 |
| karistirma | Füzyon (IMM kapalı, sadece CV) | 15.7 ± 1.0 | 29.7 ± 1.2 | 1.2 ± 0.1 | 0.0 ± 0.0 | 1.0 ± 0.2 | 100.0 ± 0.0 |
| karistirma | **Füzyon** | 9.6 ± 0.8 | 23.1 ± 2.1 | 1.1 ± 0.1 | 0.0 ± 0.2 | 0.0 ± 0.0 | 100.0 ± 0.0 |
| sensor_kaybi | Sadece radar | 13.8 ± 0.4 | 116.7 ± 1.0 | 23.8 ± 0.2 | 0.0 ± 0.0 | 5.0 ± 0.0 | 60.0 ± 0.1 |
| sensor_kaybi | Sadece kamera | 9.5 ± 1.5 | 254.8 ± 2.1 | 54.8 ± 0.6 | 0.0 ± 0.0 | 4.3 ± 0.6 | 75.6 ± 0.7 |
| sensor_kaybi | Sadece konum bildirimi | 40.4 ± 0.2 | 329.9 ± 0.2 | 68.8 ± 0.1 | 0.0 ± 0.0 | 2.0 ± 0.0 | 100.0 ± 0.0 |
| sensor_kaybi | Füzyon (güven ağırlıklandırma kapalı) | 10.2 ± 0.5 | 41.1 ± 1.0 | 4.6 ± 0.1 | 0.0 ± 0.0 | 3.0 ± 0.0 | 100.0 ± 0.0 |
| sensor_kaybi | Füzyon (IMM kapalı, sadece CV) | 14.0 ± 0.8 | 47.7 ± 1.4 | 5.0 ± 0.2 | 0.0 ± 0.0 | 4.2 ± 0.4 | 100.0 ± 0.0 |
| sensor_kaybi | **Füzyon** | 10.2 ± 0.5 | 41.1 ± 1.0 | 4.6 ± 0.1 | 0.0 ± 0.0 | 3.0 ± 0.0 | 100.0 ± 0.0 |

| Senaryo | Füzyonun en iyi tek sensörden düşük olduğu koşu: RMSE | GOSPA |
|---|---:|---:|
| normal | 25/30 | 30/30 |
| sis | 30/30 | 30/30 |
| karistirma | 12/30 | 30/30 |
| sensor_kaybi | 8/30 | 30/30 |

| Senaryo | Bias kestirimi x (m) | Bias kestirimi y (m) | Kestirim hatası (m) |
|---|---:|---:|---:|
| normal | 36.1 ± 2.6 | -19.9 ± 2.4 | 3.2 ± 1.7 |
| sis | 36.1 ± 2.5 | -20.0 ± 2.4 | 3.2 ± 1.6 |
| karistirma | 35.9 ± 2.6 | -19.9 ± 2.2 | 3.1 ± 1.7 |
| sensor_kaybi | 36.1 ± 2.5 | -19.8 ± 2.3 | 3.0 ± 1.8 |

![Karşılaştırma](results/karsilastirma.png)

### Yorum

- **Genel başarım (GOSPA):** Füzyon **dört senaryonun hepsinde, 30 koşunun
  30'unda** en iyi tek sensörden daha düşük GOSPA veriyor. Normal senaryoda
  füzyon 21.1 ± 0.9 m; en iyi tek sensör radar 34.2 ± 1.5 m, kamera
  177.2 ± 2.0 m.
- **RMSE ve kamera:** Sadece eşleşen izlere bakan RMSE'de füzyon normal ve
  sis senaryolarında da çoğunlukla en iyi tek sensörden daha iyi (normal:
  8.6 ve kamera 9.4 m, 25/30 koşu; sis: 11.2 ve radar 13.4 m, 30/30 koşu).
  Karıştırma ve sensör kaybında ise kamera füzyona yakın ya da ondan biraz
  düşük kalıyor (karıştırma 9.5 ve 9.6 m, 12/30; sensör kaybı 9.5 ve 10.2 m,
  8/30). Bunun sebebi kameranın hedeflerin %32-55'ini hiç görmemesi; RMSE'si
  sadece menzili içindeki yakın hedeflerden hesaplanıyor. Kaçırılan hedefleri
  de cezalandıran GOSPA bu yanılgıyı ortadan kaldırıyor (kamera 177 m, füzyon
  21 m).
- **Kapsama:** Füzyon her senaryoda en düşük ya da eşit en düşük kaçırma
  oranını veriyor (%1.1-4.6). Tek sensörlerde bu oran %1.5-69 arasında.
- **Kimlik:** Füzyon, eşleşen izlerin **%100'ünde** dost/diğer etiketini doğru
  veriyor. Tek sensörlerden hiçbiri hem yüksek kapsama hem doğru etiket
  sağlayamıyor: Radar her hedefi görüyor ama dostları ayırt edemiyor (%60).
  Konum bildirimi etiketi doğru veriyor ama dost olmayanları hiç görmüyor.
- **Ablasyon, IMM'nin değeri:** IMM yerine tek bir sabit hız filtresi
  kullanılınca füzyon her senaryoda kötüleşiyor: GOSPA normalde 21.1'den
  26.2 m'ye, RMSE 8.6'dan 12.7 m'ye çıkıyor. IMM, RMSE'de dört senaryonun
  hepsinde **30 koşunun 30'unda**, GOSPA'da karıştırmadaki bir koşu dışında
  hepsinde (**120 koşunun 119'u**) daha iyi. Farkın büyük kısmı
  İHA-1'in sert sağa kırılmasından (210-222 s) geliyor: CV filtresi her
  koşuda bu dönüşte izi kaybedip yeni ID açıyor (1 ID switch), IMM ise
  dönüş modeline geçerek izi koruyor. Model olasılıkları da beklenen gibi
  ayrışıyor: Düz giden hedeflerde CT modelinin olasılığı %6-15, sert dönüşte
  ortalama %61.
- **Ablasyon, sensör güveninin değeri:** Güven ağırlıklandırma kapatılınca
  karıştırma senaryosunda ortalama **45.4 ± 4.2 sahte iz** oluşuyor ve GOSPA
  23.1'den 155.4 m'ye çıkıyor (RMSE 9.6 → 11.5 m). Güven açıkken sahte iz
  sayısı 0.0 ± 0.2. Sis senaryosunda 1.6 sahte iz, 1.0 ID switch ve
  27.6 → 37.2 m GOSPA artışı görülüyor. Normal ve sensör kaybı
  senaryolarında iki satır aynı; bu beklenen bir sonuç, çünkü bozulmuş bir
  sensör yokken güven zaten 1'de kalıyor. Bu sonuç hem yanlış iz ölçütünün
  çalıştığını hem de iyileşmenin NIS mekanizmasından geldiğini gösteriyor.
- **Bias düzeltme:** Konum bildirimindeki (35, -20) m sapma, 30 koşu üzerinden
  (36.1 ± 2.6, -19.9 ± 2.4) m olarak kestiriliyor; kestirim hatası
  3.2 ± 1.7 m (dört senaryoda da 3.0-3.2 m). Düzeltilmemiş konum bildiriminin
  hatası ise ~40 m. x bileşeninde küçük bir sistematik sapma olabilir:
  Ortalamanın standart hatası ~0.47 m iken 42-71 kümesinde fark +1.1 m
  (~2.3 standart hata). Bağımsız 100-129 kümesinde ise kestirim 35.4 m ve fark
  belirgin değil; 60 koşunun birleşik ortalaması 35.7 ± 0.3 m. Olası kaynak,
  bias'ın radar/kamera izlerine göre kestirilmesi ve bu izlerin kendi
  hatalarının kestirime sızmasıdır. Etkisi, tek koşudaki kestirim
  belirsizliğinin (~2.5 m) yanında küçüktür.
- **Karıştırma:** Radarın güveni karıştırma süresince ~0.15-0.2'ye düşüyor.
  Karıştırıcı yönündeki hedefler radarda neredeyse hiç görülmüyor, yan
  loblardaki hedeflerin ölçüm hatası büyüyor. Radarın tek başına GOSPA'sı
  115 m'ye, RMSE'si 35 m'ye çıkarken füzyon 23.1 m GOSPA ve 9.6 m RMSE'de
  kalıyor.
- **Sensör kaybı (zayıf nokta):** Radar ve kamera 150-170 s arasında aynı anda
  kapalı. Dost olmayan hedeflerin izleri 6 s sonra siliniyor ve sensörler geri
  gelince yeni ID ile başlıyor (her koşuda 3 ID switch). Füzyonun GOSPA'sı da
  bu yüzden en yüksek bu senaryoda (41.1 m).

![3D sahne: sensör kaybında izlerin kopması ve yeni ID ile geri gelmesi](results/sahne3d_sensor_kaybi.gif)

*Sensör kaybı, 146-178 s (seed 42). Radar 100. saniyeden beri kapalı;
150. saniyede kamera da düşüyor. Dost olmayan üç hedefi (Araç-1, İHA-1, İnsan
Grubu) gören sensör kalmıyor: izleri (T1-T3) 153. saniyede destekleyen
sensörünü kaybediyor ve 156. saniyede siliniyor. Dost birlikler (T4, T5) konum
bildirimiyle izlenmeye devam ediyor. Radar 170. saniyede geri gelince aynı üç
hedef 173-174. saniyelerde yeni ID'lerle (T53-T55) onaylanıyor; tablodaki 3 ID
switch budur. İz yeniden bağlama (re-identification) bu açığı kapatabilir
(bkz. [Gelecek çalışmalar](#gelecek-çalışmalar)).*

### Filtre tutarlılığı (NEES)

İzlerin konumu doğru olsa bile, filtrenin bildirdiği belirsizlik yanlışsa
ilişkilendirme kapıları ve sensör güveni yanlış çalışır. Bu yüzden konum
NEES'i hem IMM hem de sadece CV filtresiyle, 30 koşu üzerinden ölçüldü.

| Senaryo | Füzyon (IMM) ANEES | IMM bantta (%) | Sadece CV ANEES | CV bantta (%) | İHA-1 ANEES (IMM / CV) |
|---|---:|---:|---:|---:|---:|
| normal | 1.88 | 74 | 3.58 | 69 | 2.1 / 9.7 |
| sis | 2.23 | 64 | 3.50 | 62 | 2.4 / 8.1 |
| karistirma | 1.96 | 72 | 3.88 | 67 | 2.3 / 11.0 |
| sensor_kaybi | 1.85 | 72 | 3.18 | 65 | 2.1 / 8.0 |

"Bantta" sütunu, ANEES'in %95 kabul bandında kaldığı (hedef, an) oranıdır;
en az 15 koşuda eşleşmesi olan noktalar sayılır. Tamamen tutarlı bir filtrede
bu oran ~%95 olur.

![NEES](results/nees.png)

- **IMM tutarlı, CV dönüşlerde kendine fazla güveniyor:** IMM'nin ANEES'i
  her senaryoda beklenen 2'ye yakın (1.9-2.2). Sadece CV filtresi düz giden
  hedeflerde IMM ile aynı, ama İHA-1'de 9.7: Hatası, bildirdiği belirsizliğin
  yaklaşık 2.2 katı (√4.8). Bu yalnızca sert kırılmada değil, yumuşak sola
  dönüş boyunca da sürüyor (ANEES ~10); filtre hedefin gerisinde kaldığı
  halde bunu bilmiyor. IMM ise bandın üstüne sadece sert kırılmanın ilk
  saniyelerinde (213-227 s), dönüş modeline geçene kadar çıkıyor.
- **Bandın dışı çoğunlukla "temkinli" tarafta:** Normal senaryoda IMM'nin
  bant dışında kaldığı noktaların çoğu bandın altında (noktaların %21'i
  altta, %6'sı üstte): Düz seyirde belirsizliğini biraz fazla tahmin
  ediyor. Bu, iki modelin karışımının kovaryansa eklediği yayılmanın bilinen
  bir sonucu ve güvenli taraftır; izin kapıdan düşmesine değil, kapının
  biraz geniş tutulmasına yol açar. Bantta kalma oranının ideal %95'in
  altında kalmasının (sis dışındaki senaryolarda %72-74) ana sebebi budur.
- **Sis, bildirilmeyen gürültü:** Sis senaryosunda iki filtre de bandın
  üstüne daha sık çıkıyor (noktaların ~%25'i). Kameranın sisteki üç kat
  gürültüsü beyan edilen kovaryansa yansımadığı için bu beklenen bir sonuç;
  NIS tabanlı sensör güveni bu farkı kısmen telafi ediyor (ANEES 2.2).

### Bağımsız doğrulama

Parametreler geliştirme sırasında seed 42 (IMM için 42-47) üzerinde
ayarlandı ve ana tablo da 42'den başlıyor. Bu yüzden aynı deney, ayarlamada
hiç kullanılmamış **seed 100-129** ile tekrarlandı
(`python main.py --hepsi --ilk-seed 100 --gif-yok`, tam tablo:
[`results/dogrulama_seed100.md`](results/dogrulama_seed100.md)).

| Senaryo | Füzyon GOSPA (m), seed 42-71 | Füzyon GOSPA (m), seed 100-129 | IMM kapalı (CV) GOSPA (m), seed 100-129 | En iyi tek sensör GOSPA (m), seed 100-129 | Füzyon kazandı (GOSPA / RMSE), seed 100-129 |
|---|---:|---:|---:|---:|---:|
| normal | 21.1 ± 0.9 | 21.0 ± 1.3 | 26.3 ± 1.5 | 33.8 ± 1.1 (radar) | 30/30 · 24/30 |
| sis | 27.6 ± 1.5 | 27.4 ± 1.2 | 34.7 ± 1.8 | 33.8 ± 1.1 (radar) | 30/30 · 30/30 |
| karistirma | 23.1 ± 2.1 | 23.0 ± 1.7 | 33.1 ± 9.9 | 114.1 ± 6.7 (radar) | 30/30 · 13/30 |
| sensor_kaybi | 41.1 ± 1.0 | 41.6 ± 1.1 | 48.0 ± 1.1 | 116.8 ± 1.5 (radar) | 30/30 · 5/30 |

Sonuçlar iki seed kümesinde pratikte aynı. Füzyonun koşu başına GOSPA ve
RMSE değerleri iki küme arasında Mann-Whitney U testiyle karşılaştırıldı;
hiçbir senaryoda anlamlı fark yok (GOSPA p = 0.25 / 0.99 / 0.77 / 0.14,
RMSE p = 0.46 / 0.73 / 0.51 / 0.09; sırasıyla normal, sis, karıştırma, sensör
kaybı). Anlamlı fark bulunmaması tek başına eşitliği kanıtlamaz, ama ortalamalar
arasındaki fark (≤ 0.5 m GOSPA) koşular arası saçılmanın da altında. Bu
kümede de füzyon her senaryoda 30/30 koşuda en düşük GOSPA'yı, IMM ise
30/30 koşuda CV'den daha düşük GOSPA ve RMSE'yi veriyor. Ablasyondaki sahte
iz sayısı (karıştırma: 42.7 ± 4.9), bias kestirim hatası (2.7-2.9 m), %100
etiket doğruluğu ve filtre tutarlılığı (IMM ANEES 1.81-2.20, CV'de İHA-1 için
9.8) da korunuyor. Yani bulgular ayarlamada kullanılan seed'lere
özgü değil.

## Proje yapısı

```
Cok-Sensorlu-Veri-Fuzyonu/
  main.py                  komut satırı, senaryo koşturma, tablo ve grafik üretimi
  web.py                   yerel web sunucusu (http.server) ve /api/kos JSON uç noktası
  web/index.html           arayüz: 2D harita (canvas), paneller, açık/koyu tema
  web/sahne3d.js           3D sahne (three.js)
  web/favicon.svg          sekme simgesi (logo)
  web/vendor/              three.js r170 ve lisansı (MIT)
  src/saha.py              saha ve hedef rotaları
  src/sensorler.py         sensör modelleri ve senaryo olayları
  src/kalman.py            CV ve CT (EKF) Kalman filtreleri, IMM
  src/iliskilendirme.py    Mahalanobis kapılama + optimal atama
  src/fuzyon.py            füzyon merkezi (senkronizasyon, bias, güven, iz yönetimi)
  src/degerlendirme.py     RMSE, GOSPA, kaçırma, yanlış iz, ID switch, etiket doğruluğu
  src/tutarlilik.py        filtre tutarlılığı (NEES, ANEES ve %95 kabul bandı)
  src/gorsel.py            GIF animasyon, karşılaştırma ve özet figürleri
  tests/                   pytest birim testleri ve füzyon hattının regresyon testleri
  araclar/                 3D sahneden README GIF'lerini üreten araç (sahne3d_gif.py + cdp_kareler.mjs)
  .github/workflows/       her push'ta testleri çalıştıran GitHub Actions iş akışı
  results/                 üretilen çıktılar ve arayüz ekran görüntüleri
  docs/                    gerçek veri seti araştırması, veri ihtiyaç tablosu, rapor eklentileri
  veri/                    indirilecek gerçek veri setleri (sadece README git'te; bkz. veri/README.md)
```

## Varsayımlar ve tasarım kararları

- Sensörler doğrudan kartezyen (x, y) konum ölçer. Gürültü mesafeyle doğrusal
  artar.
- Konum bildirimi mesajı birliğin kimliğini taşır. Füzyon bunu dost/diğer
  etiketi için ve farklı kimlikli ölçümün yanlış ize atanmasını engellemek
  için kullanır.
- Füzyon 2 s geriden çalışır (sabit gecikme penceresi). Durum resmi ve
  değerlendirme bu hizalanmış zamana göredir.
- Sis 60. saniyeden itibaren, karıştırma 80-220 s, sensör kaybı radar
  100-170 s, kamera 150-230 s, konum bildirimi 200-260 s aralığında etkindir.
- Karıştırıcı bir gürültü karıştırıcısıdır (aldatıcı değil). Gerçek radarlar
  karıştırıcı yönündeki gürültü şeridini çoğu zaman uyarlamalı eşikle (CFAR)
  bastırır; burada şeridin bir kısmının sahte tespite dönüştüğü varsayılır.
- Kamera ve karıştırma modellerinin sayısal değerleri (kamera çözünürlüğü ve
  görüş açısı, hedef kritik boyutları, JNR, hüzme genişliği, SNR) varsayımdır
  ve [`src/saha.py`](src/saha.py) ile [`src/sensorler.py`](src/sensorler.py)
  dosyalarının başında tanımlıdır. Karıştırma değerleri, yan loblardaki etki
  önceki basit modele (gürültü ×4) yakın kalacak şekilde seçildi.

## Ayar parametreleri

Aşağıdaki değerler elle, geliştirme sırasında seed=42'ye bakılarak seçildi
(bağımsız seed kümesiyle doğrulaması için bkz. [Bağımsız doğrulama](#bağımsız-doğrulama)).
Hepsi [`src/fuzyon.py`](src/fuzyon.py) dosyasının başında tanımlıdır.

| Parametre | Değer | Görevi |
|---|---:|---|
| `ADIM` | 0.2 s | Füzyonun ortak zaman adımı |
| `FUZYON_GECIKMESI` | 2 s | Gecikmeli ölçümleri beklemek için sabit pencere (`src/sensorler.py`) |
| `ONAY_VURUS` | 3 | Aday izin onaylanması için güven ağırlıklı vuruş sayısı |
| `ADAY_OMUR` / `ONAYLI_OMUR` | 2.5 s / 6 s | Güncellenmeyen izin silinme süresi |
| `KAPI_ESIGI` | 13.8 | χ²(2) %99.9 kapılama eşiği (`src/iliskilendirme.py`) |
| `GENIS_KAPI` | 100 | Onaylı izin yakınında yeni iz başlatmayı bastırma ve NIS ölçümü eşiği |
| `NIS_TOLERANS` | 4 | Sensör güveninin düşmeye başladığı NIS ortalaması (tutarlı sensörde ~2) |
| `BIAS_ORNEK` | 60 | Bias kestiriminin devreye girmesi için gereken artık sayısı |
| `OLGUN_IZ_VURUS` | 10 | Bias örneği alınacak izin en az vuruş sayısı |
| `KALIBRASYON_SIGMA` | 60 m | Bias öğrenilene kadar konum bildirimi ölçümlerinin kapı belirsizliği |
| `BIRLESTIRME_MESAFE` / `BIRLESTIRME_HIZ` | 50 m / 8 m/s | Bu konum ve hız farkının altındaki iki onaylı iz birleştirilir |
| `NIS_EMA_KATSAYI` | 0.05 | Sensör güveni için NIS hareketli ortalamasında yeni ölçümün ağırlığı |
| `DESTEK_PENCERESI` / `SKOR_SONUM` | 3 s / 5 s | Sensörün izi "destekliyor" sayıldığı süre / iz güven skorundaki sönüm süresi |
| CV ivme gürültüsü σ | 1 m/s² | Sabit hız modelinin süreç gürültüsü (`src/kalman.py`) |
| CT ivme gürültüsü σ | 0.5 m/s² | Koordineli dönüş modelinin süreç gürültüsü |
| `OMEGA_SIGMA` | 0.05 rad/s | Yeni izde ve CV'den CT'ye karışımda dönüş hızı belirsizliği |
| `OMEGA_GURULTU` | 0.01 rad/s/√s | Dönüş hızının süreç gürültüsü |
| `VARSAYILAN_TPM` | CV→CT %1/s, CT→CV %10/s | 1 saniyelik model geçiş olasılıkları; dt'ye göre ölçeklenir |

IMM parametreleri seed 42-47 üzerinde, aynı ölçümlerle çalışan CV filtresiyle
karşılaştırılarak seçildi. Bu ayarlamada kullanılmayan 100-129 seed'leriyle
yapılan doğrulama için bkz. [Bağımsız doğrulama](#bağımsız-doğrulama).

İlişkilendirme maliyetine Mahalanobis uzaklığına ek olarak `log|S|` terimi
eklenir. Bu terim, belirsizliği çok büyük olan (ör. yeni başlamış) izlerin
kapıya giren bütün ölçümleri kapmasını önler.

## Sınırlamalar

Bu proje bir yöntem demosudur; sonuçlar aşağıdaki sınırlar içinde
okunmalıdır:

- **Sadece simülasyon:** Gerçek sensör verisi kullanılmaz. Sensör modelleri
  basitleştirilmiştir. Kamera tespiti (Johnson) ve karıştırma (radar denklemi)
  literatürdeki modellere dayanır, ama sayısal parametreleri gerçek bir sistemden
  ölçülmemiştir. Gerçek veriyle sınama planı:
  [`docs/veri_seti_arastirmasi.md`](docs/veri_seti_arastirmasi.md).
- **Kamera görüş açısı:** Kamera modeli 10° görüş açılı bir kameranın
  çözünürlüğünü kullanır, ama kameranın 3.5 km içindeki her yönü aynı anda
  gördüğü varsayılır (döner başlık ya da çoklu kamera).
- **Sabit geometri:** Beş hedefin rotası ve sensörlerin yeri her koşuda aynıdır.
  Koşular arasında sadece gürültü, tespitler, yanlış alarmlar ve gecikmeler
  değişir. Sonuçların farklı saha düzenlerine genellenebilirliği test edilmedi.
- **2 boyut, kartezyen ölçüm:** Yükseklik yoktur. Radar gerçekte menzil-açı
  ölçer; burada doğrudan (x, y) ölçtüğü varsayılır.
- **Hareket modelleri:** IMM, sabit hız ve sabit dönüş hızlı manevraları
  kapsar. Ani hızlanma ve frenleme için ayrı bir model (ör. sabit ivme, CA)
  yoktur; bunlar CV modelinin süreç gürültüsüyle karşılanır. Yumuşak dönüşler
  (saniyede 1.5-2°) CV'nin süreç gürültüsü içinde kaldığı için IMM'nin kazancı
  asıl olarak İHA-1'in sert kırılmasından gelir.
- **Gecikmeli çıktı:** Durum resmi 2 s geriden gelir. Çalışma süresi gerçek
  zamanın çok altındadır, ama sistem gerçek bir veri akışı üzerinde denenmedi.
- **Elle ayarlanmış parametreler:** Yukarıdaki parametreler sistematik bir
  optimizasyonla değil, deneme yanılmayla seçildi.
- **Uzun kesintide kimlik kaybı:** İki sensörün aynı anda düştüğü durumda izler
  silinir ve sensörler geri geldiğinde yeni ID ile başlar (bkz. sensör kaybı
  sonuçları).

## Gelecek çalışmalar

- IMM'ye sabit ivme (CA) modelinin eklenmesi ve geçiş olasılıklarının
  hedef türüne göre (ör. araç, İHA) ayrı ayarlanması.
- Kutupsal (menzil-açı) radar ölçüm modeli ve EKF/UKF.
- Aldatıcı karıştırma: İHA üzerindeki bir karıştırıcının radarın ölçtüğü
  menzili hedeften yavaş yavaş uzaklaştırması (RGPO). Kamera hedefi doğru yerde
  gördüğü için radar ile kamera çelişir; çelişki çözümü için zor bir test.
- Gecikmeli ölçümleri pencere beklemeden işlemek için sırası bozuk ölçüm
  (OOSM) güncellemesi ile gerçek zamanlı çıktı.
- Uzun sensör kesintilerinden sonra kimlik korumak için iz yeniden bağlama
  (track re-identification).
- Yoğun yanlış alarm ortamı için JPDA / MHT ilişkilendirme.
- Rastgele sonlu küme (RFS) tabanlı çok hedefli filtreler (PHD, PMBM) [7] ile
  iz başlatma ve silmenin olasılıksal olarak modellenmesi.
- Sensör konumlarındaki ve zaman damgalarındaki hataların da kestirildiği tam
  sensör kaydı (registration).
- Senaryo geometrisinin (rotalar, sensör yerleşimi) de rastgele örneklendiği
  daha geniş bir Monte Carlo çalışması.

## Kaynakça

1. Y. Bar-Shalom, P. K. Willett, X. Tian, *Tracking and Data Fusion: A Handbook
   of Algorithms*, YBS Publishing, 2011.
2. S. Särkkä, L. Svensson, *Bayesian Filtering and Smoothing*, 2. baskı,
   Cambridge University Press, 2023.
3. D. F. Crouse, "On Implementing 2D Rectangular Assignment Algorithms,"
   *IEEE Transactions on Aerospace and Electronic Systems*, 52(4), 1679-1696,
   2016.
4. P. Virtanen ve diğ., "SciPy 1.0: Fundamental Algorithms for Scientific
   Computing in Python," *Nature Methods*, 17(3), 261-272, 2020.
5. B. Khaleghi, A. Khamis, F. O. Karray, S. N. Razavi, "Multisensor Data
   Fusion: A Review of the State-of-the-Art," *Information Fusion*, 14(1),
   28-44, 2013. DOI: 10.1016/j.inffus.2011.08.001
6. Y. Huang, Y. Zhang, Z. Wu, N. Li, J. Chambers, "A Novel Adaptive Kalman
   Filter With Inaccurate Process and Measurement Noise Covariance Matrices,"
   *IEEE Transactions on Automatic Control*, 63(2), 594-601, 2018.
   DOI: 10.1109/TAC.2017.2730480
7. R. P. S. Mahler, *Advances in Statistical Multisource-Multitarget Information
   Fusion*, Artech House, Boston, 2014.
8. A. S. Rahmathullah, Á. F. García-Fernández, L. Svensson, "Generalized
   Optimal Sub-Pattern Assignment Metric," *20th International Conference on
   Information Fusion (FUSION)*, Xi'an, Çin, 182-189, 2017.
   DOI: 10.23919/ICIF.2017.8009645
9. H. A. P. Blom, Y. Bar-Shalom, "The Interacting Multiple Model Algorithm for
   Systems with Markovian Switching Coefficients," *IEEE Transactions on
   Automatic Control*, 33(8), 780-783, 1988. DOI: 10.1109/9.1299
10. M. Moussaïd, N. Perozo, S. Garnier, D. Helbing, G. Theraulaz, "The Walking
    Behaviour of Pedestrian Social Groups and Its Impact on Crowd Dynamics,"
    *PLoS ONE*, 5(4), e10047, 2010. DOI: 10.1371/journal.pone.0010047
11. J. Johnson, "Analysis of Image Forming Systems," *Image Intensifier
    Symposium*, U.S. Army Engineer Research and Development Laboratories,
    Fort Belvoir, 1958. (NATO STANAG 4347 bu yönteme dayanır.)
12. Naval Air Warfare Center Weapons Division, *Electronic Warfare and Radar
    Systems Engineering Handbook*, NAWCWD TP 8347, 1999 (2013 güncellemesi).
13. D. O. North, "An Analysis of the Factors Which Determine Signal/Noise
    Discrimination in Pulsed-Carrier Systems," *Proceedings of the IEEE*,
    51(7), 1016-1027, 1963 (1943 RCA raporunun yeniden basımı).

## Lisans

Bu proje [MIT Lisansı](LICENSE) ile lisanslanmıştır. `web/vendor/` klasöründeki
three.js kendi MIT lisansıyla dağıtılır ([LICENSE-three.txt](web/vendor/LICENSE-three.txt)).
