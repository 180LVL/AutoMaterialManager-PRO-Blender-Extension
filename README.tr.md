<div align="center">

# Auto Material Manager PRO

**Blender için eksiksiz bir materyal iş akışı ve 559 hazır prosedürel materyal.**

Kütüphane · Oluşturucu · Düzenleyici · İnceleyici · PBR Analizi · Akıllı Atama · Toplu İşlemler · Temizlik

[English](README.md) | **Türkçe**

![Blender](https://img.shields.io/badge/Blender-4.2%20%E2%86%92%205.1-orange?logo=blender&logoColor=white)
![Sürüm](https://img.shields.io/badge/s%C3%BCr%C3%BCm-2.3.0-blue)
![Presetler](https://img.shields.io/badge/preset-559-brightgreen)
![Lisans](https://img.shields.io/badge/lisans-GPL--3.0--or--later-lightgrey)
![Testler](https://img.shields.io/badge/test-937%20ba%C5%9Far%C4%B1l%C4%B1-success)

![3D görünümde Auto Material Manager PRO](docs/images/hero_sidebar.png)

</div>

---

## Genel bakış

Auto Material Manager PRO, materyallerle yaptığınız her şeyi tek bir panelde toplar. Projenizdeki
materyallere göz atın ve filtreleyin. **559 preset**'lik kütüphaneden hazır bir materyal ekleyin
ve canlı önizlemeyle ayarlayın. Materyali PBR kurallarına göre kontrol edin, aynı anda birçok
objeye atayın ve işiniz bitince dosyayı temizleyin.

Tamamen Blender'ın içinde çalışır. İnternet bağlantısı, hesap, harici servis ya da ek Python
paketi gerektirmez.

- **3D görünümde `F5` tuşu ile her yerden açılır.** Kısayol eklenti ayarlarından değiştirilebilir.
- Yan panelden de açılabilir: `N` tuşuna basıp **Material PRO** sekmesini seçin.

## Ekran görüntüleri

### `F5` tuşuna basın: yönetici penceresi

![F5 yönetici penceresi: preset kütüphanesi](docs/images/f5_manager_presets.png)

| Dashboard | Canlı önizlemeli Oluşturucu |
|---|---|
| ![Dashboard](docs/images/f5_manager_dashboard.png) | ![Oluşturucu](docs/images/f5_manager_creator.png) |

| Game Dev & Utility presetleri | 2.3 sürümündeki yeni presetler |
|---|---|
| ![Game Dev presetleri](docs/images/f5_manager_gamedev.png) | ![Preset vitrini](docs/images/preset_showcase.png) |

## Kurulum

1. **[Releases](../../releases/latest)** sayfasından `auto_material_manager_pro-2.3.0.zip` dosyasını indirin.
2. Blender'da **Edit → Preferences → Get Extensions** (veya **Add-ons**) bölümünü açın. Sağ üstteki
   **⌄** menüsünden **Install from Disk…** seçeneğini seçin.
3. ZIP dosyasını seçin. Eklenti kendiliğinden etkinleşir.
4. 3D görünümde **`F5`** tuşuna basın ya da `N` tuşuna basıp **Material PRO** sekmesini açın.

**Gereksinim:** Blender **4.2 LTS veya üstü**. 4.2, 4.3, 4.4, 4.5 LTS, 5.0 ve 5.1 sürümlerinde test edildi.

## Hazır presetler: 13 grupta 559 materyal

| Grup | Adet | Öne çıkanlar |
|---|---:|---|
| **Metaller** | 74 | Ölçülmüş F0 renkleriyle altın, krom, bakır ve diğerleri. Fırçalanmış, çizikli ve dövme metaller, Damascus, mavi çelik, ısıl renkli titanyum, pas, patina. Araba boyaları, gözyaşı sac, tırtıllı çelik, sıyrık endüstri ve askerî boya, Corten, oksitlenmiş bakır çatı. |
| **Plastik & Kauçuk** | 36 | ABS, PLA ve reçine 3D baskı, epoksi, polikarbonat, silikon, lateks, lastik, kabaralı kauçuk zemin, strafor, renkli vizör, karanlıkta parlayan plastik. |
| **Ahşap** | 44 | 20'den fazla ahşap türü, cilalı ve yanık ahşap, ağaç kabuğu. **Zemin kaplamaları:** meşe, ceviz, dişbudak, rustik çam, eski ahır tahtası, deck, parke, laminat, gemi güvertesi, sandık/palet. Kontrplak, OSB, MDF. |
| **Taş & Beton** | 56 | Mermer, granit, arduvaz, terrazzo, beton, asfalt. **Arazi:** yosunlu ve karlı kaya, orman zemini, toprak patika, çakıl, dere yatağı çakılı, çamur, kum tepeleri, katmanlı uçurum, lav taşı. **Duvarlar:** tuğla, taş blok, briket, kaldırım plakası, kiremit. |
| **Değerli Taşlar** | 46 | Elmas, yakut, safir, zümrüt, opal, labradorit, kaplan gözü, inciler ve daha fazlası; her biri gerçek kırılma indisiyle. |
| **Cam & Buz** | 27 | Şeffaf, buzlu, renkli, vitray, oluklu, çatlak, kirli ve ıslak cam. Far camı, cam tuğla, ayna, sabun köpüğü, buz. |
| **Sıvılar** | 29 | Su, okyanus, havuz, nehir ve bataklık suyu, süt, bal, kahve, şarap, bira, yağ, kan, mürekkep, toksik çamur, benzin. |
| **Kumaş & Deri** | 40 | Pamuk, denim, kadife, ipek, örgü yün, ekose, flanel, pötikare; orman, çöl, dijital ve kar kamuflajı. Deriler: eyer, timsah, süet, delikli araba koltuğu. Suni kürk. |
| **Organik & Yiyecek** | 46 | Ten tonları, zombi teni, sürüngen ve ejderha pulları, kemik, yosun, çimen, ekmek, çikolata, peynir, meyve kabukları, kor. |
| **Seramik & Boya** | 43 | Porselen, sırlar, terakota, metro, dama ve havuz karoları, duvar boyaları, toz boya, çekiç desenli boya, epoksi zemin, yol çizgisi, ikaz şeritleri. |
| **Işık & Bilim Kurgu** | 43 | 10 renkte neon, gerçek renk sıcaklıklarında LED'ler, lav ve magma, plazma, hologramlar, enerji kalkanları, bilim kurgu panelleri, Tron ızgaraları, portal enerjisi, ikaz lambaları. |
| **Stilize / NPR** | 60 | Cartoon ve anime cel shading (ten, saç, göz, kıyafet), film noir, çizgi roman halftone, karakalem tarama, mürekkep, pop art, blueprint, kil ve look-dev materyalleri. |
| **Game Dev & Utility** | 15 | 7 renkte gerçek ölçekli prototip ızgaraları (1 m ve 25 cm çizgiler), UV checker, vertex color, normal debug, görünmez collider, holdout, collision ve trigger hacimleri. |

👉 **559 presetin tam listesi [docs/PRESETS.md](docs/PRESETS.md) dosyasında.** Preset adları
eklentinin arayüzünde göründüğü gibi İngilizcedir.

### Presetler nasıl hazırlandı

- **%100 prosedürel.** Her preset Blender'ın kendi shader node'larıyla kurulur. İndirilecek ya da
  yeniden bağlanacak texture dosyası yoktur ve çoğu preset UV açılımı gerektirmez.
- **Fiziksel olarak doğru değerler.** Metal renkleri ölçülmüş yansıma (F0) verilerinden alınır.
  Cam, değerli taşlar ve sıvılar gerçek kırılma indislerini kullanır. Altın, bakır ve pirinç
  kenarlarda Blender'ın *Specular Tint* rengini kullanır.
- **Yüzey katmanı (Surface Finish).** Gerçek yüzeyler hiçbir zaman kusursuz değildir. PBR
  presetlerine hafif pürüzlülük dalgalanması, leke, mikro yüzey detayı ve renk değişimi eklenir;
  metal, plastik, ahşap, taş, cam, kumaş ve seramik için ayrı profiller vardır. Kaldırmak için
  "Surface Finish" çerçevesini silin.
- **Kutu yansıtma (box projection).** Tuğla, karo, parke ve gözyaşı sac desenleri zeminlerde ve
  duvarlarda uzamadan doğru oturur.
- **Katmanlı arazi.** Yosun, kar ve kum, doğada olduğu gibi yukarı bakan yüzeylere yerleşir.
- **EEVEE ve Cycles'ta çalışır.** İstisnalar *Bilinen sınırlamalar* bölümünde yazıyor.

## Özellikler

| Bölüm | Ne yapar |
|---|---|
| **Dashboard** | Kullanılan, kullanılmayan ve favori materyal sayıları, kütüphaneler, eksik texture'lar, linked materyaller ve asset'ler. Hızlı işlemler, son kullanılan materyaller ve seçili objenin materyal slotları. |
| **Library** | Liste veya sayfalı küçük resim görünümü. `cat:metal`, `tag:floor`, `type:glass`, `fav:yes`, `used:no` gibi filtrelerle arama; kaynağa, kategoriye veya shader türüne göre filtreleme ve sıralama. Diskteki materyal kütüphanelerini arka planda tarar, seçtiklerinizi append veya link eder. Kendi materyal koleksiyonlarınızı oluşturmanızı sağlar. |
| **Creator → Presets** | 13 grupta 559 preset ve arama. ⭐ butonu favorilere ekler. **Favorite Presets** ve **Recently Used** listeleri projeler arasında saklanır. Kalem butonu preseti Custom sekmesine yükler. |
| **Creator → Custom** | Her değişiklikte yeniden çizilen **canlı önizleme** ile kendi PBR materyalinizi oluşturun. Önizleme şekli (küre, küp, shader ball, kumaş, düzlem, sıvı) ve ışığı (stüdyo veya sahnenin World ayarı) değiştirilebilir. |
| **Creator → Textures** | **Bir klasördeki PBR texture setini içe aktarır.** Haritalar dosya adından tanınır (Poly Haven, ambientCG, Quixel ve çoğu paket): albedo, roughness/gloss, metallic, normal (OpenGL veya DirectX), height, AO, paketli ARM/ORM, opacity, emission. |
| **Creator → My Presets** | Kendi presetlerinizi kaydedin ve her projede kullanın. Çoğaltma, yeniden adlandırma, dışa ve içe aktarma. |
| **Editor** | Principled değerlerini doğrudan düzenleyin. **Compare** iki materyal arasındaki farkları gösterir. **Wear & Grime** kenar aşınması ve girintilerde kir ekler, sonra geri kaldırılabilir. **Variations** bir seed'den N adet renk ve pürüzlülük varyasyonu üretir. **Bake**, Unity, Unreal veya Godot için Base Color, Roughness, Metallic, Normal ve Emission PNG dosyalarına bake eder. |
| **Inspector** | Shader node ve texture inceleyici: dosya yolu, çözünürlük, renk uzayı, pack durumu, bağlı soket. Eksik texture'ları yeniden bağlar. |
| **PBR Analyzer** | Açıklamalı hata, uyarı ve bilgi raporu. Tek tıkla düzeltmeler onay ister ve Ctrl+Z ile geri alınabilir. |
| **Assignment** | Altı atama modu, seçili yüzeylere atama, seçili objelere kopyalama, slot aktarımı. Mevcut slotlar ve link modları korunur. |
| **Batch Tools** | Birçok materyali aynı anda atama, değiştirme, yeniden adlandırma, çoğaltma, kategorilere ayırma, pack etme veya analiz etme. Önce önizleme, sonra rapor gösterir. |
| **Cleanup** | Kullanılmayan, boş ve bozuk materyalleri, eksik texture'ları ve kopyaları bulur. Aynı içerikteki kopyaları birleştirir, `.001` adlarını düzeltir. Kullanımdaki materyaller asla silinmez. |
| **Settings** | Tüm tercihler, `F5` kısayolu, önbellek ve geçmiş. |

Kişisel ayarlar, kullanıcı presetleri ve genel favoriler eklenti klasörüne değil, Blender'ın
kullanıcı uzantı veri klasörüne kaydedilir. Settings bölümündeki **Open Data Folder** butonu bu
klasörü açar.

## Testler

Eklenti, gerçek Blender sürümlerinin içinde çalışan otomatik testlerle denetlenir:

| Test | Neyi kapsar |
|---|---|
| `tests/run_tests.py` | Arka planda 937 test. 559 presetin her biri kurulur ve node bağlantıları kontrol edilir. 78 operatörün hepsi çalıştırılır. Ayrıca canlı önizleme, texture seti içe aktarma, wear & grime, varyasyonlar, gerçek bir Cycles bake ve geri alma (undo) test edilir. |
| `tests/ui_full.py` | Blender'ı gerçek bir pencereyle açar. Her paneli ve sekmeyi çizer, gerçek `F5`, `Enter` ve `Esc` tuşlarına basar, diyalogları ve dosya pencerelerini kullanır. 193 kontrol. |
| `tests/zip_install_check.py` | Derlenen ZIP'i uzantı olarak kurar ve çalıştığını kontrol eder. |
| `tests/run_matrix.py` | Yukarıdakilerin hepsini birden çok Blender sürümünde çalıştırır ve `tests/TEST_REPORT.md` dosyasını yazar. |

Son sonuçlar ([tests/TEST_REPORT.md](tests/TEST_REPORT.md)):

| Blender | Arka plan | GUI (gerçek pencere) | ZIP kurulumu | Python hatası |
|---|---|---|---|---|
| 4.2 LTS | 937 / 937 | 193 / 193 | ✅ | 0 |
| 4.3 | 937 / 937 | 193 / 193 | ✅ | 0 |
| 4.4 | 937 / 937 | 193 / 193 | ✅ | 0 |
| 4.5 LTS | 937 / 937 | 193 / 193 | ✅ | 0 |
| 5.0 | 937 / 937 | 193 / 193 | ✅ | 0 |
| 5.1 | 937 / 937 | 193 / 193 | ✅ | 0 |

Testleri kendiniz çalıştırmak için önce `BLENDER_USER_RESOURCES` değişkenini boş bir klasöre
ayarlayın; böylece kendi Blender ayarlarınıza dokunulmaz:

```bash
blender -b --factory-startup --python tests/run_tests.py -- <repo klasörü> <çalışma klasörü>
```

## ZIP oluşturma

```bash
blender --factory-startup --command extension validate auto_material_manager_pro
blender --factory-startup --command extension build --source-dir auto_material_manager_pro --output-dir dist
```

## Bilinen sınırlamalar

- Toon, anime, noir, halftone ve tarama presetleri *Shader to RGB* kullanır; bu yalnızca **EEVEE**'de çalışır.
- Kenar aşınması Bevel node'unu kullandığı için yalnızca **Cycles**'ta görünür. Kir her iki motorda da çalışır.
- Desenler nesne koordinatlarını kullanır. Parke tahtaları objenin X ekseni boyunca uzanır;
  yönünü değiştirmek için objeyi döndürün. Prototip ızgarası gerçek metre ölçüsündedir, bu yüzden
  bir objeyi ölçekledikten sonra ölçeği uygulayın (`Ctrl+A → Scale`).
- *Vertex Color*, mesh'te renk verisi yoksa siyah görünür. *Holdout* ve *Invisible* zaten boş
  görünmek için tasarlanmıştır.
- Bake her zaman Cycles kullanır. Göreli çıktı klasörü (`//textures/`) için .blend dosyasının kaydedilmiş olması gerekir.

## Lisans

Tüm Blender eklentileri gibi [GPL-3.0-or-later](LICENSE).
