# KOVAN | LLM Destekli Otonom Honeypot ve Karşı İstihbarat Ajanı

**BİL409 · Bilgisayar ve Ağ Güvenliği**  
Mehmet Demir · Elif Onat · Berke Karaman

Bir bağlantı kaydı, bir kullanıcının sunucuya ne zaman bağlandığını gösterir. Peki kullanıcı arşivdeki maaş dosyasının yalnızca adını mı gördü, yoksa içeriğini de okudu mu?

KOVAN, bu iki davranışı ayırt etmek için geliştirdiğimiz yerel bir **tuzak sistemdir (honeypot)**. Kullanıcı sanal bir dosya sisteminde gezinirken KOVAN her işlemi kaydeder, oturumun risk puanını günceller ve kritik eşiğe ulaşıldığında uyarı verir. Wireshark ile dosya içeriğinin istemciye gönderildiğini kontrol edebilir, Ollama ile oturum hakkında Türkçe bir güvenlik yorumu alabilirsiniz.

![KOVAN yönetim panelinde kritik uyarı, 100 puanlık risk grafiği ve yerel bağlantı bilgisi](docs/kovan-panel.png)

*Altı komutluk TCP deneyinin sonunda KOVAN, yem dosyasının okunduğunu bildirir.*

> KOVAN eğitim amaçlıdır. Terminal yalnızca desteklenen komutları sanal dosyalar üzerinde işler. Bilgisayarın işletim sisteminde komut çalıştırmaz. Deneydeki tüm maaş kayıtları yapaydır.

## Windows’ta hızlı başlangıç

