# Mevzuat Takip

Günde üç kez üç kaynağı kontrol eder, sağlıkla ilgili değişiklikleri telefona bildirir ve bir sayfada listeler.

| Kaynak | Ne izlenir |
|---|---|
| Resmî Gazete | Günlük ve mükerrer sayıların tamamı, konu süzgecinden geçirilerek |
| Mevzuat Bilgi Sistemi | `izlenenler.json` içindeki 10 yönetmeliğin güncel metni; değişince madde madde eski/yeni karşılaştırması |
| Sağlık Bakanlığı (SHGM) | Genelge, yönerge, usul ve esas, rehber ve duyuru listelerine yeni eklenenler |

Son iki kaynağın ilk çalışması sessizdir: yalnızca başlangıç kaydı alınır.

## Kurulum

1. **Telefon:** App Store'dan **ntfy** uygulamasını kurun. "+" ile, tahmin edilemeyecek bir konu adı ekleyin (örnek biçim: `mevzuat-` ve ardından rastgele 12 harf/rakam). Konu adını bilen herkes bildirimleri okuyabilir.
2. **GitHub:** Depoda Settings > Secrets and variables > Actions > New repository secret. Ad: `NTFY_KONU`, değer: konu adınız.
3. **Sayfa:** Settings > Pages > Deploy from a branch > `main` ve `/docs`.
4. **Deneme:** Actions > Mevzuat kontrolü > Run workflow. "Yalnızca deneme bildirimi gönder" kutusunu işaretleyin. Sonra kutusuz bir kez daha çalıştırın.
5. **Ana ekran:** Sayfayı Safari'de açın, Paylaş > Ana Ekrana Ekle.

6. **Yıllık plan:** `kalite-plani.json` dosyasını iPhone'a alın (Dosyalar uygulaması). Ana ekrandaki uygulamayı açın, Yıllık plan > Plan dosyasını seç. Safari sekmesinde değil, ana ekrandaki uygulamada yükleyin; ikisinin kayıtları ayrıdır.

## Yıllık plan

Plan ve onaylar yalnızca telefonda durur, bu depoda yer almaz ve cihazlar arasında eşitlenmez. Ayda bir yedek alın. Yeni yılın planı yüklenince eski onaylar korunur.

Uygulamanın okuduğu plan dosyası PDF'ten ayrıca üretilir ve bu depoda bulunmaz. Yeni yılın dosyasında `id` alanları değişmemelidir, onaylar bunlara bağlıdır.

## Ayar

Resmî Gazete konuları `konular.json`, izlenen yönetmelikler ve Bakanlık sayfaları `izlenenler.json` dosyasındadır.

## Sınırlar

- Tam eski/yeni karşılaştırması yalnızca `izlenenler.json` içindeki yönetmeliklerde ve ilk çalışmadan sonraki değişikliklerde çıkar. Diğerlerinde yalnızca "… ibaresi … şeklinde değiştirilmiştir" kalıbı yakalanır.
- Bakanlık listelerinde yayım tarihi değil, ilk görüldüğü gün yazılır. Var olan bir belgenin içi değişirse fark edilmez.
- PDF olarak yayımlanan metinlerde yalnızca başlık ve bağlantı verilir.
- Zamanlanmış çalışmalar GitHub'da gecikebilir.

## Geliştirme

`python3 -m unittest discover -s testler`
