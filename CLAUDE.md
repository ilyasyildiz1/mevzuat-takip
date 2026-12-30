# Sağlık Mevzuatı Takip ve Bildirim Uygulaması

Bu dosya, claude.ai'de 29.12.2026'da yapılan konuşmanın devir notudur. Kullanıcıyla Türkçe konuş.

## Amaç

Sağlık sektörünü ve özel hastaneleri ilgilendiren mevzuat değişikliklerini izlemek; ilgili bir değişiklik çıkınca telefona "şu yönetmelik değişti, şuydu, şu oldu" biçiminde bildirim göndermek ve ayrıntısını okunabilir bir sayfada sunmak.

Kullanıcı: İlyas. Mac ve iPhone kullanıyor.

## Karar verilenler (29.12.2026)

- Şimdilik yalnızca İlyas kullanacak, ileride paylaşım olabilir. Telefon iPhone.
- Önce ücretsiz sürüm: yapay zekâ özeti yok. Bildirim ntfy ile.
- Kaynaklar: Resmî Gazete, Mevzuat Bilgi Sistemi, Sağlık Bakanlığı.
- Uygulamaya kalite yıllık planı da eklenecek, bölüm bölüm. İlki Tatbikatlar: merkez plandan ay seçimi, yapılanı onaylama ekranı, planlama ekranı. 2026 planı işlendi (`docs/plan.html`, `docs/plan.js`). 2027 planı yayımlanınca İlyas verecek; o zamana kadar 2027, 2026 aylarından üretilmiş taslaktır.
- Tasarım: açık mod Ajanda (varsayılan), gece modu Gece paneli: lacivert, kartlı, durum renkli kenarlar (`docs/ortak.css`); geçiş düğmeyle (`docs/tema.js`).
- Mevzuat değişikliği madde madde, düz cümleyle anlatılır: önceden ne diyordu, şimdi ne diyor (`aciklama.py`). Tanınmayan değişiklik atlanmaz, resmî cümlesi gösterilir.
- Yıllık plan hastane içi belgedir; herkese açık depoya konmaz.

Kurulum ve güncel yapı README.md içindedir. Aşağıdaki mimari notları ilk taslaktır; kodla çelişirse kod geçerlidir.

## Bildirim ve ayrıntı sayfası

Bildirim: tek başlık ve bir iki cümle. Örnek:

> Sağlık turizmi yönetmeliği değişti. Akreditasyon için son tarih 31.12.2026'dan 1.7.2028'e uzatıldı.

Ayrıntı sayfası:

1. Mevzuatın adı, Resmî Gazete tarihi ve sayısı
2. Türü: yeni, değişiklik veya yürürlükten kaldırma
3. Eski hâl / yeni hâl karşılaştırması, madde numarasıyla
4. Yürürlük tarihi ve geçiş hükümleri
5. Özel hastanenin yapması gerekenler ve son tarihler
6. Resmî Gazete bağlantısı

## Takip konuları (öneri, İlyas onaylamadı)

Özel hastaneler, sağlık hizmetlerinin denetimi, SKS / SAS / TÜSKA akreditasyonu, sağlık turizmi, hasta hakları, tanıtım ve bilgilendirme, ruhsat ve personel, iş sağlığı ve güvenliği, tıbbi atık, kişisel sağlık verileri, SUT.

## Kaynak hakkında bilinenler

- Resmî Gazete madde sayfası: `https://www.resmigazete.gov.tr/eskiler/YYYY/MM/YYYYMMDD-N.htm`
- Ek dosyası örneği: `https://www.resmigazete.gov.tr/eskiler/2026/12/20261229-2-1.pdf`. Görülen ek taranmış görüntüye benziyordu, OCR gerekebilir.
- Claude'un web okuma aracı 29.12.2026'da siteye erişemedi (robots.txt okunamadı). Aynı sayfalar kullanıcının bilgisayarındaki tarayıcıda açıldı.
- GitHub Actions'tan erişim çalışıyor (aşağıya bakın). İleride engellenirse aşmaya çalışma; İlyas'a seçenekleri sun.

## Başlangıç mimarisi (öneri, kesin karar değil)

1. GitHub Actions her sabah zamanlanmış olarak çalışır.
2. Günün Resmî Gazete içindekiler listesi alınır, anahtar kelimelerle süzülür.
3. İlgili metin Claude API ile özetlenir ve önceki metinle karşılaştırılır.
4. Sonuç depoya kaydedilir ve basit bir web sayfasında gösterilir.
5. Telefona bildirim gider. Seçenekler: ntfy, Telegram botu, PWA web push.

Önce 2. ve 5. adımı yapay zekâsız çalıştır, özetlemeyi sonra ekle.

## Kurallar

- Özet yalnızca alınan resmî metne dayanır. Metin alınamadıysa bunu yaz, tahmin etme.
- Önceki metin bulunamadıysa "eski hâl bulunamadı" de, eski hükmü uydurma.
- "Bugün değişiklik yok" ile "bugün kontrol edilemedi" ayrı durumlardır. Hata olursa ayrıca bildir.
- Aynı değişiklik için ikinci kez bildirim gönderme.
- API anahtarları GitHub Secrets içinde durur; koda veya depoya yazılmaz.
- Depoya hasta, personel veya hastane içi belge konmaz.
- Uygulama resmî mevzuat takibinin yerine geçmez; sayfada bu not görünür.

## Test verisi: 29.12.2026, sayı 33475

| Sayfa | Beklenen sonuç |
|---|---|
| `20261229-2.htm` | YENİ: Sağlık Hizmetlerinin Denetimine İlişkin Usul ve Esaslar Hakkında Yönetmelik. 17.11.2023/32372 sayılı Özel Sağlık Tesislerinin Denetimi Hakkında Yönetmelik'i kaldırır (m.40). Yürürlük 1.1.2027 (m.41). |
| `20261229-3.htm` | DEĞİŞİKLİK: Uluslararası Sağlık Turizmi ve Turistin Sağlığı Hakkında Yönetmelik. Geçici m.1/3'teki 31/12/2026 tarihi 1/7/2028 oldu (m.10). KEP yükümlülüğü için mevcut yetki belgelilere 1/7/2027'ye kadar süre. Yürürlük yayım tarihi. |

Eski denetim yönetmeliği: `https://www.resmigazete.gov.tr/eskiler/2023/11/20231117-6.htm`

Aynı sayıdaki icra satışları yönetmeliği ve arabuluculuk tarifesi ilgisizdir, bildirim üretmemelidir.

## Doğrulananlar

29.12.2026'daki ilk çalıştırmada üç kaynak da GitHub Actions'tan okundu (yaklaşık 9 dakika sürdü) ve 10 yönetmeliğin başlangıç metni `metinler/` içine alındı. Sıradaki: Pages ve `NTFY_KONU` ayarı, sonra deneme bildirimi.