1. Python 3.12 (64 bit) kurun. Repoyu GitHub Desktop ile klonlayın veya ZIP olarak indirip bir klasöre çıkarın.
2. Proje klasöründeki `Baslat.bat` dosyasına çift tıklayın. İlk açılışta betik sanal ortamı oluşturur ve bağımlılıkları yükler. İnternet bağlantısı gerekebilir.
3. En az 10 karakterli bir yönetici parolası belirleyin. Parolayı yazarken karakterler ekranda görünmez.
4. Konsol penceresini açık tutun ve [yönetim paneline](http://127.0.0.1:8765) aynı parolayla giriş yapın.
5. **Yem dosya** senaryosunu seçip **Senaryoyu çalıştır** düğmesine basın. Olay günlüğünü ve risk grafiğini izleyin.

Temel deneyi Ollama, Wireshark veya sanal makine kurmadan çalıştırabilirsiniz. Sunucuyu durdurmak için konsolda `Ctrl+C` tuşlarına basın.

## Örnek oturum ve risk puanı

Sunucu açıkken `Trafik.bat` dosyasını çalıştırın. Panelde yeni **TCP** oturumunu seçin. Aşağıdaki tablo işlemleri gerçekleşme sırasıyla gösterir. Panelde ise en yeni olay en üsttedir.

| Adım | Komut | Gözlem | Katkı | Oturum riski |
| ---: | --- | --- | ---: | ---: |
| 1 | `whoami` | Kullanıcı, oturum açtığı hesabın adını öğrendi. | +10 | 10 |
| 2 | `ls` | Ana klasördeki arşivi gördü. | +10 | 20 |
| 3 | `cd arsiv` | Yem dosyasının bulunduğu arşive girdi. | +15 | 35 |
| 4 | `pwd` | Bulunduğu klasörün yolunu kontrol etti. | +5 | 40 |
| 5 | `ls` | Arşivde `maas.csv` dosyasının adını gördü. | +10 | 50 |
| 6 | `cat maas.csv` | Yem dosyasının içeriğini okudu. | +50 | **100** |

**Katkı**, tek bir işlemin eklediği puandır. **Oturum riski**, o ana kadar biriken toplamdır ve en fazla 100 olarak gösterilir. Beşinci adımda kullanıcı dosyanın adını görür. Altıncı adımda içeriği okuyunca risk 50’den 100’e çıkar ve kritik uyarı oluşur.

| Düşük | Orta | Yüksek | Kritik |
| --- | --- | --- | --- |
| 0–29 | 30–49 | 50–89 | 90–100 |

Bu ağırlıkları ders deneyi için belirledik. Puan, hangi oturumun önce incelenmesi gerektiğini gösterir. Saldırı olasılığını yüzde olarak ifade etmez.

Web senaryosunda ayrıca `cat not.txt` çalıştığı için yedi olay görünür. Bu işlem puan eklemez. TCP deneyinde bağlantıyı kapatan `exit` komutu ise olay olarak sayılmaz.

![Olay günlüğünde arşive girişin 15 ve maaş dosyasını okumanın 50 puan eklediği görülüyor](docs/olay-gunlugu.png)

<details>
<summary>Aynı altı komutu sanal terminalde görüntüle</summary>

![Sanal terminalde arşive giriş, dosya listesi ve iki yapay maaş kaydı](docs/sanal-terminal.png)

</details>

## Wireshark ile ağ kaydını doğrulama

1. Wireshark’ta **Adapter for loopback traffic capture** veya **Npcap Loopback Adapter** arayüzünü seçin.
2. Yakalama filtresine `tcp port 9022` yazın. Böylece yönetim paneli ve Ollama trafiği kayda girmez.
3. Yakalamayı başlatın, `Trafik.bat` dosyasını çalıştırın ve oturum bitince yakalamayı durdurun.
4. Görüntüleme filtresine `tcp.port == 9022` yazın. Bir pakete sağ tıklayıp **Follow → TCP Stream** seçeneğini açın.
5. Kaydı PCAPNG olarak kaydedin. KOVAN’da aynı TCP oturumunu seçin. **Wireshark → Dosya seç → Kaydı incele** adımlarıyla paketleri olay günlüğüyle karşılaştırın.

TCP akışında dosya isteği ve KOVAN’ın yanıtı şöyle görünür.

```text
$ cat maas.csv
id,tutar
TEST-01,1200
TEST-02,950
```

Bu yanıt, iki test kaydının istemciye gönderildiğini gösterir. Tek başına gerçek bir veri sızıntısını kanıtlamaz. İstemci ve sunucu aynı bilgisayarda çalıştığı için panel `127.0.0.1` adresini **Yerel bilgisayar** olarak gösterir.

## Ollama ile yerel dil modeli

Ollama’yı açın. Servis çalışmıyorsa ayrı bir PowerShell penceresinde `ollama serve` komutunu çalıştırın. İkinci bir pencerede kurulu modelleri kontrol edin.

```powershell
ollama list
# Model kurulu değilse indirin
ollama pull qwen2.5:3b
```

Panelde **Modelleri tara** düğmesine basıp yerel modeli seçin. Bir oturumu açın ve **Ollama ile yorumla** düğmesine basın.

- **KOVAN** klasörleri, dosya erişimlerini, risk puanını ve uyarıları yönetir.
- **Dil modeli** oturum bulgularını Türkçe yorumlar ve sanal `not.txt` dosyası için kısa bir duyuru üretebilir.
- **Statik ve LLM karşılaştırması** bölümünde hazır yanıtlarla model yanıtlarının süresini ve tutarlılığını karşılaştırabilirsiniz.

Model hata yapabilir. Yorum ile kayıtlar çelişirse olay günlüğünü ve ağ kaydını esas alın.

## Bilgi güvenliği ilkeleri

| İlke | KOVAN’da nasıl uygulanır? |
| --- | --- |
| Gizlilik | KOVAN, olay içeriklerini AES-GCM ile şifreleyerek SQLite’a kaydeder. Yönetici parolası anahtar kasasını açar. |
| Bütünlük | Birbirine bağlı HMAC etiketleri kayıt değişikliklerini denetler. **Kayıt değişikliği** senaryosu, özgün kaydı koruyarak bir kopya üzerinde bu denetimi gösterir. |
| Erişilebilirlik | Ollama yanıt vermediğinde sanal terminal, olay kaydı ve puanlama çalışmaya devam eder. Duyuru için hazır yanıt kullanılır. |

### İmzalı raporu doğrulama

Panelden **İmzalı PDF** seçeneğiyle raporu indirin. PDF’yi aynı kurulumdaki `ImzaKontrol.bat` dosyasının üzerine sürükleyin. Uygulama yerel sertifikayı kullanarak imzayı ve imzanın dosyanın tamamını kapsadığını kontrol eder. Ağ analizi için indirilen JSON dosyası imzasızdır.

> **Güvenlik notu:** `private/` klasörünü, anahtarları, paket kayıtlarını ve dışa aktarılan raporları GitHub’a yüklemeyin. Deneyin TCP trafiği düz metindir. Hizmeti internete veya yerel ağa açmayın.

## Proje yapısı

| Dosya | Görevi |
| --- | --- |
| `app.py` | Yönetim paneli, oturum yönetimi ve yerel TCP sunucusu |
| `engine.py` | Sanal dosya sistemi, senaryolar ve risk kuralları |
| `local_ai.py` | Ollama bağlantısı ve davranış yorumu |
| `TCP_demo.py` | Altı adımlık yerel TCP deneyi |
| `network.py` | PCAP ve PCAPNG kayıtlarının analizi |
| `vault.py` | Anahtar kasası, şifreleme ve kayıt bütünlüğü |
| `report.py` ve `verify.py` | PDF oluşturma, imzalama ve doğrulama |
| `static/` | Yönetim paneli ve sanal terminal arayüzü |


<img width="1638" height="528" alt="kovan-panel" src="https://github.com/user-attachments/assets/aebbcef8-f376-42ed-8771-11014be64bba" />

<img width="1269" height="1049" alt="sanal-terminal" src="https://github.com/user-attachments/assets/03518366-dfec-4943-bfa2-4b576f67f66f" />

<img width="1596" height="584" alt="olay-gunlugu" src="https://github.com/user-attachments/assets/a4b026bd-4411-41f4-92d8-9cfb681f4915" />


