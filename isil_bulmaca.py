#!/usr/bin/env python3
"""
Işıl — Bağımsız Masaüstü Bulmaca Oyunu (Python / Tkinter)

Kurulum veya harici paket gerektirmez; standart Python 3 ile doğrudan çalışır:
    python isil_bulmaca.py
"""

from __future__ import annotations

import datetime
import json
import math
import queue
import sys
import threading
import tkinter as tk
from pathlib import Path
from typing import Callable, Optional

try:
    import winsound
except ImportError:
    winsound = None  # type: ignore[assignment]


# ---------------------------------------------------------------------------
# Tema: Gece Feneri
# ---------------------------------------------------------------------------
THEME = {
    "bg": "#111a33",
    "bg_top": "#1c2a52",
    "card": "#202c52",
    "card_hover": "#283766",
    "card_disabled": "#17203e",
    "edge": "#141d3a",
    "border": "#2f3d6b",
    "ink": "#f3f5ff",
    "ink_dark": "#18233f",
    "mut": "#a3b0da",
    "lit": "#ffc857",
    "lit_hi": "#ffe09a",
    "lit_edge": "#b9852a",
    "lit_glow": "#5a4b39",
    "teal": "#5fd9c2",
    "teal_hi": "#a2f0e0",
    "teal_edge": "#2f917f",
    "teal_glow": "#25585f",
    "bad": "#c2536b",
    "bad_edge": "#7f2d3f",
    "white": "#ffffff",
}

CAT_ACCENTS = [
    "#ffc857",  # Artı
    "#5fd9c2",  # Çapraz
    "#ff8fa3",  # Hat
    "#b9a1ff",  # Üç renk
    "#7cc4ff",  # Karma
    "#ffc857",  # Kelime
]

DIFF_LABELS = {
    1: ("Kolay", "#5fd9c2"),
    2: ("Orta", "#ffc857"),
    3: ("İleri", "#ff9f68"),
    4: ("Uzman", "#ff8fa3"),
}


# ---------------------------------------------------------------------------
# Oyun Verileri
# ---------------------------------------------------------------------------
NEED = 8
LEVELS_PER_CAT = 30
PUZZLES_PER_CHAPTER = 10
HINT_POINT_COST = 150

CATS = [
    ("Artı", "Dokunduğun kare ve 4 komşusu değişir", 2),
    ("Çapraz", "Kare ve çapraz komşuları değişir", 2),
    ("Hat", "Tüm satır ve sütun değişir", 2),
    ("Üç renk", "Artı şekli; sönük, sarı, yeşil sırayla döner", 3),
    ("Karma", "Her karenin işareti kendi etkisini gösterir", 2),
    ("Kelime", "8 konu, sonsuz bölüm; ipucunu oku, kelimeyi bul", 0),
]

QUESTS = [
    ("3 bölüm kazan", "w", 3, 2),
    ("7 yıldız topla", "s", 7, 3),
    ("İpucusuz ve geri almadan 2 bölüm kazan", "c", 2, 3),
]

TR_ALPHABET = set("ABCÇDEFGĞHIİJKLMNOÖPRSŞTUÜVYZ")
TURKISH_UPPER_MAP = str.maketrans("iıöüçşğ", "İIÖÜÇŞĞ")
TURKISH_LOWER_MAP = str.maketrans(
    "ABCÇDEFGĞHIİJKLMNOÖPRSŞTUÜVYZ", "abcçdefgğhıijklmnoöprsştuüvyz"
)


def tr_upper(text: str) -> str:
    return text.translate(TURKISH_UPPER_MAP).upper()


def tr_lower(text: str) -> str:
    return text.translate(TURKISH_LOWER_MAP).lower()


# Gömülü varsayılan 8 konuluk kelime havuzu (word_bank.json yoksa da tek dosya çalışır)
EMBEDDED_WORD_BANK_JSON = r"""{"version":2,"topics":[{"id":"matematik","name":"Matematik","icon":"π","accent":"#7cc4ff","desc":"Sayılar, geometri, analiz ve soyut yapılar","words":[{"w":"NOKTA","d":1,"c":"Boyutsuz kabul edilen en temel geometrik konum."},{"w":"DOĞRU","d":1,"c":"İki yönde de sonsuza uzanan, eğriliği olmayan geometrik çizgi."},{"w":"KESİR","d":1,"c":"Bir bütünün eş parçalarından kaçının alındığını pay ve payda ile gösterir."},{"w":"RAKAM","d":1,"c":"Sayıları yazmak için kullanılan sıfırdan dokuza kadarki işaretlerin her biri."},{"w":"ÜÇGEN","d":1,"c":"İç açılarının toplamı her zaman 180 derece olan en az kenarlı çokgen."},{"w":"DAİRE","d":1,"c":"Merkeze eşit uzaklıktaki noktaların sınırladığı içi dolu düzlemsel alan."},{"w":"ÇEVRE","d":1,"c":"Kapalı bir geometrik şeklin dış sınırlarının toplam uzunluğu."},{"w":"HACİM","d":1,"c":"Üç boyutlu bir cismin uzayda kapladığı yerin ölçüsü."},{"w":"TOPLAM","d":1,"c":"Birden fazla niceliğin bir araya getirilmesiyle elde edilen sonuç."},{"w":"ÇEMBER","d":1,"c":"Sabit bir merkeze aynı mesafede bulunan noktaların oluşturduğu kapalı eğri."},{"w":"ORANTI","d":1,"c":"İki veya daha fazla oranın birbirine eşit olduğunu gösteren bağıntı."},{"w":"EKSEN","d":2,"c":"Bir şeklin simetrisini ya da koordinat düzleminin yönünü belirleyen çizgi."},{"w":"YÜZDE","d":2,"c":"Bir büyüklüğün yüz eş parçaya göre ifade edilen payı."},{"w":"ÇARPIM","d":2,"c":"İki ya da daha çok sayının katlanarak birleştirilmesiyle bulunan değer."},{"w":"DÜZLEM","d":2,"c":"Eni ve boyu sınırsız, kalınlığı olmayan iki boyutlu yüzey."},{"w":"GRAFİK","d":2,"c":"Sayısal verilerin veya bağıntıların çizgilerle görsel olarak temsil edilmesi."},{"w":"ÇOKGEN","d":2,"c":"En az üç doğru parçasının uç uca eklenmesiyle oluşan kapalı şekil."},{"w":"BEŞGEN","d":2,"c":"İç açıları toplamı 540 derece olan kapalı geometrik figür."},{"w":"YARIÇAP","d":2,"c":"Bir çemberin merkezini üzerindeki herhangi bir noktaya bağlayan uzunluk."},{"w":"KÖŞEGEN","d":2,"c":"Bir çokgende ardışık olmayan iki köşeyi birleştiren doğru parçası."},{"w":"DENKLEM","d":2,"c":"İçinde bilinmeyen barındıran ve ancak belirli değerler için sağlanan eşitlik."},{"w":"KAREKÖK","d":2,"c":"Kendisiyle çarpıldığında verilen sayıyı üreten pozitif değer."},{"w":"TÜREV","d":3,"c":"Bir fonksiyonun anlık değişim hızını ve teğetinin eğimini veren işlem."},{"w":"ELİPS","d":3,"c":"İki odak noktasına uzaklıklarının toplamı sabit kalan noktaların oluşturduğu eğri."},{"w":"TEĞET","d":3,"c":"Bir eğriye yalnızca tek bir noktada dokunup kesmeden geçen doğru."},{"w":"VEKTÖR","d":3,"c":"Yalnızca büyüklüğüyle değil, doğrultusu ve yönüyle de tanımlanan nicelik."},{"w":"MATRİS","d":3,"c":"Sayıların satır ve sütunlar hâlinde düzenlendiği dikdörtgen tablo."},{"w":"TEOREM","d":3,"c":"Aksiyomlardan yola çıkılarak mantıksal kanıtla doğruluğu gösterilen önerme."},{"w":"PARABOL","d":3,"c":"İkinci dereceden bir fonksiyonun koordinat düzleminde çizdiği simetrik eğri."},{"w":"POLİNOM","d":3,"c":"Değişkenin doğal sayı kuvvetleri ve sabit katsayılarının toplamından oluşan ifade."},{"w":"İNTEGRAL","d":3,"c":"Bir eğrinin altında kalan alanı ve birikimli değişimi hesaplayan analiz işlemi."},{"w":"OLASILIK","d":3,"c":"Rastgele bir olayın gerçekleşme şansını sıfır ile bir arasında ölçen dal."},{"w":"FONKSİYON","d":3,"c":"Tanım kümesindeki her elemanı değer kümesinde tek bir elemana eşleyen kural."},{"w":"ASİMPTOT","d":4,"c":"Bir eğrinin sonsuza giderken giderek yaklaştığı ancak hiç kesmediği doğru."},{"w":"HİPERBOL","d":4,"c":"İki odağa olan uzaklıklarının farkı sabit kalan noktaların iki kollu eğrisi."},{"w":"LOGARİTMA","d":4,"c":"Belirli bir tabanın hangi kuvvete yükseltildiğinde verilen sayıyı üreteceğini bulur."},{"w":"HİPOTENÜS","d":4,"c":"Dik bir üçgende doksan derecelik açının tam karşısında yer alan en uzun kenar."},{"w":"KOORDİNAT","d":4,"c":"Bir noktanın uzaydaki yerini sıralı sayılarla kesin biçimde tarif eden değerler."},{"w":"EKSTREMUM","d":4,"c":"Bir fonksiyonun yerel en büyük ya da en küçük değerine ulaştığı kritik nokta."},{"w":"ARİTMETİK","d":4,"c":"Sayıların temel özelliklerini ve dört işlem kurallarını inceleyen klasik dal."},{"w":"EŞİTSİZLİK","d":4,"c":"İki ifadenin büyüklük ya da küçüklük bakımından karşılaştırıldığı bağıntı."},{"w":"PERMÜTASYON","d":4,"c":"Elemanların sıralamasının önemli olduğu farklı diziliş sayısını hesaplar."},{"w":"KOMBİNASYON","d":4,"c":"Sıralamaya bakılmaksızın bir kümeden yapılabilecek farklı seçimleri sayar."},{"w":"DETERMİNANT","d":4,"c":"Bir kare matrisin tersinin alınıp alınamayacağını belirleyen özel skaler değer."},{"w":"TRİGONOMETRİ","d":4,"c":"Üçgenlerin açıları ile kenar uzunlukları arasındaki sinüs ve kosinüs bağıntılarını inceler."}]},{"id":"biyoloji","name":"Biyoloji","icon":"◈","accent":"#5fd9c2","desc":"Canlılar, hücre yapısı, genetik ve doğa sistemleri","words":[{"w":"HÜCRE","d":1,"c":"Tüm canlı organizmaların yapısal ve işlevsel en küçük birimi."},{"w":"ORGAN","d":1,"c":"Belirli bir görevi yerine getirmek için bir araya gelen dokular topluluğu."},{"w":"DAMAR","d":1,"c":"Kanın vücut içinde dolaşmasını sağlayan boru şeklindeki yapılar."},{"w":"BEYİN","d":1,"c":"Düşünme, hafıza ve sinir sistemini yöneten kafatası içindeki merkez."},{"w":"KEMİK","d":1,"c":"Vücuda destek ve biçim veren kalsiyumca zengin sert doku."},{"w":"TOHUM","d":1,"c":"Uygun nem ve sıcaklık bulduğunda yeni bir bitkiyi filizlendiren yapı."},{"w":"ÇİÇEK","d":1,"c":"Bitkilerde tozlaşma ve üreme görevini üstlenen renkli organ."},{"w":"SİNİR","d":1,"c":"Uyarıları elektriksel sinyallerle vücut boyunca ileten lif demeti."},{"w":"GÖVDE","d":1,"c":"Bitkide su ve besini köklerden yapraklara taşıyan ana eksen."},{"w":"BÖBREK","d":1,"c":"Kanı süzerek zararlı atıkları idrar yoluyla uzaklaştıran çift organ."},{"w":"YAPRAK","d":1,"c":"Bitkilerde güneş ışığını yakalayıp besin üretiminin yoğunlaştığı yeşil bölüm."},{"w":"MİTOZ","d":2,"c":"Kromozom sayısını sabit tutarak vücut hücrelerinin çoğalmasını sağlayan bölünme."},{"w":"MAYOZ","d":2,"c":"Üreme hücrelerini oluştururken genetik çeşitlilik kazandıran bölünme türü."},{"w":"ENZİM","d":2,"c":"Canlı içindeki biyokimyasal tepkimeleri harcanmadan hızlandıran protein."},{"w":"VİRÜS","d":2,"c":"Kendi başına çoğalamayan, yalnızca canlı bir konak içinde aktifleşen mikroskopik etken."},{"w":"MANTAR","d":2,"c":"Klorofili olmadığı için kendi besinini üretemeyen, sporla çoğalan canlı grubu."},{"w":"HORMON","d":2,"c":"İç salgı bezlerinden kana karışarak hedef dokulara mesaj taşıyan kimyasal düzenleyici."},{"w":"BAKTERİ","d":2,"c":"Çekirdek zarı bulunmayan, dünyanın her ortamında yaşayabilen tek hücreli canlı."},{"w":"İSKELET","d":2,"c":"İç organları koruyan ve kaslarla birlikte hareketi sağlayan destek sistemi."},{"w":"SOLUNUM","d":2,"c":"Besinlerdeki kimyasal bağ enerjisini canlıların kullanabileceği hâle getiren süreç."},{"w":"DOLAŞIM","d":2,"c":"Oksijen ve besin maddelerinin kan aracılığıyla dokulara dağıtılma sistemi."},{"w":"SİNDİRİM","d":2,"c":"Büyük besin moleküllerinin kana geçebilecek küçük parçalara ayrılması."},{"w":"GENETİK","d":3,"c":"Kalıtsal özelliklerin kuşaktan kuşağa nasıl aktarıldığını inceleyen bilim dalı."},{"w":"RİBOZOM","d":3,"c":"Tüm canlı hücrelerde amino asitleri birleştirerek protein sentezleyen organel."},{"w":"ANTİKOR","d":3,"c":"Vücuda giren yabancı molekülleri tanıyıp etkisizleştiren savunma proteini."},{"w":"PROTEİN","d":3,"c":"Amino asit zincirlerinden oluşan, hücrenin yapı ve onarımında görevli büyük molekül."},{"w":"PİGMENT","d":3,"c":"Işığın belirli dalga boylarını soğurup dokulara renk kazandıran biyolojik madde."},{"w":"MUTASYON","d":3,"c":"Kalıtım materyalinin diziliminde kendiliğinden veya dış etkenle oluşan kalıcı değişim."},{"w":"KROMOZOM","d":3,"c":"DNA zincirinin özel proteinler etrafında sıkıca sarılmasıyla oluşan kalıtım paketi."},{"w":"ÇEKİRDEK","d":3,"c":"Ökaryot hücrelerde kalıtım bilgisini koruyan ve yönetimi sağlayan merkez yapı."},{"w":"KLOROFİL","d":3,"c":"Bitkilere yeşil rengini veren ve güneş ışığını soğuran temel molekül."},{"w":"EKOSİSTEM","d":3,"c":"Belirli bir alandaki canlı toplulukları ile cansız çevrenin oluşturduğu bütün."},{"w":"FOTOSENTEZ","d":3,"c":"Işık enerjisi yardımıyla karbondioksit ve sudan organik besin sentezleme olayı."},{"w":"BİYOSFER","d":4,"c":"Yeryüzünde canlı yaşamının sürdüğü kara, su ve hava katmanlarının tamamı."},{"w":"DİFÜZYON","d":4,"c":"Maddelerin enerji harcanmadan çok yoğun ortamdan az yoğun ortama yayılması."},{"w":"SİMBİYOZ","d":4,"c":"Farklı iki türün uzun süre yakın ve karşılıklı etkileşim içinde yaşaması."},{"w":"NÜKLEOTİT","d":4,"c":"Azotlu baz, beş karbonlu şeker ve fosfattan oluşan DNA yapı taşı."},{"w":"EPİDERMİS","d":4,"c":"Hem bitkilerin hem omurgalıların dış yüzeyini örten koruyucu üst doku tabakası."},{"w":"BAĞIŞIKLIK","d":4,"c":"Organizmanın hastalık etkenlerini tanıyıp onlara karşı direnç geliştirme yeteneği."},{"w":"MİTOKONDRİ","d":4,"c":"Oksijenli enerji üretiminin gerçekleştiği, çift zarlı hücre enerji santrali."},{"w":"SİTOPLAZMA","d":4,"c":"Hücre zarı ile çekirdek arasını dolduran, organellerin içinde yüzdüğü yarı akışkan ortam."},{"w":"KLOROPLAST","d":4,"c":"Bitki hücrelerinde ışık tepkimelerini yürüten ve kendi DNA'sına sahip organel."},{"w":"HEMOGLOBİN","d":4,"c":"Alyuvarlarda bulunan ve demir atomu sayesinde oksijen taşıyan solunum proteini."},{"w":"ADAPTASYON","d":4,"c":"Bir canlının yaşadığı çevre koşullarında hayatta kalma şansını artıran kalıtsal uyum."},{"w":"METABOLİZMA","d":4,"c":"Bir canlıda gerçekleşen tüm yapım ve yıkım tepkimelerinin bütünü."}]},{"id":"genel_kultur","name":"Genel Kültür","icon":"★","accent":"#ffc857","desc":"Sanat, edebiyat, felsefe, müzik ve dünya mirası","words":[{"w":"MÜZİK","d":1,"c":"Seslerin ritim ve armoni içinde düzenlenmesiyle oluşan evrensel sanat."},{"w":"RESİM","d":1,"c":"Çizgi ve boyalarla yüzey üzerinde görsel anlatım kurma sanatı."},{"w":"ROMAN","d":1,"c":"Geniş zaman ve karakter kadrosuyla kurgulanmış uzun anlatı türü."},{"w":"MASAL","d":1,"c":"Olağanüstü kahramanların yer aldığı, kuşaktan kuşağa aktarılan sözlü anlatı."},{"w":"SAHNE","d":1,"c":"Oyuncuların seyirci karşısında performans sergilediği yükseltilmiş alan."},{"w":"SERGİ","d":1,"c":"Sanat eserlerinin belirli bir düzenle izleyicilere sunulduğu etkinlik."},{"w":"MİRAS","d":1,"c":"Geçmiş kuşakların gelecek nesillere bıraktığı maddi veya kültürel değerler."},{"w":"KÜLTÜR","d":1,"c":"Bir toplumun tarih boyunca ürettiği inanç, sanat, gelenek ve bilgi birikimi."},{"w":"HEYKEL","d":1,"c":"Taş, ahşap veya metalin yontulup biçimlendirilmesiyle üretilen üç boyutlu eser."},{"w":"SİNEMA","d":1,"c":"Hareketli görüntü ve sesin birleşimiyle hikâye anlatan yedinci sanat."},{"w":"DESTAN","d":1,"c":"Toplumları derinden etkileyen büyük olayları kahramanlık ekseninde anlatan uzun eser."},{"w":"OPERA","d":2,"c":"Metninin tamamı ya da büyük bölümü şarkı ve orkestra eşliğinde sahnelenen oyun."},{"w":"BESTE","d":2,"c":"Bir müzisyenin notalarla özgün biçimde oluşturduğu müzik eseri."},{"w":"GURME","d":2,"c":"Yemek sanatının inceliklerinden anlayan, tat konusunda seçici uzman."},{"w":"KONSER","d":2,"c":"Müzisyenlerin bir topluluk önünde canlı performans sunduğu dinleti."},{"w":"MİMARİ","d":2,"c":"İşlev ile estetiği birleştirerek yapı ve mekân tasarlama sanatı."},{"w":"MOZAİK","d":2,"c":"Küçük renkli taş veya cam parçalarının yan yana dizilmesiyle yapılan süsleme."},{"w":"TİYATRO","d":2,"c":"İnsan yaşamını canlı oyunculukla izleyici önünde yeniden canlandıran sanat dalı."},{"w":"FELSEFE","d":2,"c":"Varlık, bilgi ve değer üzerine akıl yürütmeye dayalı sistemli düşünme geleneği."},{"w":"SENFONİ","d":2,"c":"Genellikle dört bölümden oluşan, büyük orkestra için yazılmış kapsamlı eser."},{"w":"FOLKLOR","d":2,"c":"Bir halkın gelenek, türkü, dans ve inanışlarını inceleyen bilim ve kültür alanı."},{"w":"EDEBİYAT","d":2,"c":"Duygu ve düşünceleri dilin estetik olanaklarıyla kalıcı eserlere dönüştüren sanat."},{"w":"BAROK","d":3,"c":"17. yüzyıl Avrupa'sında gösterişli süsleme ve güçlü ışık-gölgeyle öne çıkan akım."},{"w":"KÜBİZM","d":3,"c":"Nesneleri geometrik parçalara ayırıp birden çok açıdan aynı anda gösteren resim akımı."},{"w":"ESTETİK","d":3,"c":"Güzelliğin doğasını ve sanatsal beğeninin ilkelerini sorgulayan felsefe dalı."},{"w":"KÜRATÖR","d":3,"c":"Bir müze koleksiyonunu ya da sergiyi kavramsal bütünlük içinde düzenleyen uzman."},{"w":"METAFOR","d":3,"c":"Bir kavramı ortak bir özelliği üzerinden başka bir kavramla anlatan güçlü söz sanatı."},{"w":"ORKESTRA","d":3,"c":"Yaylı, üflemeli ve vurmalı çalgıların bir şef yönetiminde birleştiği büyük topluluk."},{"w":"MİTOLOJİ","d":3,"c":"Eski toplumların evrenin yaratılışı ve tanrılar hakkındaki söylenceler bütünü."},{"w":"RÖNESANS","d":3,"c":"15. yüzyılda İtalya'da başlayarak sanat ve bilimde yeniden doğuş getiren dönem."},{"w":"ANTOLOJİ","d":3,"c":"Çeşitli yazarların seçkin eserlerinin tek bir ciltte toplanmasıyla oluşan seçki."},{"w":"ARKEOLOJİ","d":3,"c":"Geçmiş uygarlıkları toprak ve su altından çıkarılan kalıntılarla araştıran bilim."},{"w":"BİYOGRAFİ","d":3,"c":"Tanınmış bir kişinin yaşam öyküsünü belgelere dayanarak aktaran yazı türü."},{"w":"MİNYATÜR","d":4,"c":"Işık-gölge ve perspektiften çok ince işçilikle el yazmalarını süsleyen geleneksel resim."},{"w":"FİLOLOJİ","d":4,"c":"Yazılı metinler üzerinden dillerin tarihsel gelişimini ve yapısını inceleyen disiplin."},{"w":"KÜLLİYAT","d":4,"c":"Bir yazarın ya da düşünürün yayımlanmış bütün eserlerinin eksiksiz toplamı."},{"w":"KALİGRAFİ","d":4,"c":"Harfleri belirli oranlar ve estetik akışla sanatsal biçimde yazma ustalığı."},{"w":"ETİMOLOJİ","d":4,"c":"Sözcüklerin kökenini ve yüzyıllar içindeki anlam değişimlerini araştıran dal."},{"w":"SOSYOLOJİ","d":4,"c":"İnsan topluluklarının yapısını, kurumlarını ve değişim dinamiklerini inceleyen bilim."},{"w":"DİPLOMASİ","d":4,"c":"Devletler arası ilişkileri çatışma yerine müzakereyle yürütme sanatı ve yöntemi."},{"w":"KOREOGRAFİ","d":4,"c":"Dans hareketlerinin müzik ve sahne düzenine göre adım adım tasarlanması."},{"w":"NUMİZMATİK","d":4,"c":"Eski madeni paraları ve madalyonları tarihsel açıdan inceleyen uzmanlık alanı."},{"w":"DRAMATURJİ","d":4,"c":"Bir sahne metninin kurgusunu, çatışmasını ve temsil biçimini çözümleyen sanat kuramı."},{"w":"ANSİKLOPEDİ","d":4,"c":"İnsan bilgisini alfabetik ya da konusal düzenle özetleyen kapsamlı başvuru eseri."},{"w":"ANTROPOLOJİ","d":4,"c":"İnsanın biyolojik evrimini ve farklı toplumların kültürel çeşitliliğini inceleyen bilim."}]},{"id":"hayvanlar","name":"Hayvanlar","icon":"✦","accent":"#ff9f68","desc":"Memeliler, kuşlar, deniz canlıları ve nadir türler","words":[{"w":"ASLAN","d":1,"c":"Savanlarda sürü hâlinde yaşayan, erkekleri gür yeleli büyük kedigil."},{"w":"KÖPEK","d":1,"c":"Keskin koku alma duyusu ve sadakatiyle bilinen evcil memeli."},{"w":"KOYUN","d":1,"c":"Yünü ve sütü için beslenen, sürü güdüsü güçlü geviş getiren hayvan."},{"w":"HOROZ","d":1,"c":"Gün ağarırken ötüşüyle tanınan, ibikli kümes kuşu."},{"w":"TAVUK","d":1,"c":"Kısa mesafeler dışında uçamayan, yumurtasıyla bilinen evcil kuş."},{"w":"TİLKİ","d":1,"c":"Kabarık kuyruğu ve kurnazlığıyla masallara konu olan yabani köpekgil."},{"w":"ZEBRA","d":1,"c":"Her bireyde parmak izi gibi benzersiz siyah-beyaz çizgilere sahip Afrika atı."},{"w":"PANDA","d":1,"c":"Beslenmesinin neredeyse tamamını bambu filizlerinin oluşturduğu siyah-beyaz ayı."},{"w":"YUNUS","d":1,"c":"Ses dalgalarıyla yön bulan, zekâsı ve sosyal yaşamıyla ünlü deniz memelisi."},{"w":"KAPLAN","d":1,"c":"Asya ormanlarında tek başına avlanan, turuncu üzerine koyu çizgili en iri kedigil."},{"w":"KARTAL","d":1,"c":"Yüksek kayalıklara yuva kuran, keskin görüşlü büyük yırtıcı kuş."},{"w":"KİRPİ","d":2,"c":"Tehlike anında top gibi kıvrılarak sırtındaki dikenlerle kendini koruyan memeli."},{"w":"ZÜRAFA","d":2,"c":"Yedi boyun omuru insanla aynı sayıda olmasına rağmen dünyanın en uzun kara hayvanı."},{"w":"TİMSAH","d":2,"c":"Suyun yüzeyinde yalnızca gözleri ve burnu görünerek pusu kuran zırhlı sürüngen."},{"w":"MAYMUN","d":2,"c":"Ağaç dalları arasında çevikçe hareket edebilen, sosyal yapılı primat."},{"w":"BALİNA","d":2,"c":"Akciğerle soluk alıp veren, yeryüzünde yaşamış en dev memeli grubu."},{"w":"LEYLEK","d":2,"c":"Uzun kırmızı bacaklı, baharda sıcak bölgelerden göç ederek gelen kuş."},{"w":"BAYKUŞ","d":2,"c":"Başını neredeyse tam tur döndürebilen ve sessizce uçan gece yırtıcısı."},{"w":"CEYLAN","d":2,"c":"İnce bacakları ve yüksek sıçrayışlarıyla avcılardan kaçan zarif toynaklı."},{"w":"SİNCAP","d":2,"c":"Kış için kabuklu yemişleri toprağa saklayan, gür kuyruklu ağaç kemirgeni."},{"w":"PENGUEN","d":2,"c":"Kanatları yüzgece dönüşmüş, Güney Yarımküre'ye özgü uçamayan deniz kuşu."},{"w":"KANGURU","d":2,"c":"Yavrusunu karnındaki kesede büyüten, güçlü arka bacaklarıyla zıplayan keseli."},{"w":"LEOPAR","d":3,"c":"Avını diğer yırtıcılardan korumak için ağaç dallarına çıkarabilen benekli kedigil."},{"w":"İGUANA","d":3,"c":"Tropikal Amerika'da yaşayan, sırtında tarak benzeri çıkıntıları olan iri kertenkele."},{"w":"PİRANA","d":3,"c":"Güney Amerika nehirlerinde sürü hâlinde dolaşan, jilet keskinliğinde dişli balık."},{"w":"AHTAPOT","d":3,"c":"Üç kalbi, mavi kanı ve renk değiştirme yeteneği bulunan sekiz kollu kafadanbacaklı."},{"w":"PELİKAN","d":3,"c":"Alt gagasının altındaki esnek kese ile su içinden balık kepçeleyen iri kuş."},{"w":"FLAMİNGO","d":3,"c":"Pembe rengini beslendiği karides ve alglerdeki maddelerden alan uzun boyunlu kuş."},{"w":"GERGEDAN","d":3,"c":"Burnunun üzerinde kemik değil sıkışmış keratinden oluşan boynuz taşıyan kalın derili."},{"w":"ŞEMPANZE","d":3,"c":"Doğada dal ve taş gibi basit aletler kullanabilen, insana genetik olarak en yakın primat."},{"w":"ALBATROS","d":3,"c":"Açık okyanus rüzgârlarında kanat çırpmadan saatlerce süzülebilen dev deniz kuşu."},{"w":"BUKALEMUN","d":3,"c":"İki gözünü birbirinden bağımsız hareket ettirebilen ve derisinin tonunu değiştiren sürüngen."},{"w":"KAPLUMBAĞA","d":3,"c":"Kaburgalarıyla bütünleşmiş kemiksi zırhını ömür boyu sırtında taşıyan sürüngen."},{"w":"LEMUR","d":4,"c":"Doğal olarak yalnızca Madagaskar Adası'nda yaşayan, uzun halkalı kuyruklu primat."},{"w":"TAPİR","d":4,"c":"Kısa ve esnek hortumuyla tropikal ormanlarda yaprak toplayan utangaç memeli."},{"w":"MİRKET","d":4,"c":"Çöl kolonilerinde nöbetçi bırakıp arka ayakları üzerinde dikilerek etrafı gözetleyen memeli."},{"w":"NARVAL","d":4,"c":"Kuzey Kutbu sularında yaşayan ve spiral şeklinde tek uzun dişi boynuza benzeyen balina."},{"w":"SEMENDER","d":4,"c":"Kopan uzuvlarını yenileyebilen, nemli ortamlara bağlı kuyruklu amfibi."},{"w":"PANGOLİN","d":4,"c":"Vücudu üst üste binmiş sert pullarla kaplı, tehlike anında top olan tek pullu memeli."},{"w":"AKSOLOTL","d":4,"c":"Başkalaşım geçirmeden yaşamı boyunca larva özellikleriyle suda kalan Meksika amfibisi."},{"w":"DENİZATI","d":4,"c":"Yumurtaları dişiden alıp karnındaki kesede kuluçkaya yatıran erkekleriyle ünlü balık."},{"w":"ARMADİLLO","d":4,"c":"Sırtını koruyan kemiksi plakaları bulunan, toprağı kazarak böcek arayan Amerikan memelisi."},{"w":"ORANGUTAN","d":4,"c":"Kızıl tüylü, yaşamının neredeyse tamamını Borneo ve Sumatra ağaçlarında geçiren büyük maymun."},{"w":"ORNİTORENK","d":4,"c":"Ördek gagasına benzeyen ağzıyla yumurtlayarak üreyen, Avustralya'ya özgü zehirli memeli."},{"w":"KARINCAYİYEN","d":4,"c":"Dişsiz uzun burnu ve yapışkan diliyle yuvalardan günde binlerce böcek toplayan memeli."}]},{"id":"kimya","name":"Kimya","icon":"⚗","accent":"#b9a1ff","desc":"Elementler, moleküller, bağlar ve kimyasal tepkimeler","words":[{"w":"DEMİR","d":1,"c":"Çeliğin ana bileşeni olan ve nemli havada paslanan manyetik metal."},{"w":"ALTIN","d":1,"c":"Oksitlenmeyen, yumuşak ve yüksek iletkenliğe sahip sarı soy metal."},{"w":"GÜMÜŞ","d":1,"c":"Elektrik ve ısı iletkenliği bütün metaller arasında en yüksek olan değerli element."},{"w":"BAKIR","d":1,"c":"Kızıl rengi ve kolay tel yapılabilmesi sayesinde elektrik kablolarında yaygın metal."},{"w":"ÇİNKO","d":1,"c":"Çeliği paslanmaya karşı galvanizlemede ve pillerde kullanılan mavimsi metal."},{"w":"NİKEL","d":1,"c":"Paslanmaz çelik ve madeni para alaşımlarında dayanıklılık sağlayan metal."},{"w":"KALAY","d":1,"c":"Bakırla birleştiğinde tunç alaşımını oluşturan, lehim yapımında kullanılan metal."},{"w":"BUHAR","d":1,"c":"Sıvının ısı alarak gaz fazına geçmesiyle oluşan fiziksel hâl."},{"w":"KARBON","d":1,"c":"Hem elması hem grafiti oluşturan, bütün organik bileşiklerin temel elementi."},{"w":"KÜKÜRT","d":1,"c":"Yanardağ ağızlarında doğal olarak biriken, parlak sarı renkli ametal."},{"w":"KURŞUN","d":1,"c":"Yüksek yoğunluğu nedeniyle radyasyon kalkanlarında kullanılan ağır ve yumuşak metal."},{"w":"HELYUM","d":2,"c":"Yanıcı olmadığı için zeplin ve balonları kaldırmada tercih edilen soy gaz."},{"w":"SODYUM","d":2,"c":"Suyla temas ettiğinde şiddetli tepkime veren, sofra tuzundaki alkali metal."},{"w":"PROTON","d":2,"c":"Atom çekirdeğinde bulunan ve elementin atom numarasını belirleyen artı yüklü parçacık."},{"w":"NÖTRON","d":2,"c":"Çekirdekte protonlarla birlikte yer alan, elektrik yükü sıfır olan parçacık."},{"w":"OKSİJEN","d":2,"c":"Yanma olayının gerçekleşmesi için gerekli, atmosferin yaklaşık beşte biri olan gaz."},{"w":"ELEMENT","d":2,"c":"Aynı proton sayısına sahip atomlardan oluşan, kimyasal yolla parçalanamayan saf madde."},{"w":"MOLEKÜL","d":2,"c":"İki veya daha fazla atomun kovalent bağlarla bir araya gelerek kurduğu en küçük birim."},{"w":"BİLEŞİK","d":2,"c":"Farklı elementlerin belirli oranlarda kimyasal bağ kurarak oluşturduğu yeni özellikli madde."},{"w":"KARIŞIM","d":2,"c":"Birden fazla maddenin kendi kimliğini kaybetmeden fiziksel olarak bir arada bulunması."},{"w":"ÇÖZELTİ","d":2,"c":"Bir maddenin başka bir madde içinde gözle ayrılmayacak biçimde homojen dağılması."},{"w":"HİDROJEN","d":2,"c":"Evrende en bol bulunan, çekirdeğinde yalnızca bir proton barındıran en hafif element."},{"w":"İZOTOP","d":3,"c":"Proton sayıları aynı, nötron sayıları farklı olduğu için kütleleri değişen atomlar."},{"w":"FOSFOR","d":3,"c":"Kibrit üretiminde ve hücrenin enerji taşıyıcısı ATP molekülünde bulunan ametal."},{"w":"HALOJEN","d":3,"c":"Periyodik tablonun 7A grubunda yer alan, metallerle kolayca tuz oluşturan tepkimeci grup."},{"w":"POLİMER","d":3,"c":"Çok sayıda küçük monomer biriminin zincir gibi tekrarlanmasıyla oluşan dev molekül."},{"w":"DAMITMA","d":3,"c":"Sıvı karışımları kaynama noktası farkından yararlanarak ayırma yöntemi."},{"w":"KRİSTAL","d":3,"c":"Atom veya iyonların üç boyutlu düzenli ve tekrarlı geometrik kafes kurduğu katı."},{"w":"ELEKTRON","d":3,"c":"Çekirdek etrafındaki enerji katmanlarında bulunan ve kimyasal bağları kuran eksi parçacık."},{"w":"KALSİYUM","d":3,"c":"Kireç taşının ve canlı iskeletinin temelini oluşturan toprak alkali metali."},{"w":"POTASYUM","d":3,"c":"Sinir iletimi için hayati olan, bıçakla kesilebilecek kadar yumuşak alkali metal."},{"w":"KOVALENT","d":3,"c":"Ametal atomlarının elektronlarını ortaklaşa kullanmasıyla oluşan güçlü kimyasal bağ."},{"w":"KATALİZÖR","d":3,"c":"Aktivasyon enerjisini düşürerek tepkimeyi hızlandıran ancak sonunda değişmeden çıkan madde."},{"w":"AMFOTER","d":4,"c":"Karşısındaki maddeye göre hem asit hem de baz gibi davranabilen özel yapı."},{"w":"ALLOTROP","d":4,"c":"Aynı elementin atomlarının uzayda farklı dizilmesiyle ortaya çıkan değişik biçimleri."},{"w":"MAGNEZYUM","d":4,"c":"Klorofil molekülünün merkezinde yer alan ve yakıldığında parlak beyaz ışık saçan metal."},{"w":"ALÜMİNYUM","d":4,"c":"Yer kabuğunda en bol bulunan, hafifliği nedeniyle havacılıkta vazgeçilmez metal."},{"w":"TİTRASYON","d":4,"c":"Derişimi bilinen bir çözelti damlatarak bilinmeyen çözeltinin derişimini ölçme analizi."},{"w":"REAKSİYON","d":4,"c":"Kimyasal bağların kopup yenilerinin kurulmasıyla maddelerin dönüşüm süreci."},{"w":"ELEKTROLİZ","d":4,"c":"Doğru akım enerjisiyle bir bileşiği anot ve katot uçlarında bileşenlerine ayırma işlemi."},{"w":"OKSİDASYON","d":4,"c":"Bir atomun ya da iyonun elektron vererek yükseltgenme basamağının artması olayı."},{"w":"HİDROKARBON","d":4,"c":"Yalnızca 1 ve 6 atom numaralı elementlerden oluşan, petrol ve yakıtların temelini kuran organik aile."},{"w":"SÜBLİMASYON","d":4,"c":"Bir katının sıvı hâle hiç uğramadan doğrudan gaz fazına geçmesi olayı."},{"w":"TERMODİNAMİK","d":4,"c":"Isı, iş, entropi ve enerji dönüşümlerinin evrensel yasalarını inceleyen bilim dalı."},{"w":"STOKİYOMETRİ","d":4,"c":"Kimyasal tepkimelerde girenler ile ürünler arasındaki nicel kütle ve mol hesaplamaları."}]},{"id":"cografya","name":"Coğrafya","icon":"◎","accent":"#6be585","desc":"Yeryüzü şekilleri, iklim, haritalar ve doğa olayları","words":[{"w":"DENİZ","d":1,"c":"Kıtaların kenarlarında yer alan, okyanuslardan küçük tuzlu su kütlesi."},{"w":"NEHİR","d":1,"c":"Yüksek yerlerden doğup yatak boyunca akarak deniz veya göle dökülen büyük akarsu."},{"w":"ORMAN","d":1,"c":"Ağaçların ve alt bitki örtüsünün geniş alanlarda yoğunlaşarak oluşturduğu örtü."},{"w":"BOĞAZ","d":1,"c":"İki deniz parçasını birbirine bağlayan doğal ve dar su geçidi."},{"w":"İKLİM","d":1,"c":"Bir bölgede uzun yıllar boyunca gözlenen hava olaylarının ortalama karakteri."},{"w":"KUZEY","d":1,"c":"Pusula ibresinin yöneldiği ve haritalarda genellikle üst tarafı gösteren ana yön."},{"w":"GÜNEY","d":1,"c":"Antarktika kıtasının bulunduğu, öğle güneşinin Türkiye'de yöneldiği ana yön."},{"w":"BULUT","d":1,"c":"Yükselen su buharının soğuyup yoğunlaşmasıyla gökyüzünde asılı kalan damlacık kümesi."},{"w":"KÖRFEZ","d":1,"c":"Denizin karanın içine doğru genişçe sokulduğu, koydaki girintiden büyük su alanı."},{"w":"TOPRAK","d":1,"c":"Kayaçların ayrışması ve organik kalıntılarla oluşan, bitkileri besleyen ince üst katman."},{"w":"ŞELALE","d":1,"c":"Akarsuyun yatağındaki dik bir basamaktan yüksekten dökülmesiyle oluşan çağlayan."},{"w":"YAYLA","d":2,"c":"Dağlık bölgelerde yüksekte bulunan, yazın serinliğiyle bilinen düz otlak alanı."},{"w":"PLATO","d":2,"c":"Akarsularla derin biçimde yarılmış, çevresine göre yüksekte kalan geniş düzlük."},{"w":"DELTA","d":2,"c":"Akarsuyun taşıdığı alüvyonları denize döküldüğü ağızda biriktirerek oluşturduğu verimli ova."},{"w":"BUZUL","d":2,"c":"Kutup ve yüksek zirvelerde karların sıkışıp ağır ağır hareket eden dev buz kütlesi."},{"w":"MUSON","d":2,"c":"Güney ve Doğu Asya'da mevsimsel yön değiştirerek yazın bol yağış getiren rüzgâr."},{"w":"HARİTA","d":2,"c":"Yeryüzünün tümünün ya da bir bölümünün ölçekli biçimde düzleme aktarılması."},{"w":"DEPREM","d":2,"c":"Yer kabuğundaki fay hatlarında biriken enerjinin ani kırılmayla sarsıntı üretmesi."},{"w":"OKYANUS","d":2,"c":"Kıtaları birbirinden ayıran, gezegen yüzeyinin büyük bölümünü örten dev tuzlu su havzası."},{"w":"EKVATOR","d":2,"c":"Dünya'yı Kuzey ve Güney yarımküre olarak iki eşit parçaya bölen hayali çember."},{"w":"YANARDAĞ","d":2,"c":"Yer altındaki magmanın yüzeye lav, kül ve gaz olarak püskürdüğü dağ yapısı."},{"w":"YARIMADA","d":2,"c":"Üç tarafı sularla çevrili olup bir kenarıyla ana karaya bağlı kara parçası."},{"w":"ENLEM","d":3,"c":"Bir noktanın Ekvator'a olan açısal uzaklığını derece cinsinden belirten değer."},{"w":"SAVAN","d":3,"c":"Tropikal kuşakta uzun otlar ve seyrek ağaçlarla kaplı geniş iklim bölgesi."},{"w":"LAGÜN","d":3,"c":"Kıyı oku tarafından denizden ayrılarak sığ göle dönüşen kıyı set oluşumu."},{"w":"BOYLAM","d":3,"c":"Bir yerin başlangıç meridyenine olan doğu veya batı yönlü açısal mesafesi."},{"w":"TUNDRA","d":3,"c":"Kutup altına yakın, yılın çoğu donmuş topraklı ve ağaçsız yosunsu bitki bölgesi."},{"w":"FİYORT","d":3,"c":"Eski buzul vadilerinin deniz suları altında kalmasıyla oluşan dik yamaçlı dar körfez."},{"w":"KRATER","d":3,"c":"Volkanik patlama veya gök taşı çarpması sonucu oluşan huni biçimli çukur."},{"w":"PARALEL","d":3,"c":"Ekvator'a eş uzaklıkta uzanan, kutuplara doğru boyları kısalan hayali yatay çember."},{"w":"EROZYON","d":3,"c":"Verimli üst toprağın rüzgâr ve akarsular tarafından yavaşça aşındırılıp taşınması."},{"w":"HEYELAN","d":3,"c":"Eğimli ve suya doymuş yamaçlardaki toprak ve kaya kütlesinin kütlece kayması."},{"w":"MERİDYEN","d":3,"c":"İki kutup noktasını birleştiren ve yerel saat farklarını belirleyen hayali yay."},{"w":"İZOBAR","d":4,"c":"Hava haritalarında aynı atmosfer basıncına sahip noktaları birleştiren eğri."},{"w":"ALÜVYON","d":4,"c":"Akarsuların taşıyıp eğimin azaldığı yerlerde biriktirdiği mineralce zengin tortul malzeme."},{"w":"İZOHİPS","d":4,"c":"Topoğrafya haritalarında deniz seviyesinden aynı yükseklikteki noktaları birleştiren çizgi."},{"w":"KALDERA","d":4,"c":"Şiddetli volkanik patlama sonrası magma odasının çökmesiyle oluşan dev çanak."},{"w":"TSUNAMİ","d":4,"c":"Deniz tabanındaki deprem veya heyelanların tetiklediği yıkıcı uzun dalga dizisi."},{"w":"TAKIMADA","d":4,"c":"Bir deniz ya da okyanus bölgesinde birbirine yakın kümelenmiş adalar grubu."},{"w":"TEKTONİK","d":4,"c":"Yer kabuğunu oluşturan levhaların hareket ve çarpışmalarıyla ilişkili süreç."},{"w":"MENDERES","d":4,"c":"Eğimi çok azalmış akarsuların geniş S biçimli kıvrımlar çizerek akmasıyla oluşan şekil."},{"w":"JEOTERMAL","d":4,"c":"Yerin derinliklerindeki doğal ısı kaynaklarından elde edilen yenilenebilir enerji türü."},{"w":"TROPOSFER","d":4,"c":"Atmosferin yeryüzüne en yakın, yağış ve rüzgâr gibi tüm hava olaylarının yaşandığı katmanı."},{"w":"STRATOSFER","d":4,"c":"Ozon tabakasını barındıran ve ultraviyole ışınları süzerek yaşamı koruyan atmosfer katmanı."},{"w":"KARTOGRAFYA","d":4,"c":"Harita tasarımını, projeksiyon yöntemlerini ve mekânsal gösterimi inceleyen bilim dalı."}]},{"id":"tarih","name":"Tarih","icon":"⚑","accent":"#ff8fa3","desc":"Uygarlıklar, devletler, dönüm noktaları ve tarihsel kavramlar","words":[{"w":"SAVAŞ","d":1,"c":"Devletler veya topluluklar arasında silahlı güç kullanılarak yürütülen çatışma."},{"w":"BARIŞ","d":1,"c":"Çatışmaların sona erdiği, anlaşma ve güven ortamının hâkim olduğu dönem."},{"w":"SARAY","d":1,"c":"Hükümdarların yaşadığı ve devlet işlerinin yönetildiği görkemli yapı kompleksi."},{"w":"HAKAN","d":1,"c":"Eski Türk devletlerinde en yüksek yöneticiye verilen hükümdar unvanı."},{"w":"FETİH","d":1,"c":"Bir bölgenin veya kentin askerî sefer sonucunda yeni bir yönetime katılması."},{"w":"TUĞRA","d":1,"c":"Osmanlı padişahlarının ferman ve belgelerde imza yerine kullandığı hat sanatı simgesi."},{"w":"DEVLET","d":1,"c":"Belirli bir toprak ve halk üzerinde egemenlik kuran örgütlü siyasi yapı."},{"w":"SULTAN","d":1,"c":"İslam ve Türk tarihinde hükümdarlık yetkisi taşıyan yönetici unvanı."},{"w":"KERVAN","d":1,"c":"Tarihî ticaret yollarında güvenlik için birlikte ilerleyen tüccar kafilesi."},{"w":"FERMAN","d":1,"c":"Padişahın emir ve kararlarını bildiren, tuğralı resmî yazılı buyruk."},{"w":"MECLİS","d":1,"c":"Halk temsilcilerinin yasama ve yönetim kararlarını almak üzere toplandığı kurul."},{"w":"VEZİR","d":2,"c":"Türk-İslam devletlerinde hükümdarın en yakın yardımcısı ve yüksek devlet görevlisi."},{"w":"SÜMER","d":2,"c":"Çivi yazısını icat ederek tarihin yazılı dönemini başlatan Mezopotamya uygarlığı."},{"w":"HİTİT","d":2,"c":"Başkenti Hattuşa olan ve Mısır ile Kadeş Antlaşması'nı imzalayan Anadolu devleti."},{"w":"ANTİK","d":2,"c":"İlk Çağ'ın klasik Yunan ve Roma dünyasına ait kültürel ve tarihî dönem."},{"w":"MUMYA","d":2,"c":"Eski Mısır'da ölümden sonraki yaşam inancıyla bozulmaması için ilaçlanan beden."},{"w":"BİZANS","d":2,"c":"Merkezi Konstantinopolis olan ve bin yılı aşkın süren Doğu Roma devleti."},{"w":"OSMANLI","d":2,"c":"Üç kıtaya yayılarak altı yüzyıldan fazla hüküm süren büyük Türk devleti."},{"w":"PADİŞAH","d":2,"c":"Osmanlı yönetim sisteminde devletin mutlak başı olan hükümdar unvanı."},{"w":"PİRAMİT","d":2,"c":"Eski Mısır firavunları için taş bloklarla inşa edilen anıtsal mezar yapısı."},{"w":"KUŞATMA","d":2,"c":"Bir kalenin ya da kentin dış bağlantısını keserek teslim almaya yönelik askerî harekât."},{"w":"DONANMA","d":2,"c":"Bir devletin denizlerdeki güvenliğini ve seferlerini yürüten savaş gemileri filosu."},{"w":"PAPİRÜS","d":3,"c":"Nil kıyısındaki sazlıklardan üretilen, Eski Mısır'ın temel yazı malzemesi."},{"w":"MONARŞİ","d":3,"c":"Egemenliğin kalıtsal olarak tek bir hanedan veya hükümdarda toplandığı yönetim biçimi."},{"w":"SELÇUKLU","d":3,"c":"Malazgirt Zaferi ile Anadolu'nun kapılarını Türklere açan büyük devlet."},{"w":"YENİÇERİ","d":3,"c":"Osmanlı ordusunda doğrudan padişaha bağlı, daimi ve maaşlı yaya asker ocağı."},{"w":"TANZİMAT","d":3,"c":"1839'da ilan edilen fermanla hukuk, yönetim ve toplumda modernleşme başlatan dönem."},{"w":"KURULTAY","d":3,"c":"Eski Türk devletlerinde siyasi, askerî ve ekonomik kararların görüşüldüğü yüksek meclis."},{"w":"DEVŞİRME","d":3,"c":"Osmanlı'da devlet adamı ve asker yetiştirmek için uygulanan eğitim ve seçim sistemi."},{"w":"PARŞÖMEN","d":3,"c":"Bergama'da geliştirilen, işlenmiş hayvan derisinden yapılan dayanıklı yazı sayfası."},{"w":"KRONOLOJİ","d":3,"c":"Tarihsel olayları oluş sırasına göre zaman çizelgesine yerleştiren yardımcı bilim."},{"w":"MEDENİYET","d":3,"c":"Şehirleşme, yazı, hukuk ve sanat kurumlarıyla gelişmiş yüksek toplum düzeni."},{"w":"CUMHURİYET","d":3,"c":"Egemenliğin millete ait olduğu, yöneticilerin seçimle belirlendiği devlet rejimi."},{"w":"ISLAHAT","d":4,"c":"Bozulan devlet kurumlarını çağın gereklerine göre iyileştirmeyi amaçlayan düzenleme."},{"w":"İLTİZAM","d":4,"c":"Osmanlı'da vergi toplama hakkının açık artırmayla peşin bedel karşılığı devredilmesi."},{"w":"MÜTAREKE","d":4,"c":"Savaşan tarafların kesin barış antlaşması öncesinde çatışmaları durdurma sözleşmesi."},{"w":"OLİGARŞİ","d":4,"c":"Siyasi gücün yalnızca ayrıcalıklı küçük bir zümrenin elinde bulunduğu yönetim düzeni."},{"w":"TEOKRASİ","d":4,"c":"Devlet otoritesinin ve yasaların doğrudan dinî kurallara dayandırıldığı rejim."},{"w":"FEODALİTE","d":4,"c":"Orta Çağ Avrupa'sında toprak mülkiyeti ve derebeylik sadakatine dayalı düzen."},{"w":"MEŞRUTİYET","d":4,"c":"Hükümdar yetkilerinin bir anayasa ve seçilmiş meclisle sınırlandırıldığı yönetim şekli."},{"w":"HİYEROGLİF","d":4,"c":"Nesne ve sesleri stilize resim sembolleriyle aktaran Eski Mısır yazı sistemi."},{"w":"VAKAYİNAME","d":4,"c":"Devlet tarihçilerinin yaşanan olayları yıl sırasıyla kaydettiği resmî tarih kitabı."},{"w":"MEZOPOTAMYA","d":4,"c":"Dicle ile Fırat nehirleri arasında ilk şehirlerin ve yazının doğduğu bereketli bölge."},{"w":"KAPİTÜLASYON","d":4,"c":"Bir devletin yabancı uyruklulara tanıdığı tek taraflı ticari ve hukuki ayrıcalıklar."},{"w":"İMPARATORLUK","d":4,"c":"Farklı etnik ve kültürel toplulukları tek bir merkezî egemenlik altında toplayan dev devlet."}]},{"id":"teknoloji","name":"Teknoloji","icon":"⚡","accent":"#64dfdf","desc":"Bilgisayar, yazılım, ağlar, elektronik ve geleceğin bilimi","words":[{"w":"EKRAN","d":1,"c":"Cihazların görsel bilgiyi kullanıcıya yansıttığı görüntüleme yüzeyi."},{"w":"ROBOT","d":1,"c":"Programlanarak belirli görevleri otonom ya da kontrollü biçimde yapan makine."},{"w":"RADYO","d":1,"c":"Elektromanyetik dalgalarla ses yayınlarını uzak mesafelere taşıyan iletişim aracı."},{"w":"LAZER","d":1,"c":"Aynı faz ve dalga boyunda yoğunlaştırılmış, sapmadan ilerleyen güçlü ışık demeti."},{"w":"MODEM","d":1,"c":"Sayısal verileri iletişim hattı sinyallerine çevirip internet bağlantısı kuran aygıt."},{"w":"DOSYA","d":1,"c":"Bilgisayarda belirli bir adla saklanan veri, belge veya program birimi."},{"w":"ŞİFRE","d":1,"c":"Yetkisiz erişimi engellemek için kimlik doğrulamada kullanılan gizli karakter dizisi."},{"w":"KABLO","d":1,"c":"Elektrik enerjisini veya veri sinyallerini ileten yalıtılmış tel demeti."},{"w":"KLAVYE","d":1,"c":"Harf, rakam ve komutları tuşlar aracılığıyla bilgisayara aktaran giriş birimi."},{"w":"BELLEK","d":1,"c":"İşlenen veri ve komutların geçici ya da kalıcı olarak tutulduğu depolama alanı."},{"w":"KAMERA","d":1,"c":"Işığı lens ve algılayıcı yardımıyla fotoğraf veya hareketli görüntüye dönüştüren aygıt."},{"w":"OPTİK","d":2,"c":"Veri aktarımında veya okumada elektrik yerine ışık ışınlarını kullanan teknoloji."},{"w":"SUNUCU","d":2,"c":"Ağ üzerindeki diğer cihazların isteklerine yanıt verip hizmet sağlayan güçlü bilgisayar."},{"w":"PİKSEL","d":2,"c":"Dijital bir görüntüyü oluşturan en küçük renkli nokta birimi."},{"w":"SENSÖR","d":2,"c":"Sıcaklık, ışık veya hareket gibi fiziksel değişimleri elektronik sinyale çeviren algılayıcı."},{"w":"YAZICI","d":2,"c":"Dijital metin ve grafikleri kâğıt ya da üç boyutlu nesne olarak üreten çevre birimi."},{"w":"YAZILIM","d":2,"c":"Donanımın hangi işleri nasıl yapacağını belirleyen kod ve programların bütünü."},{"w":"DONANIM","d":2,"c":"Bir bilişim sisteminin elle tutulabilen tüm fiziksel ve elektronik parçaları."},{"w":"İŞLEMCİ","d":2,"c":"Komutları yorumlayıp aritmetik ve mantıksal hesaplamaları yürüten bilgisayar beyni."},{"w":"BATARYA","d":2,"c":"Kimyasal enerjiyi depolayarak taşınabilir cihazlara elektrik gücü sağlayan birim."},{"w":"İNTERNET","d":2,"c":"Dünya genelindeki bilgisayar ağlarını ortak kurallarla birbirine bağlayan küresel ağ."},{"w":"TARAYICI","d":2,"c":"Web sayfalarını indirip kullanıcıya etkileşimli biçimde gösteren temel uygulama."},{"w":"OTONOM","d":3,"c":"İnsan müdahalesi olmadan çevresini algılayıp kendi kararlarıyla hareket edebilen sistem."},{"w":"ANAKART","d":3,"c":"İşlemci, bellek ve tüm bileşenlerin birbiriyle haberleşmesini sağlayan temel devre levhası."},{"w":"FREKANS","d":3,"c":"Bir sinyalin veya işlemci saatinin saniyedeki titreşim ya da döngü sayısı."},{"w":"KUANTUM","d":3,"c":"Klasik bitler yerine süperpozisyon hâlindeki kübitlerle hesaplama yapan yeni nesil yaklaşım."},{"w":"PROTOKOL","d":3,"c":"Ağ üzerindeki cihazların birbirini doğru anlaması için uyduğu iletişim kuralları bütünü."},{"w":"MİKROÇİP","d":3,"c":"Yarı iletken yonga üzerine milyonlarca devrenin sığdırıldığı minyatür elektronik parça."},{"w":"HOLOGRAM","d":3,"c":"Lazer girişimi sayesinde üç boyutlu derinlik hissi veren gelişmiş ışık görüntüsü."},{"w":"ALGORİTMA","d":3,"c":"Bir problemi çözmek için sonlu ve kesin adımlarla tanımlanan mantıksal yöntem."},{"w":"ŞİFRELEME","d":3,"c":"Verileri yalnızca doğru anahtara sahip kişilerin okuyabileceği gizli biçime dönüştürme."},{"w":"DERLEYİCİ","d":3,"c":"İnsanların yazdığı kaynak kodu bilgisayarın doğrudan çalıştıracağı makine diline çevirir."},{"w":"OTOMASYON","d":3,"c":"Tekrarlayan üretim veya yazılım süreçlerinin insan emeği en aza indirilerek yürütülmesi."},{"w":"YEDEKLEME","d":4,"c":"Veri kaybına karşı dosyaların başka bir depolama ortamında kopyasını saklama süreci."},{"w":"TELEMETRİ","d":4,"c":"Uzaktaki araç veya uydulardan ölçüm verilerinin kablosuz olarak merkeze aktarılması."},{"w":"SİMÜLASYON","d":4,"c":"Gerçek bir sistemin davranışını bilgisayar ortamında matematiksel modelle canlandırma."},{"w":"TRANSİSTÖR","d":4,"c":"Elektrik akımını anahtarlayıp yükselten, modern dijital elektroniğin temel yapı taşı."},{"w":"BİYOMETRİK","d":4,"c":"Parmak izi veya iris gibi kişiye özgü fiziksel izlerle kimlik doğrulayan teknoloji."},{"w":"SİBERNETİK","d":4,"c":"Canlılar ile makinelerdeki geri bildirim, iletişim ve kontrol mekanizmalarını inceleyen bilim."},{"w":"SANALLAŞMA","d":4,"c":"Tek bir fiziksel sunucu üzerinde birbirinden yalıtılmış birden fazla bağımsız işletim sistemi çalıştırma tekniği."},{"w":"BLOKZİNCİR","d":4,"c":"İşlemlerin kriptografik özetlerle birbirine bağlanıp dağıtık defterde tutulduğu yapı."},{"w":"FİBEROPTİK","d":4,"c":"İnce cam lifler içinden ışık darbeleri göndererek çok yüksek hızda veri ileten hat."},{"w":"YARIİLETKEN","d":4,"c":"İletkenliği sıcaklık veya katkı maddesiyle hassas biçimde ayarlanabilen silisyum tabanlı malzeme."},{"w":"KRİPTOGRAFİ","d":4,"c":"Bilgi güvenliğini ve gizliliğini matematiksel yöntemlerle sağlamayı inceleyen uzmanlık alanı."},{"w":"MİKROİŞLEMCİ","d":4,"c":"Merkezî işlem biriminin tüm işlevlerini tek bir tümleşik devre yongasında birleştiren parça."}]}]}"""


def validate_word_bank(raw: dict) -> list[dict]:
    """Kelime havuzundaki Türkçe yazım, harf uzunluğu ve ipucu bütünlüğünü doğrular."""
    topics_out: list[dict] = []
    seen_words: set[str] = set()
    for t in raw.get("topics", []):
        tid = str(t.get("id", "")).strip()
        name = str(t.get("name", "")).strip()
        if not tid or not name:
            continue
        clean_words: list[dict] = []
        for item in t.get("words", []):
            w = tr_upper(str(item.get("w", "")).strip())
            c = str(item.get("c", "")).strip()
            d = int(item.get("d", 1))
            if len(w) < 5 or (set(w) - TR_ALPHABET) or not c:
                continue
            if w in seen_words:
                continue
            seen_words.add(w)
            d = max(1, min(4, d))
            clean_words.append(
                {
                    "w": w,
                    "d": d,
                    "c": c,
                    "len": len(w),
                    "bucket": min(len(w), 10),
                }
            )
        if clean_words:
            topics_out.append(
                {
                    "id": tid,
                    "name": name,
                    "icon": str(t.get("icon", "★")),
                    "accent": str(t.get("accent", THEME["lit"])),
                    "desc": str(t.get("desc", "")),
                    "words": clean_words,
                    "by_word": {x["w"]: x for x in clean_words},
                }
            )
    return topics_out


def load_word_bank() -> list[dict]:
    """Önce yanındaki word_bank.json dosyasını okur, yoksa gömülü havuzu kullanır."""
    candidates = [
        Path(__file__).with_name("word_bank.json"),
        Path.cwd() / "word_bank.json",
    ]
    for p in candidates:
        try:
            if p.exists():
                raw = json.loads(p.read_text(encoding="utf-8"))
                parsed = validate_word_bank(raw)
                if len(parsed) >= 1:
                    return parsed
        except Exception:
            pass
    raw = json.loads(EMBEDDED_WORD_BANK_JSON)
    return validate_word_bank(raw)


WORD_TOPICS: list[dict] = load_word_bank()
WORD_TOPICS_BY_ID: dict[str, dict] = {t["id"]: t for t in WORD_TOPICS}


def chapter_profile(chapter: int) -> tuple[list[int], list[int], str, int]:
    """
    Bölüm numarasına göre 10 bulmacalık kademeli zorluk ve harf sayısı eğrisi.
    Dönüş: (target_diffs, target_lens, tier_label, tier_level)
    """
    if chapter <= 1:
        return (
            [1, 1, 1, 1, 1, 1, 1, 1, 2, 2],
            [5, 5, 5, 5, 5, 6, 6, 6, 6, 7],
            "Kolay",
            1,
        )
    if chapter == 2:
        return (
            [1, 1, 1, 2, 2, 2, 2, 2, 2, 3],
            [5, 5, 6, 6, 6, 6, 7, 7, 7, 8],
            "Orta",
            2,
        )
    if chapter == 3:
        return (
            [2, 2, 2, 2, 3, 3, 3, 3, 3, 3],
            [6, 6, 7, 7, 7, 7, 8, 8, 8, 9],
            "Orta-İleri",
            3,
        )
    if chapter == 4:
        return (
            [2, 3, 3, 3, 3, 3, 4, 4, 4, 4],
            [7, 7, 7, 8, 8, 8, 9, 9, 10, 10],
            "İleri",
            3,
        )
    return (
        [3, 3, 3, 4, 4, 4, 4, 4, 4, 4],
        [7, 8, 8, 8, 9, 9, 10, 10, 10, 10],
        f"Uzman • Sv.{chapter - 4}",
        4,
    )


def _deterministic_hash(text: str) -> int:
    h = 2166136261
    for ch in text:
        h = ((h ^ ord(ch)) * 16777619) & 0xFFFFFFFF
    return h


# ---------------------------------------------------------------------------
# Ses Motoru (Arka planda bloklamadan çalışır)
# ---------------------------------------------------------------------------
class SoundPlayer:
    def __init__(self) -> None:
        self._q: "queue.Queue[tuple[int, int]]" = queue.Queue(maxsize=16)
        if winsound is not None:
            t = threading.Thread(target=self._worker, daemon=True)
            t.start()

    def _worker(self) -> None:
        while True:
            freq, dur = self._q.get()
            try:
                f = max(37, min(32767, int(freq)))
                d = max(20, int(dur))
                winsound.Beep(f, d)  # type: ignore[union-attr]
            except Exception:
                pass

    def play(self, enabled: bool, freq: float, dur_sec: float = 0.08) -> None:
        if not enabled or winsound is None:
            return
        try:
            self._q.put_nowait((int(freq), int(dur_sec * 1000)))
        except queue.Full:
            pass


# ---------------------------------------------------------------------------
# Kayıt ve İlerleme Yönetimi
# ---------------------------------------------------------------------------
def _save_path() -> Path:
    try:
        return Path.home() / ".isil_bulmaca_save.json"
    except Exception:
        return Path(__file__).with_name(".isil_bulmaca_save.json")


def _default_word_topic_state() -> dict:
    return {
        "unlocked": 1,
        "completed": 0,
        "chapters": {},
        "solved": {},
        "rewarded": {},
        "used": [],
        "score": 0,
        "stars": 0,
    }


def _default_word_state() -> dict:
    return {
        "topics": {t["id"]: _default_word_topic_state() for t in WORD_TOPICS},
        "stats": {
            "solved": 0,
            "attempts": 0,
            "streak": 0,
            "best_streak": 0,
            "points": 0,
            "total_stars": 0,
            "chapters_done": 0,
        },
    }


class GameState:
    def __init__(self, path: Optional[Path] = None) -> None:
        self.path = path or _save_path()
        self.data: dict = {
            "lv": {},
            "hint": 5,
            "snd": 1,
            "streak": 0,
            "last": "",
            "win": 0,
            "best": 0,
            "day": None,
            "ach": {},
            "word": _default_word_state(),
        }
        self.load()
        self._ensure_word_schema()

    def load(self) -> None:
        try:
            if self.path.exists():
                loaded = json.loads(self.path.read_text(encoding="utf-8"))
                if isinstance(loaded, dict):
                    self.data.update(loaded)
        except Exception:
            pass

    def _ensure_word_schema(self) -> None:
        w = self.data.setdefault("word", _default_word_state())
        if not isinstance(w, dict):
            w = _default_word_state()
            self.data["word"] = w
        topics = w.setdefault("topics", {})
        for t in WORD_TOPICS:
            ts = topics.setdefault(t["id"], _default_word_topic_state())
            ts.setdefault("unlocked", 1)
            ts.setdefault("completed", 0)
            ts.setdefault("chapters", {})
            ts.setdefault("solved", {})
            ts.setdefault("rewarded", {})
            ts.setdefault("used", [])
            ts.setdefault("score", 0)
            ts.setdefault("stars", 0)
        stats = w.setdefault("stats", {})
        for k in (
            "solved",
            "attempts",
            "streak",
            "best_streak",
            "points",
            "total_stars",
            "chapters_done",
        ):
            stats.setdefault(k, 0)

    def save(self) -> None:
        try:
            self.path.write_text(
                json.dumps(self.data, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
        except Exception:
            pass

    @staticmethod
    def _day_str(offset: int = 0) -> str:
        d = datetime.date.today() + datetime.timedelta(days=offset)
        return d.isoformat()

    def ensure_daily(self) -> None:
        today = self._day_str(0)
        day = self.data.get("day")
        if isinstance(day, dict) and day.get("d") == today:
            return
        yesterday = self._day_str(-1)
        if self.data.get("last") == yesterday:
            self.data["streak"] = int(self.data.get("streak", 0)) + 1
        else:
            self.data["streak"] = 1
        self.data["last"] = today
        self.data["day"] = {"d": today, "w": 0, "s": 0, "c": 0, "got": {}}
        self.data["hint"] = int(self.data.get("hint", 0)) + min(self.data["streak"], 5)
        self.save()

    # -- Kare bulmaca + kelime toplam metrikleri --
    def grid_stars(self) -> int:
        return sum(
            int(x.get("s", 0))
            for k, x in self.data["lv"].items()
            if not k.startswith("5-")
        )

    def word_stars(self) -> int:
        return sum(
            int(ts.get("stars", 0))
            for ts in self.data["word"]["topics"].values()
        )

    def stars(self) -> int:
        return self.grid_stars() + self.word_stars()

    def grid_score(self) -> int:
        return sum(
            int(x.get("p", 0))
            for k, x in self.data["lv"].items()
            if not k.startswith("5-")
        )

    def word_score(self) -> int:
        return sum(
            int(ts.get("score", 0))
            for ts in self.data["word"]["topics"].values()
        )

    def score(self) -> int:
        return self.grid_score() + self.word_score()

    def count(self, c: int) -> int:
        if c == 5:
            return sum(
                len(ts.get("solved", {}))
                for ts in self.data["word"]["topics"].values()
            )
        prefix = f"{c}-"
        return sum(1 for k in self.data["lv"] if k.startswith(prefix))

    def total_completed_puzzles(self) -> int:
        grid_done = sum(1 for k in self.data["lv"] if not k.startswith("5-"))
        return grid_done + self.count(5)

    def cat_open(self, c: int) -> bool:
        return c == 0 or c == 5 or self.count(c - 1) >= NEED

    def achievements(self) -> list[tuple[str, str, bool]]:
        lv_len = self.total_completed_puzzles()
        st = self.stars()
        best = max(
            int(self.data.get("best", 0)),
            int(self.data["word"]["stats"].get("best_streak", 0)),
        )
        streak = int(self.data.get("streak", 0))
        return [
            ("İlk ışık", "İlk bölümü bitir", lv_len >= 1),
            ("Isınma", "10 bölüm bitir", lv_len >= 10),
            ("Yarı yol", "75 bölüm bitir", lv_len >= 75),
            ("Aydınlanma", "180 bölüm bitir", lv_len >= 180),
            ("Yıldız avcısı", "100 yıldız topla", st >= 100),
            ("Kusursuz", "540 yıldız topla", st >= 540),
            ("Durdurulamaz", "Üst üste 10 bölüm kazan", best >= 10),
            ("Sadık oyuncu", "7 gün üst üste oyna", streak >= 7),
        ]

    def collect_rewards(self) -> list[str]:
        self.ensure_daily()
        out: list[str] = []
        day = self.data["day"]
        got = day.setdefault("got", {})
        for j, (title, key, target, bonus) in enumerate(QUESTS):
            sj = str(j)
            if not got.get(sj) and day.get(key, 0) >= target:
                got[sj] = 1
                self.data["hint"] += bonus
                out.append(f"Görev tamam: {title} (+{bonus} ipucu)")

        ach_map = self.data.setdefault("ach", {})
        for j, (title, _desc, reached) in enumerate(self.achievements()):
            sj = str(j)
            if not ach_map.get(sj) and reached:
                ach_map[sj] = 1
                self.data["hint"] += 2
                out.append(f"Başarım: {title} (+2 ipucu)")
        return out

    # ------------------------------------------------------------------
    # Yeni Kelime Bulmacası İlerleme ve Akıllı Kelime Seçimi
    # ------------------------------------------------------------------
    def topic_state(self, topic_id: str) -> dict:
        self._ensure_word_schema()
        return self.data["word"]["topics"][topic_id]

    def ensure_chapter(self, topic_id: str, chapter: int) -> list[str]:
        """
        Belirtilen konu ve ana bölüm için 10 kelimelik benzersiz seri oluşturur
        veya daha önce oluşturulmuşsa kalıcı kayıttan döndürür.
        """
        ts = self.topic_state(topic_id)
        ch_key = str(chapter)
        topic = WORD_TOPICS_BY_ID[topic_id]
        pool = topic["words"]
        by_word = topic["by_word"]

        existing = ts["chapters"].get(ch_key)
        if (
            isinstance(existing, list)
            and len(existing) == PUZZLES_PER_CHAPTER
            and all(w in by_word for w in existing)
        ):
            return existing

        target_diffs, target_lens, _label, _tier = chapter_profile(chapter)
        used_history: list[str] = list(ts.get("used", []))
        last_seen: dict[str, int] = {}
        for idx, w in enumerate(used_history):
            last_seen[w] = idx
        hist_len = len(used_history)

        chosen: list[str] = []
        chosen_set: set[str] = set()

        for slot in range(PUZZLES_PER_CHAPTER):
            td = target_diffs[slot]
            tl = target_lens[slot]
            best_word = None
            best_score = None

            for item in pool:
                w = item["w"]
                if w in chosen_set:
                    continue
                if w in last_seen:
                    age = hist_len - last_seen[w]
                    if age <= PUZZLES_PER_CHAPTER:
                        recency_pen = 20000
                    elif age <= PUZZLES_PER_CHAPTER * 2:
                        recency_pen = 6000
                    else:
                        recency_pen = 900 - min(age, 80) * 4
                else:
                    recency_pen = 0
                diff_pen = abs(item["d"] - td) * 220
                len_pen = abs(item["bucket"] - tl) * 65
                tie = _deterministic_hash(f"{topic_id}:{chapter}:{slot}:{w}") % 23
                total = recency_pen + diff_pen + len_pen + tie
                if best_score is None or total < best_score:
                    best_score = total
                    best_word = w

            if best_word is None:
                best_word = pool[slot % len(pool)]["w"]

            chosen.append(best_word)
            chosen_set.add(best_word)
            last_seen[best_word] = hist_len + slot

        ts["chapters"][ch_key] = chosen
        used_history.extend(chosen)
        ts["used"] = used_history[-300:]
        self.save()
        return chosen

    def chapter_solved_count(self, topic_id: str, chapter: int) -> int:
        ts = self.topic_state(topic_id)
        solved = ts["solved"]
        return sum(1 for slot in range(PUZZLES_PER_CHAPTER) if f"{chapter}-{slot}" in solved)

    def chapter_stars(self, topic_id: str, chapter: int) -> int:
        ts = self.topic_state(topic_id)
        solved = ts["solved"]
        return sum(
            int(solved[f"{chapter}-{slot}"].get("s", 0))
            for slot in range(PUZZLES_PER_CHAPTER)
            if f"{chapter}-{slot}" in solved
        )

    def is_puzzle_unlocked(self, topic_id: str, chapter: int, slot: int) -> bool:
        ts = self.topic_state(topic_id)
        if chapter > int(ts["unlocked"]):
            return False
        if slot == 0:
            return True
        return f"{chapter}-{slot - 1}" in ts["solved"]

    def topic_progress_pct(self, topic_id: str) -> int:
        ts = self.topic_state(topic_id)
        cur_ch = int(ts["unlocked"])
        done_in_cur = self.chapter_solved_count(topic_id, cur_ch)
        return int(round((done_in_cur / PUZZLES_PER_CHAPTER) * 100))

    def record_word_result(
        self,
        topic_id: str,
        chapter: int,
        slot: int,
        word_entry: dict,
        won: bool,
        miss: int,
        used_hints: int,
    ) -> dict:
        """Kelime bulmacası sonucunu kaydeder; yıldız, seri bonusu ve bölüm ödülünü hesaplar."""
        self.ensure_daily()
        ts = self.topic_state(topic_id)
        stats = self.data["word"]["stats"]
        stats["attempts"] = int(stats.get("attempts", 0)) + 1

        result_info = {
            "stars": 0,
            "points": 0,
            "streak_bonus": 0,
            "streak": 0,
            "chapter_completed": False,
            "chapter_bonus_pts": 0,
            "chapter_bonus_hints": 0,
            "next_chapter": None,
            "messages": [],
        }

        if not won:
            stats["streak"] = 0
            self.data["win"] = 0
            self.save()
            return result_info

        # 3 yıldız hesaplama
        penalty = miss + used_hints
        if miss == 0 and used_hints == 0:
            stars = 3
        elif penalty <= 2:
            stars = 2
        else:
            stars = 1

        # Seri ve puan hesaplama
        stats["solved"] = int(stats.get("solved", 0)) + 1
        stats["streak"] = int(stats.get("streak", 0)) + 1
        stats["best_streak"] = max(int(stats.get("best_streak", 0)), stats["streak"])
        self.data["win"] = int(self.data.get("win", 0)) + 1
        self.data["best"] = max(int(self.data.get("best", 0)), self.data["win"])

        streak_bonus = min(stats["streak"], 10) * 25
        base_pts = stars * 100 + word_entry["len"] * 15 + word_entry["d"] * 25
        total_pts = base_pts + streak_bonus

        pkey = f"{chapter}-{slot}"
        old = ts["solved"].get(pkey)
        if old is None:
            ts["solved"][pkey] = {"s": stars, "p": total_pts, "m": miss, "u": used_hints}
            stats["points"] = int(stats.get("points", 0)) + total_pts
        else:
            new_s = max(int(old.get("s", 0)), stars)
            new_p = max(int(old.get("p", 0)), total_pts)
            delta_p = max(0, new_p - int(old.get("p", 0)))
            ts["solved"][pkey] = {
                "s": new_s,
                "p": new_p,
                "m": min(int(old.get("m", miss)), miss),
                "u": min(int(old.get("u", used_hints)), used_hints),
            }
            stats["points"] = int(stats.get("points", 0)) + delta_p + 25

        # Konu yıldız ve puan toplamını güncelle
        ts["stars"] = sum(int(v.get("s", 0)) for v in ts["solved"].values())
        chapter_bonus_sum = sum(
            500 + int(ch_k) * 100 for ch_k in ts["rewarded"].keys()
        )
        ts["score"] = (
            sum(int(v.get("p", 0)) for v in ts["solved"].values()) + chapter_bonus_sum
        )

        # Günlük görev ilerlemesi
        day = self.data["day"]
        day["w"] += 1
        day["s"] += stars
        if used_hints == 0:
            day["c"] += 1

        # 10/10 Bölüm tamamlama kontrolü
        ch_key = str(chapter)
        if (
            self.chapter_solved_count(topic_id, chapter) >= PUZZLES_PER_CHAPTER
            and not ts["rewarded"].get(ch_key)
        ):
            bonus_pts = 500 + chapter * 100
            bonus_hints = 3
            ts["rewarded"][ch_key] = 1
            ts["completed"] = len(ts["rewarded"])
            ts["unlocked"] = max(int(ts["unlocked"]), chapter + 1)
            ts["score"] += bonus_pts
            self.data["hint"] = int(self.data.get("hint", 0)) + bonus_hints
            stats["points"] = int(stats.get("points", 0)) + bonus_pts
            stats["chapters_done"] = sum(
                int(t_st.get("completed", 0))
                for t_st in self.data["word"]["topics"].values()
            )
            # Sonraki bölümü önceden hazırla
            self.ensure_chapter(topic_id, chapter + 1)
            result_info["chapter_completed"] = True
            result_info["chapter_bonus_pts"] = bonus_pts
            result_info["chapter_bonus_hints"] = bonus_hints
            result_info["next_chapter"] = chapter + 1

        stats["total_stars"] = self.word_stars()
        messages = self.collect_rewards()

        result_info["stars"] = stars
        result_info["points"] = total_pts
        result_info["streak_bonus"] = streak_bonus
        result_info["streak"] = stats["streak"]
        result_info["messages"] = messages

        self.save()
        return result_info


# ---------------------------------------------------------------------------
# Seviye Üretici (Kare Bulmacalar — Mevcut Sistem Aynen Korundu)
# ---------------------------------------------------------------------------
def build_grid_level(c: int, i: int) -> dict:
    seed = (c + 1) * 7919 + i * 104729

    def rnd(m: int) -> int:
        nonlocal seed
        seed = (seed * 48271) % 2147483647
        return seed % m

    n = 3 if i < 8 else (4 if i < 19 else 5)
    k = CATS[c][2]
    total = n * n
    m = min(2 + (i // 3), total - 2)
    goal = 1 if (i % 4 == 3) else 0

    if c == 4:
        kind = [[0, 1, 4][rnd(3)] for _ in range(total)]
    elif c == 3:
        kind = [0] * total
    else:
        kind = [c] * total

    def hit(p: int) -> list[int]:
        r, q = divmod(p, n)
        t = kind[p]
        out: list[int] = []
        for j in range(total):
            jr, jq = divmod(j, n)
            a, b = abs(jr - r), abs(jq - q)
            if t == 0 and (a + b <= 1):
                out.append(j)
            elif t == 1 and (a == b and a <= 1):
                out.append(j)
            elif t == 2 and (a == 0 or b == 0):
                out.append(j)
            elif t == 4 and (a == 0 and b <= 1):
                out.append(j)
        return out

    tries = 0
    st: list[int] = []
    sol: list[int] = []
    while True:
        st = [goal] * total
        sol = [0] * total
        ids = list(range(total))
        for _ in range(m):
            p = ids.pop(rnd(len(ids)))
            v = 1 + rnd(k - 1)
            sol[p] = (k - v) % k
            for _ in range(v):
                for j in hit(p):
                    st[j] = (st[j] + 1) % k
        tries += 1
        if (not all(v == goal for v in st)) or tries >= 20:
            break

    par = sum(sol)
    limit = par + max(3, math.ceil(par / 2))
    time_limit = 20 + par * 6 if (i % 5 == 4) else 0

    return {
        "c": c,
        "i": i,
        "n": n,
        "k": k,
        "goal": goal,
        "kind": kind,
        "hit": hit,
        "st": st,
        "sol": sol,
        "par": par,
        "limit": limit,
        "time": time_limit,
    }


def build_word_puzzle(topic_id: str, chapter: int, slot: int, entry: dict) -> dict:
    """Kelime bulmacası için deterministik harf tuş dizilimi oluşturur."""
    word = entry["w"]
    seed = (_deterministic_hash(f"{topic_id}:{chapter}:{slot}:{word}") % 2147483640) + 7

    def rnd(m: int) -> int:
        nonlocal seed
        seed = (seed * 48271) % 2147483647
        return seed % m

    pool = "AEİKLMNRSTUYÇĞÖŞ"
    extra_count = 4 if len(word) <= 6 else (3 if len(word) <= 10 else 2)
    letters = list(word)
    for _ in range(extra_count):
        letters.append(pool[rnd(len(pool))])
    for a in range(len(letters) - 1, 0, -1):
        b = rnd(a + 1)
        letters[a], letters[b] = letters[b], letters[a]

    return {
        "c": 5,
        "topic_id": topic_id,
        "chapter": chapter,
        "slot": slot,
        "entry": entry,
        "w": word,
        "clue": entry["c"],
        "diff": entry["d"],
        "L": letters,
        "pos": 0,
        "miss": 0,
        "used": 0,
        "over": False,
        "moves": 0,
        "left": 0,
        "time": 0,
    }


# ---------------------------------------------------------------------------
# Çizim Yardımcıları ve Özel Tkinter Bileşenleri
# ---------------------------------------------------------------------------
def draw_rounded_rect(
    canvas: tk.Canvas,
    x1: float,
    y1: float,
    x2: float,
    y2: float,
    r: float = 14,
    **kwargs,
) -> int:
    r = max(0.0, min(r, (x2 - x1) / 2, (y2 - y1) / 2))
    points = [
        x1 + r, y1,
        x2 - r, y1,
        x2, y1,
        x2, y1 + r,
        x2, y2 - r,
        x2, y2,
        x2 - r, y2,
        x1 + r, y2,
        x1, y2,
        x1, y2 - r,
        x1, y1 + r,
        x1, y1,
    ]
    return canvas.create_polygon(points, smooth=True, splinesteps=18, **kwargs)


def pick_font_family() -> str:
    if sys.platform == "win32":
        return "Segoe UI"
    if sys.platform == "darwin":
        return "SF Pro Rounded"
    return "DejaVu Sans"


FONT_FAMILY = pick_font_family()


class RoundedButton(tk.Canvas):
    """Gece feneri temasına uygun, 3B kenarlı yuvarlatılmış buton."""

    def __init__(
        self,
        parent: tk.Widget,
        text: str,
        command: Optional[Callable[[], None]] = None,
        *,
        subtitle: str = "",
        badge: str = "",
        primary: bool = False,
        disabled: bool = False,
        align: str = "center",
        height: int = 52,
        width: Optional[int] = None,
        radius: int = 16,
        font_size: int = 13,
        progress: Optional[float] = None,
        accent: str = THEME["lit"],
        bg_override: Optional[str] = None,
        edge_override: Optional[str] = None,
        fg_override: Optional[str] = None,
        sub_fg_override: Optional[str] = None,
        outline_override: Optional[str] = None,
    ) -> None:
        super().__init__(
            parent,
            height=height,
            width=width or 120,
            bg=THEME["bg"],
            highlightthickness=0,
            bd=0,
            cursor="arrow" if disabled else "hand2",
        )
        self._text = text
        self._subtitle = subtitle
        self._badge = badge
        self._command = command
        self._primary = primary
        self._disabled = disabled
        self._align = align
        self._radius = radius
        self._font_size = font_size
        self._progress = progress
        self._accent = accent
        self._bg_override = bg_override
        self._edge_override = edge_override
        self._fg_override = fg_override
        self._sub_fg_override = sub_fg_override
        self._outline_override = outline_override
        self._hovered = False
        self._pressed = False
        self._flash_color: Optional[str] = None

        self.bind("<Configure>", lambda _e: self.redraw())
        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)
        self.bind("<ButtonPress-1>", self._on_press)
        self.bind("<ButtonRelease-1>", self._on_release)

    def set_text(self, text: str, subtitle: Optional[str] = None) -> None:
        self._text = text
        if subtitle is not None:
            self._subtitle = subtitle
        self.redraw()

    def set_disabled(self, disabled: bool) -> None:
        self._disabled = disabled
        self.configure(cursor="arrow" if disabled else "hand2")
        self.redraw()

    def flash_bad(self) -> None:
        self._flash_color = THEME["bad"]
        self.redraw()
        self.after(280, self._clear_flash)

    def _clear_flash(self) -> None:
        self._flash_color = None
        if self.winfo_exists():
            self.redraw()

    def _on_enter(self, _e: tk.Event) -> None:
        if not self._disabled:
            self._hovered = True
            self.redraw()

    def _on_leave(self, _e: tk.Event) -> None:
        self._hovered = False
        self._pressed = False
        self.redraw()

    def _on_press(self, _e: tk.Event) -> None:
        if not self._disabled:
            self._pressed = True
            self.redraw()

    def _on_release(self, e: tk.Event) -> None:
        if self._disabled:
            return
        was_pressed = self._pressed
        self._pressed = False
        self.redraw()
        if was_pressed and 0 <= e.x <= self.winfo_width() and 0 <= e.y <= self.winfo_height():
            if self._command:
                self._command()

    def redraw(self) -> None:
        self.delete("all")
        w = max(self.winfo_width(), 20)
        h = max(self.winfo_height(), 20)
        edge_h = 4
        dy = 3 if self._pressed else 0

        if self._flash_color:
            fill = self._flash_color
            edge = THEME["bad_edge"]
            fg = THEME["ink"]
            sub_fg = THEME["ink"]
        elif self._disabled:
            fill = THEME["card_disabled"]
            edge = THEME["edge"]
            fg = "#59648a"
            sub_fg = "#495378"
        elif self._primary:
            fill = THEME["lit_hi"] if self._hovered else THEME["lit"]
            edge = THEME["lit_edge"]
            fg = THEME["ink_dark"]
            sub_fg = "#4a3918"
        else:
            base = self._bg_override or THEME["card"]
            fill = THEME["card_hover"] if (self._hovered and not self._bg_override) else base
            edge = self._edge_override or THEME["edge"]
            fg = self._fg_override or THEME["ink"]
            sub_fg = self._sub_fg_override or THEME["mut"]

        draw_rounded_rect(
            self, 1, 1 + edge_h, w - 1, h - 1, r=self._radius, fill=edge, outline=""
        )
        top = 1 + dy
        bottom = h - 1 - edge_h + dy
        outline_col = self._outline_override or ""
        draw_rounded_rect(
            self,
            1,
            top,
            w - 1,
            bottom,
            r=self._radius,
            fill=fill,
            outline=outline_col,
            width=2 if outline_col else 0,
        )

        if self._progress is not None:
            bar_h = 4
            pad_x = 12
            by1 = bottom - bar_h - 3
            by2 = bottom - 3
            self.create_rectangle(
                pad_x, by1, w - pad_x, by2, fill="#2e3b63", outline=""
            )
            frac = max(0.0, min(1.0, self._progress))
            if frac > 0:
                self.create_rectangle(
                    pad_x,
                    by1,
                    pad_x + (w - 2 * pad_x) * frac,
                    by2,
                    fill=self._accent,
                    outline="",
                )

        cy = (top + bottom) / 2 - (3 if self._progress is not None else 0)
        if self._align == "left":
            tx = 16
            anchor = "w"
        else:
            tx = w / 2
            anchor = "center"

        if self._subtitle:
            self.create_text(
                tx,
                cy - 10,
                text=self._text,
                fill=fg,
                anchor=anchor,
                font=(FONT_FAMILY, self._font_size, "bold"),
            )
            self.create_text(
                tx,
                cy + 11,
                text=self._subtitle,
                fill=sub_fg,
                anchor=anchor,
                font=(FONT_FAMILY, max(9, self._font_size - 3)),
            )
        else:
            self.create_text(
                tx,
                cy,
                text=self._text,
                fill=fg,
                anchor=anchor,
                font=(FONT_FAMILY, self._font_size, "bold"),
            )

        if self._badge:
            self.create_text(
                w - 14,
                cy - (10 if self._subtitle else 0),
                text=self._badge,
                fill=self._accent if not self._disabled else "#495378",
                anchor="e",
                font=(FONT_FAMILY, max(9, self._font_size - 2), "bold"),
            )


class LogoMark(tk.Canvas):
    """Ana menüdeki 3x3 ışıklı fener logosu."""

    def __init__(self, parent: tk.Widget) -> None:
        super().__init__(
            parent,
            width=102,
            height=102,
            bg=THEME["bg"],
            highlightthickness=0,
            bd=0,
        )
        size = 26
        gap = 7
        offset = 5
        lit_indices = {1, 3, 4, 5, 7}
        for idx in range(9):
            r, c = divmod(idx, 3)
            x1 = offset + c * (size + gap)
            y1 = offset + r * (size + gap)
            x2 = x1 + size
            y2 = y1 + size
            if idx in lit_indices:
                draw_rounded_rect(
                    self, x1 - 2, y1 - 2, x2 + 2, y2 + 2, r=9, fill=THEME["lit_glow"], outline=""
                )
                draw_rounded_rect(
                    self, x1, y1, x2, y2, r=8, fill=THEME["lit"], outline=""
                )
            else:
                draw_rounded_rect(
                    self, x1, y1, x2, y2, r=8, fill=THEME["card"], outline=""
                )


class PuzzleBoard(tk.Canvas):
    """3x3, 4x4 veya 5x5 kare bulmaca tahtası."""

    SYMBOLS = ["+", "×", "", "", "―"]

    def __init__(
        self,
        parent: tk.Widget,
        n: int,
        category: int,
        kind: list[int],
        on_tap: Callable[[int], None],
    ) -> None:
        super().__init__(
            parent,
            width=360,
            height=360,
            bg=THEME["bg"],
            highlightthickness=0,
            bd=0,
            cursor="hand2",
        )
        self.n = n
        self.category = category
        self.kind = kind
        self.on_tap = on_tap
        self.states = [0] * (n * n)
        self.hint_idx: Optional[int] = None
        self.hover_idx: Optional[int] = None
        self.anim_set: set[int] = set()
        self.tile_rects: list[tuple[float, float, float, float]] = []

        self.bind("<Configure>", lambda _e: self.redraw())
        self.bind("<Motion>", self._on_motion)
        self.bind("<Leave>", self._on_leave)
        self.bind("<Button-1>", self._on_click)

    def update_board(
        self,
        states: list[int],
        flipped: Optional[list[int]] = None,
        hint_idx: Optional[int] = None,
    ) -> None:
        self.states = list(states)
        if hint_idx is not None:
            self.hint_idx = hint_idx
        elif flipped:
            self.hint_idx = None

        if flipped:
            self.anim_set = set(flipped)
            self.redraw()
            self.after(140, self._end_anim)
        else:
            self.redraw()

    def set_hint(self, idx: int) -> None:
        self.hint_idx = idx
        self.redraw()

    def _end_anim(self) -> None:
        self.anim_set.clear()
        if self.winfo_exists():
            self.redraw()

    def _tile_at(self, x: int, y: int) -> Optional[int]:
        for idx, (x1, y1, x2, y2) in enumerate(self.tile_rects):
            if x1 <= x <= x2 and y1 <= y <= y2:
                return idx
        return None

    def _on_motion(self, e: tk.Event) -> None:
        idx = self._tile_at(e.x, e.y)
        if idx != self.hover_idx:
            self.hover_idx = idx
            self.redraw()

    def _on_leave(self, _e: tk.Event) -> None:
        if self.hover_idx is not None:
            self.hover_idx = None
            self.redraw()

    def _on_click(self, e: tk.Event) -> None:
        idx = self._tile_at(e.x, e.y)
        if idx is not None:
            self.on_tap(idx)

    def redraw(self) -> None:
        self.delete("all")
        w = max(self.winfo_width(), 200)
        h = max(self.winfo_height(), 200)
        side = min(w, h)
        pad = 8
        gap = 10 if self.n <= 4 else 8
        cell = (side - 2 * pad - gap * (self.n - 1)) / self.n
        ox = (w - side) / 2 + pad
        oy = (h - side) / 2 + pad
        rad = max(10.0, min(18.0, cell * 0.2))
        edge_h = 6 if self.n <= 4 else 5

        self.tile_rects = []
        for idx in range(self.n * self.n):
            r, c = divmod(idx, self.n)
            x1 = ox + c * (cell + gap)
            y1 = oy + r * (cell + gap)
            x2 = x1 + cell
            y2 = y1 + cell
            self.tile_rects.append((x1, y1, x2, y2))

            st = self.states[idx]
            anim_shrink = 4 if idx in self.anim_set else 0
            ax1 = x1 + anim_shrink
            ay1 = y1 + anim_shrink
            ax2 = x2 - anim_shrink
            ay2 = y2 - anim_shrink

            if st == 1:
                glow = THEME["lit_glow"]
                edge = THEME["lit_edge"]
                fill = THEME["lit_hi"] if idx == self.hover_idx else THEME["lit"]
                fg = THEME["ink_dark"]
            elif st == 2:
                glow = THEME["teal_glow"]
                edge = THEME["teal_edge"]
                fill = THEME["teal_hi"] if idx == self.hover_idx else THEME["teal"]
                fg = THEME["ink_dark"]
            else:
                glow = ""
                edge = THEME["edge"]
                fill = THEME["card_hover"] if idx == self.hover_idx else THEME["card"]
                fg = THEME["mut"]

            if glow:
                draw_rounded_rect(
                    self, ax1 - 3, ay1 - 3, ax2 + 3, ay2 + 3, r=rad + 3, fill=glow, outline=""
                )
            draw_rounded_rect(
                self, ax1, ay1 + edge_h, ax2, ay2, r=rad, fill=edge, outline=""
            )
            draw_rounded_rect(
                self, ax1, ay1, ax2, ay2 - edge_h, r=rad, fill=fill, outline=""
            )

            if idx == self.hint_idx:
                draw_rounded_rect(
                    self,
                    ax1 + 4,
                    ay1 + 4,
                    ax2 - 4,
                    ay2 - edge_h - 4,
                    r=max(6.0, rad - 4),
                    fill="",
                    outline=THEME["white"],
                    width=4,
                )

            if self.category == 4:
                sym = self.SYMBOLS[self.kind[idx]]
                if sym:
                    fs = int(max(16, cell * 0.36))
                    self.create_text(
                        (ax1 + ax2) / 2,
                        (ay1 + ay2 - edge_h) / 2,
                        text=sym,
                        fill=fg,
                        font=(FONT_FAMILY, fs, "bold"),
                    )


class ScrollableFrame(tk.Frame):
    """Fare tekerleği destekli kaydırılabilir içerik alanı."""

    def __init__(self, parent: tk.Widget) -> None:
        super().__init__(parent, bg=THEME["bg"])
        self.canvas = tk.Canvas(
            self, bg=THEME["bg"], highlightthickness=0, bd=0
        )
        self.inner = tk.Frame(self.canvas, bg=THEME["bg"])
        self.win_id = self.canvas.create_window((0, 0), window=self.inner, anchor="nw")
        self.canvas.pack(fill="both", expand=True)

        self.inner.bind(
            "<Configure>",
            lambda _e: self.canvas.configure(scrollregion=self.canvas.bbox("all")),
        )
        self.canvas.bind(
            "<Configure>",
            lambda e: self.canvas.itemconfigure(self.win_id, width=e.width),
        )
        self.canvas.bind_all("<MouseWheel>", self._on_mousewheel)
        self.canvas.bind_all("<Button-4>", self._on_linux_up)
        self.canvas.bind_all("<Button-5>", self._on_linux_down)

    def _can_scroll(self) -> bool:
        bbox = self.canvas.bbox("all")
        if not bbox:
            return False
        return (bbox[3] - bbox[1]) > self.canvas.winfo_height()

    def _on_mousewheel(self, e: tk.Event) -> None:
        if self.winfo_exists() and self._can_scroll():
            self.canvas.yview_scroll(int(-1 * (e.delta / 120)), "units")

    def _on_linux_up(self, _e: tk.Event) -> None:
        if self.winfo_exists() and self._can_scroll():
            self.canvas.yview_scroll(-1, "units")

    def _on_linux_down(self, _e: tk.Event) -> None:
        if self.winfo_exists() and self._can_scroll():
            self.canvas.yview_scroll(1, "units")


class RoadmapView(tk.Frame):
    """
    Tüm kategoriler için kıvrımlı gece feneri yol haritası.
    Tamamlanan bölümlerden sıradakine ışıklı geçiş animasyonu destekler.
    """

    WAVE = [0.26, 0.50, 0.74, 0.50]

    def __init__(
        self,
        parent: tk.Widget,
        nodes: list[dict],
        accent: str,
        *,
        transition: Optional[tuple[int, int]] = None,
        on_arrive: Optional[Callable[[], None]] = None,
        seed_key: str = "road",
    ) -> None:
        super().__init__(parent, bg=THEME["bg"])
        self.nodes = nodes
        self.accent = accent
        self.transition = transition
        self.on_arrive = on_arrive
        self.seed_key = seed_key

        self.hover_idx: Optional[int] = None
        self.positions: list[tuple[float, float]] = []
        self.radii: list[float] = []
        self.total_height = 400
        self.canvas_w = 400

        self.trans_t = 0.0 if transition else 1.0
        self.ripple_t = 0.0
        self.pulse_phase = 0.0
        self._anim_job: Optional[str] = None
        self._scrolled_once = False
        self._drag_y: Optional[int] = None

        self.canvas = tk.Canvas(
            self, bg=THEME["bg"], highlightthickness=0, bd=0, cursor="arrow"
        )
        self.canvas.pack(fill="both", expand=True)

        self.canvas.bind("<Configure>", self._on_configure)
        self.canvas.bind("<Motion>", self._on_motion)
        self.canvas.bind("<Leave>", self._on_leave)
        self.canvas.bind("<ButtonPress-1>", self._on_press)
        self.canvas.bind("<B1-Motion>", self._on_drag)
        self.canvas.bind("<ButtonRelease-1>", self._on_release)
        self.canvas.bind("<Destroy>", self._on_destroy)

        self.canvas.bind_all("<MouseWheel>", self._on_mousewheel)
        self.canvas.bind_all("<Button-4>", self._on_linux_up)
        self.canvas.bind_all("<Button-5>", self._on_linux_down)

        self._schedule_anim()

    @staticmethod
    def _cubic_pt(
        p0: tuple[float, float],
        p1: tuple[float, float],
        p2: tuple[float, float],
        p3: tuple[float, float],
        t: float,
    ) -> tuple[float, float]:
        u = 1.0 - t
        x = (
            u * u * u * p0[0]
            + 3 * u * u * t * p1[0]
            + 3 * u * t * t * p2[0]
            + t * t * t * p3[0]
        )
        y = (
            u * u * u * p0[1]
            + 3 * u * u * t * p1[1]
            + 3 * u * t * t * p2[1]
            + t * t * t * p3[1]
        )
        return x, y

    def _segment_points(
        self, a: tuple[float, float], b: tuple[float, float], max_t: float = 1.0, steps: int = 20
    ) -> list[float]:
        dy = b[1] - a[1]
        c1 = (a[0], a[1] + dy * 0.54)
        c2 = (b[0], b[1] - dy * 0.54)
        pts: list[float] = []
        n_steps = max(2, int(steps * max_t))
        for k in range(n_steps + 1):
            t = (k / n_steps) * max_t
            px, py = self._cubic_pt(a, c1, c2, b, t)
            pts.extend((px, py))
        return pts

    def _compute_layout(self, width: int) -> None:
        self.canvas_w = max(width, 280)
        y = 52.0
        self.positions = []
        self.radii = []
        for idx, node in enumerate(self.nodes):
            if node.get("milestone"):
                y += 30.0 if idx > 0 else 16.0
            is_gate = node.get("status") in ("gate_open", "gate_locked")
            if is_gate:
                x = self.canvas_w * 0.50
                r = 30.0
            else:
                frac = self.WAVE[idx % len(self.WAVE)]
                x = self.canvas_w * frac
                r = 28.0 if node.get("status") == "current" else 25.0
            self.positions.append((x, y))
            self.radii.append(r)
            y += 92.0
        self.total_height = max(int(y + 24), 320)
        self.canvas.configure(scrollregion=(0, 0, self.canvas_w, self.total_height))

    def _scroll_to_focus(self) -> None:
        if not self.positions:
            return
        focus_idx = 0
        if self.transition:
            focus_idx = min(self.transition[1], len(self.positions) - 1)
        else:
            for idx, node in enumerate(self.nodes):
                if node.get("status") in ("current", "gate_open"):
                    focus_idx = idx
                    break
            else:
                focus_idx = len(self.positions) - 1
        view_h = max(self.canvas.winfo_height(), 300)
        if self.total_height <= view_h:
            self.canvas.yview_moveto(0.0)
            return
        fy = self.positions[focus_idx][1]
        top_y = max(0.0, min(self.total_height - view_h, fy - view_h * 0.45))
        self.canvas.yview_moveto(top_y / self.total_height)

    def _on_configure(self, e: tk.Event) -> None:
        self._compute_layout(e.width)
        self.redraw()
        if not self._scrolled_once:
            self._scrolled_once = True
            self.after(20, self._scroll_to_focus)

    def _can_scroll(self) -> bool:
        return self.total_height > self.canvas.winfo_height()

    def _on_mousewheel(self, e: tk.Event) -> None:
        if self.winfo_exists() and self._can_scroll():
            self.canvas.yview_scroll(int(-1 * (e.delta / 120)), "units")

    def _on_linux_up(self, _e: tk.Event) -> None:
        if self.winfo_exists() and self._can_scroll():
            self.canvas.yview_scroll(-1, "units")

    def _on_linux_down(self, _e: tk.Event) -> None:
        if self.winfo_exists() and self._can_scroll():
            self.canvas.yview_scroll(1, "units")

    def _hit_node(self, cx: float, cy: float) -> Optional[int]:
        for idx, ((nx, ny), r) in enumerate(zip(self.positions, self.radii)):
            if math.hypot(cx - nx, cy - ny) <= r + 8:
                return idx
        return None

    def _on_motion(self, e: tk.Event) -> None:
        cx = self.canvas.canvasx(e.x)
        cy = self.canvas.canvasy(e.y)
        idx = self._hit_node(cx, cy)
        clickable = (
            idx is not None
            and self.nodes[idx].get("status") not in ("locked", "gate_locked")
            and self.nodes[idx].get("on_click") is not None
        )
        self.canvas.configure(cursor="hand2" if clickable else "arrow")
        if idx != self.hover_idx:
            self.hover_idx = idx
            self.redraw()

    def _on_leave(self, _e: tk.Event) -> None:
        if self.hover_idx is not None:
            self.hover_idx = None
            self.redraw()

    def _on_press(self, e: tk.Event) -> None:
        self._drag_y = e.y
        self._drag_moved = False

    def _on_drag(self, e: tk.Event) -> None:
        if self._drag_y is None or not self._can_scroll():
            return
        dy = e.y - self._drag_y
        if abs(dy) > 4:
            self._drag_moved = True
            self.canvas.yview_scroll(int(-dy / 3), "units")
            self._drag_y = e.y

    def _on_release(self, e: tk.Event) -> None:
        moved = getattr(self, "_drag_moved", False)
        self._drag_y = None
        if moved:
            return
        cx = self.canvas.canvasx(e.x)
        cy = self.canvas.canvasy(e.y)
        idx = self._hit_node(cx, cy)
        if idx is None:
            return
        node = self.nodes[idx]
        if node.get("status") in ("locked", "gate_locked"):
            return
        cb = node.get("on_click")
        if cb:
            cb()

    def _on_destroy(self, _e: tk.Event) -> None:
        if self._anim_job is not None:
            try:
                self.after_cancel(self._anim_job)
            except Exception:
                pass
            self._anim_job = None

    def _schedule_anim(self) -> None:
        if not self.winfo_exists():
            return
        self._anim_job = self.after(32, self._step_anim)

    def _step_anim(self) -> None:
        if not self.winfo_exists():
            return
        self.pulse_phase = (self.pulse_phase + 0.14) % (math.pi * 2)
        if self.transition and self.trans_t < 1.0:
            self.trans_t = min(1.0, self.trans_t + 0.045)
            if self.trans_t >= 1.0:
                self.ripple_t = 0.01
                if self.on_arrive:
                    self.on_arrive()
        elif self.ripple_t > 0.0:
            self.ripple_t += 0.06
            if self.ripple_t >= 1.0:
                self.ripple_t = 0.0
        self.redraw()
        self._schedule_anim()

    def redraw(self) -> None:
        if not self.positions:
            return
        cv = self.canvas
        cv.delete("all")
        w = self.canvas_w

        # Hafif gece yıldızları (arka plan dokusu)
        h0 = _deterministic_hash(self.seed_key)
        star_count = max(12, self.total_height // 45)
        for s_idx in range(star_count):
            sx = ((h0 + s_idx * 9781) % max(40, w - 24)) + 12
            sy = ((h0 // 7 + s_idx * 4999) % max(40, self.total_height - 24)) + 12
            sr = 1.2 if (s_idx % 3) else 2.0
            scol = "#263561" if (s_idx % 2) else "#31447a"
            cv.create_oval(sx - sr, sy - sr, sx + sr, sy + sr, fill=scol, outline="")

        # 1. Kıvrımlı yol segmentleri
        for idx in range(len(self.positions) - 1):
            a = self.positions[idx]
            b = self.positions[idx + 1]
            pts = self._segment_points(a, b, 1.0)
            # Koyu yol tabanı
            cv.create_line(
                *pts,
                fill="#192547",
                width=14,
                capstyle="round",
                joinstyle="round",
                smooth=True,
            )
            cv.create_line(
                *pts,
                fill="#293968",
                width=3,
                dash=(6, 7),
                capstyle="round",
                smooth=True,
            )

            # Işıklı segment mi?
            is_trans_seg = (
                self.transition is not None
                and self.transition[0] == idx
                and self.transition[1] == idx + 1
            )
            node_a_done = self.nodes[idx].get("status") == "done"
            node_b_open = self.nodes[idx + 1].get("status") not in ("locked", "gate_locked")

            if is_trans_seg:
                eased = 1 - pow(1 - self.trans_t, 3)
                if eased > 0.02:
                    lit_pts = self._segment_points(a, b, eased)
                    cv.create_line(
                        *lit_pts,
                        fill=THEME["lit_glow"],
                        width=12,
                        capstyle="round",
                        smooth=True,
                    )
                    cv.create_line(
                        *lit_pts,
                        fill=self.accent,
                        width=5,
                        capstyle="round",
                        smooth=True,
                    )
            elif node_a_done and node_b_open:
                cv.create_line(
                    *pts,
                    fill=THEME["lit_glow"],
                    width=11,
                    capstyle="round",
                    smooth=True,
                )
                cv.create_line(
                    *pts,
                    fill=self.accent,
                    width=4,
                    capstyle="round",
                    smooth=True,
                )

        # 2. Aşama başlıkları (milestone şeritleri)
        for idx, node in enumerate(self.nodes):
            ms = node.get("milestone")
            if not ms:
                continue
            _nx, ny = self.positions[idx]
            my = ny - 46
            cv.create_line(24, my, w - 24, my, fill="#22305c", width=1)
            pill_w = min(w - 60, max(130, len(ms) * 7 + 26))
            draw_rounded_rect(
                cv,
                w / 2 - pill_w / 2,
                my - 11,
                w / 2 + pill_w / 2,
                my + 11,
                r=10,
                fill="#192547",
                outline="#2f3f70",
                width=1,
            )
            cv.create_text(
                w / 2,
                my,
                text=ms,
                fill=THEME["mut"],
                font=(FONT_FAMILY, 9, "bold"),
            )

        # 3. Yol üzerindeki bölüm düğümleri
        pulse = 0.5 + 0.5 * math.sin(self.pulse_phase)
        for idx, (node, (nx, ny), r) in enumerate(
            zip(self.nodes, self.positions, self.radii)
        ):
            status = node.get("status", "locked")
            is_hover = idx == self.hover_idx and status not in ("locked", "gate_locked")
            is_dest_anim = (
                self.transition is not None
                and self.transition[1] == idx
                and self.trans_t < 1.0
            )

            # Aktif düğüm nefes alan ışık halkası
            if status in ("current", "gate_open") and not is_dest_anim:
                pr = r + 6 + pulse * 5
                cv.create_oval(
                    nx - pr,
                    ny - pr,
                    nx + pr,
                    ny + pr,
                    fill="",
                    outline=self.accent,
                    width=2,
                )

            # Varış dalgası (ripple)
            if (
                self.transition is not None
                and self.transition[1] == idx
                and self.ripple_t > 0.0
            ):
                rr = r + 6 + self.ripple_t * 28
                cv.create_oval(
                    nx - rr,
                    ny - rr,
                    nx + rr,
                    ny + rr,
                    fill="",
                    outline=THEME["lit"],
                    width=max(1, int(4 * (1 - self.ripple_t))),
                )

            # Düğüm renkleri
            if status == "done":
                edge_col = THEME["lit_edge"]
                fill_col = "#2b3b6e" if is_hover else "#22305c"
                ring_col = self.accent
                txt_col = THEME["ink"]
            elif status == "current":
                edge_col = THEME["lit_edge"]
                fill_col = THEME["lit_hi"] if is_hover else THEME["lit"]
                ring_col = THEME["white"]
                txt_col = THEME["ink_dark"]
            elif status == "gate_open":
                edge_col = THEME["lit_edge"]
                fill_col = THEME["lit_hi"] if is_hover else THEME["lit"]
                ring_col = THEME["white"]
                txt_col = THEME["ink_dark"]
            elif status == "unlocked":
                edge_col = THEME["edge"]
                fill_col = THEME["card_hover"] if is_hover else THEME["card"]
                ring_col = self.accent
                txt_col = THEME["ink"]
            else:
                edge_col = "#0d1429"
                fill_col = THEME["card_disabled"]
                ring_col = "#26335e"
                txt_col = "#59648a"

            # 3B alt gölge dairesi
            cv.create_oval(
                nx - r, ny - r + 5, nx + r, ny + r + 5, fill=edge_col, outline=""
            )
            # Ana madalyon
            cv.create_oval(
                nx - r,
                ny - r,
                nx + r,
                ny + r,
                fill=fill_col,
                outline=ring_col,
                width=3 if status in ("done", "current", "gate_open") else 2,
            )

            # İç metin / kilit
            if status in ("locked", "gate_locked"):
                cv.create_text(
                    nx,
                    ny - 5,
                    text="🔒",
                    fill="#59648a",
                    font=(FONT_FAMILY, 10),
                )
                cv.create_text(
                    nx,
                    ny + 10,
                    text=node.get("label", ""),
                    fill="#59648a",
                    font=(FONT_FAMILY, 9, "bold"),
                )
            else:
                cv.create_text(
                    nx,
                    ny,
                    text=node.get("label", ""),
                    fill=txt_col,
                    font=(FONT_FAMILY, 14 if status != "gate_open" else 15, "bold"),
                )

            # Düğüm altı yıldızlar veya bilgi etiketi
            stars = int(node.get("stars", 0))
            sub = node.get("sub", "")
            if status == "done" and stars > 0:
                st_str = "★" * stars + "☆" * (3 - stars)
                cv.create_text(
                    nx,
                    ny + r + 15,
                    text=st_str,
                    fill=THEME["lit"],
                    font=(FONT_FAMILY, 11, "bold"),
                )
            elif sub:
                sub_col = (
                    self.accent
                    if status in ("current", "gate_open", "unlocked")
                    else "#546089"
                )
                cv.create_text(
                    nx,
                    ny + r + 14,
                    text=sub,
                    fill=sub_col,
                    font=(FONT_FAMILY, 9, "bold" if status in ("current", "gate_open") else "normal"),
                )

            # Yan bilgi rozeti (aktif veya kapı düğümü için)
            side_tag = node.get("tag", "")
            if side_tag and status in ("current", "gate_open", "done"):
                on_left = nx > w * 0.58
                tx = nx - r - 12 if on_left else nx + r + 12
                anchor = "e" if on_left else "w"
                tag_col = THEME["lit"] if status in ("current", "gate_open") else THEME["mut"]
                cv.create_text(
                    tx,
                    ny,
                    text=side_tag,
                    fill=tag_col,
                    anchor=anchor,
                    font=(FONT_FAMILY, 9, "bold"),
                )

        # 4. Geçiş anında yol üzerinde kayan ışıklı fener küresi
        if self.transition and self.trans_t < 1.0:
            i_from, i_to = self.transition
            if 0 <= i_from < len(self.positions) and 0 <= i_to < len(self.positions):
                a = self.positions[i_from]
                b = self.positions[i_to]
                dy = b[1] - a[1]
                eased = 1 - pow(1 - self.trans_t, 3)
                ox, oy = self._cubic_pt(
                    a, (a[0], a[1] + dy * 0.54), (b[0], b[1] - dy * 0.54), b, eased
                )
                cv.create_oval(
                    ox - 16, oy - 16, ox + 16, oy + 16, fill=THEME["lit_glow"], outline=""
                )
                cv.create_oval(
                    ox - 9, oy - 9, ox + 9, oy + 9, fill=THEME["lit"], outline=THEME["white"], width=2
                )


# ---------------------------------------------------------------------------
# Ana Uygulama
# ---------------------------------------------------------------------------
class IsilApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Işıl — Bulmaca")
        self.root.configure(bg=THEME["bg"])
        self.root.minsize(400, 680)

        w, h = 460, 790
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        x = max(0, (sw - w) // 2)
        y = max(0, (sh - h) // 2 - 20)
        self.root.geometry(f"{w}x{h}+{x}+{y}")

        self.state = GameState()
        self.sound = SoundPlayer()
        self.token = 0
        self.timer_job: Optional[str] = None
        self.game: Optional[dict] = None
        self.back_action: Optional[Callable[[], None]] = None

        self.container = tk.Frame(self.root, bg=THEME["bg"])
        self.container.pack(fill="both", expand=True, padx=18, pady=18)

        self.root.bind("<Escape>", self._on_escape)
        self.root.bind("<Control-z>", self._on_ctrl_z)
        self.root.bind("<Key>", self._on_key)

        self.show_menu()

    # -- Yardımcılar --
    def _clear_screen(self, back_action: Optional[Callable[[], None]] = None) -> None:
        if self.timer_job is not None:
            try:
                self.root.after_cancel(self.timer_job)
            except Exception:
                pass
            self.timer_job = None
        self.token += 1
        self.back_action = back_action
        self.game = None
        self.root.unbind_all("<MouseWheel>")
        self.root.unbind_all("<Button-4>")
        self.root.unbind_all("<Button-5>")
        for child in self.container.winfo_children():
            child.destroy()

    def _beep(self, freq: float, dur: float = 0.08, delay_ms: int = 0) -> None:
        enabled = bool(self.state.data.get("snd", 1))
        if not enabled:
            return
        if delay_ms <= 0:
            self.sound.play(True, freq, dur)
        else:
            self.root.after(delay_ms, lambda: self.sound.play(True, freq, dur))

    def _header(
        self,
        title: str,
        back_fn: Callable[[], None],
        right_text: str = "",
        right_fn: Optional[Callable[[], None]] = None,
    ) -> tk.Frame:
        row = tk.Frame(self.container, bg=THEME["bg"])
        row.pack(fill="x", pady=(0, 12))
        back_btn = RoundedButton(
            row, "‹", back_fn, width=46, height=42, radius=14, font_size=18
        )
        back_btn.pack(side="left", padx=(0, 10))
        lbl = tk.Label(
            row,
            text=title,
            bg=THEME["bg"],
            fg=THEME["ink"],
            font=(FONT_FAMILY, 18, "bold"),
            anchor="w",
        )
        lbl.pack(side="left", fill="x", expand=True)
        if right_text and right_fn:
            rbtn = RoundedButton(
                row,
                right_text,
                right_fn,
                width=108,
                height=38,
                radius=12,
                font_size=10,
            )
            rbtn.pack(side="right", padx=(8, 0))
        return row

    def _card_frame(
        self,
        parent: tk.Widget,
        *,
        done: bool = False,
        accent: Optional[str] = None,
        pady: tuple[int, int] = (0, 8),
    ) -> tk.Frame:
        border_col = accent if accent else (THEME["teal"] if done else THEME["border"])
        outer = tk.Frame(parent, bg=border_col, highlightthickness=0, bd=0)
        outer.pack(fill="x", pady=pady)
        pad_l = 4 if (done or accent) else 1
        inner = tk.Frame(outer, bg=THEME["card"], padx=14, pady=10)
        inner.pack(fill="both", expand=True, padx=(pad_l, 1), pady=1)
        return inner

    def _pill(
        self, parent: tk.Widget, text: str, fg: str = THEME["ink"], bg: str = THEME["card"]
    ) -> tk.Label:
        lbl = tk.Label(
            parent,
            text=text,
            bg=bg,
            fg=fg,
            font=(FONT_FAMILY, 9, "bold"),
            padx=8,
            pady=3,
        )
        lbl.pack(side="left", padx=(0, 6))
        return lbl

    # -- Klavye Kısayolları --
    def _on_escape(self, _e: tk.Event) -> None:
        if self.back_action:
            self.back_action()

    def _on_ctrl_z(self, _e: tk.Event) -> None:
        if self.game and self.game.get("c", -1) < 5:
            self._undo_grid()

    def _on_key(self, e: tk.Event) -> None:
        if not self.game or self.game.get("over"):
            return
        ch = e.char
        if not ch:
            return
        if self.game.get("c") == 5:
            up = tr_upper(ch)
            if up in TR_ALPHABET:
                self._tap_word_char(up)
        else:
            low = ch.lower()
            if low == "h":
                self._hint_grid()
            elif low == "r":
                self.play_level(self.game["c"], self.game["i"])

    # ------------------------------------------------------------------
    # Ekran 1: Ana Menü
    # ------------------------------------------------------------------
    def show_menu(self) -> None:
        self.state.ensure_daily()
        self._clear_screen(back_action=None)

        tk.Frame(self.container, bg=THEME["bg"], height=20).pack()

        LogoMark(self.container).pack(pady=(6, 4))

        tk.Label(
            self.container,
            text="Işıl",
            bg=THEME["bg"],
            fg=THEME["lit"],
            font=(FONT_FAMILY, 42, "bold"),
        ).pack()

        tk.Label(
            self.container,
            text="Karelere dokun, kelimeleri çöz, ışığı yak.",
            bg=THEME["bg"],
            fg=THEME["mut"],
            font=(FONT_FAMILY, 11),
        ).pack(pady=(2, 10))

        stats_txt = (
            f"★ {self.state.stars()} yıldız   •   Puan: {self.state.score()}\n"
            f"{self.state.data['streak']} günlük seri   •   {self.state.data['hint']} ipucu"
        )
        tk.Label(
            self.container,
            text=stats_txt,
            bg=THEME["bg"],
            fg=THEME["mut"],
            font=(FONT_FAMILY, 11),
            justify="center",
        ).pack(pady=(0, 12))

        tk.Frame(self.container, bg=THEME["bg"]).pack(fill="both", expand=True)

        RoundedButton(
            self.container,
            "Oyna",
            self.resume_game,
            primary=True,
            height=56,
            font_size=15,
        ).pack(fill="x", pady=(0, 10))

        RoundedButton(
            self.container,
            "Kategoriler",
            self.show_categories,
            height=52,
        ).pack(fill="x", pady=(0, 10))

        RoundedButton(
            self.container,
            "Kelime Bulmacası (8 Konu)",
            self.show_word_topics,
            height=52,
            accent=THEME["teal"],
            outline_override=THEME["teal_edge"],
        ).pack(fill="x", pady=(0, 10))

        RoundedButton(
            self.container,
            "Görevler ve başarımlar",
            self.show_tasks,
            height=50,
        ).pack(fill="x", pady=(0, 10))

        snd_label = "Ses: açık" if self.state.data.get("snd", 1) else "Ses: kapalı"
        RoundedButton(
            self.container,
            snd_label,
            self._toggle_sound,
            height=48,
        ).pack(fill="x")

    def _toggle_sound(self) -> None:
        self.state.data["snd"] = 0 if self.state.data.get("snd", 1) else 1
        self.state.save()
        if self.state.data["snd"]:
            self._beep(520, 0.07)
        self.show_menu()

    def resume_game(self) -> None:
        for c in range(4, -1, -1):
            if self.state.cat_open(c):
                for i in range(LEVELS_PER_CAT):
                    if f"{c}-{i}" not in self.state.data["lv"]:
                        self.play_level(c, i)
                        return
        self.show_categories()

    # ------------------------------------------------------------------
    # Ekran 2: Kategoriler (5 Kare Bulmaca + Yeni 8 Konulu Kelime)
    # ------------------------------------------------------------------
    def show_categories(self) -> None:
        self._clear_screen(back_action=self.show_menu)
        self._header("Kategoriler", self.show_menu)

        scroll = ScrollableFrame(self.container)
        scroll.pack(fill="both", expand=True)

        for c, (name, desc, _k) in enumerate(CATS):
            is_open = self.state.cat_open(c)
            done_cnt = self.state.count(c)
            if c == 5:
                ch_done = int(self.state.data["word"]["stats"].get("chapters_done", 0))
                title = f"{name} ({done_cnt} bulmaca)"
                subtitle = f"8 konu, sonsuz bölüm • {ch_done} bölüm tamamlandı"
                prog = min(1.0, (done_cnt % 10) / 10 if done_cnt > 0 else 0.0)
                cmd: Callable[[], None] = self.show_word_topics
            else:
                title = f"{name} ({done_cnt}/{LEVELS_PER_CAT})"
                subtitle = desc if is_open else f"Önceki kategoride {NEED} bölüm bitir"
                prog = done_cnt / LEVELS_PER_CAT
                cmd = lambda idx=c: self.show_levels(idx)

            btn = RoundedButton(
                scroll.inner,
                title,
                command=cmd,
                subtitle=subtitle,
                disabled=not is_open,
                align="left",
                height=72,
                font_size=13,
                progress=prog,
                accent=CAT_ACCENTS[c],
            )
            btn.pack(fill="x", pady=(0, 10))

    # ------------------------------------------------------------------
    # Ekran 3: Yol Haritası — Kare Bulmacalar (0..4)
    # ------------------------------------------------------------------
    def show_levels(
        self, c: int, transition: Optional[tuple[int, int]] = None
    ) -> None:
        if c == 5:
            self.show_word_topics()
            return
        self._clear_screen(back_action=self.show_categories)
        self._header(CATS[c][0], self.show_categories)

        accent = CAT_ACCENTS[c]
        done_cnt = self.state.count(c)
        cat_stars = sum(
            int(v.get("s", 0))
            for k, v in self.state.data["lv"].items()
            if k.startswith(f"{c}-")
        )

        # Üst özet kartı
        info = self._card_frame(self.container, accent=accent, pady=(0, 8))
        top_r = tk.Frame(info, bg=THEME["card"])
        top_r.pack(fill="x")
        tk.Label(
            top_r,
            text=f"Yol Haritası  •  {done_cnt}/{LEVELS_PER_CAT} Bölüm",
            bg=THEME["card"],
            fg=THEME["ink"],
            font=(FONT_FAMILY, 11, "bold"),
            anchor="w",
        ).pack(side="left")
        tk.Label(
            top_r,
            text=f"★ {cat_stars}/{LEVELS_PER_CAT * 3}",
            bg=THEME["card"],
            fg=THEME["lit"],
            font=(FONT_FAMILY, 11, "bold"),
            anchor="e",
        ).pack(side="right")
        tk.Label(
            info,
            text=CATS[c][1],
            bg=THEME["card"],
            fg=THEME["mut"],
            font=(FONT_FAMILY, 9),
            anchor="w",
        ).pack(fill="x", pady=(2, 0))

        # 30 bölüm + final kapısı yol düğümleri
        milestones = {
            0: "🌱 Kolay • 3×3 Tahta",
            8: "✨ Orta • 4×4 Tahta",
            19: "🔥 Zor & Usta • 5×5 Tahta",
        }
        nodes: list[dict] = []
        next_level: Optional[int] = None
        for i in range(LEVELS_PER_CAT):
            rec = self.state.data["lv"].get(f"{c}-{i}")
            unlocked = (i == 0) or (f"{c}-{i - 1}" in self.state.data["lv"])
            is_timed = (i % 5 == 4)
            size_lbl = "3×3" if i < 8 else ("4×4" if i < 19 else "5×5")
            if rec:
                status = "done"
                stars = int(rec["s"])
                sub = ""
                tag = "⏱" if is_timed else ""
            elif unlocked:
                if next_level is None:
                    next_level = i
                    status = "current"
                    tag = "◀ Sıradaki" if (i % 4 == 2) else "Sıradaki ▶"
                else:
                    status = "unlocked"
                    tag = ""
                stars = 0
                sub = f"{size_lbl} ⏱" if is_timed else size_lbl
            else:
                status = "locked"
                stars = 0
                sub = "⏱ Süreli" if is_timed else "Kilitli"
                tag = ""

            nodes.append(
                {
                    "label": str(i + 1),
                    "status": status,
                    "stars": stars,
                    "sub": sub,
                    "tag": tag,
                    "milestone": milestones.get(i),
                    "on_click": (lambda cat=c, lv=i: self.play_level(cat, lv)),
                }
            )

        # Son kategori kapısı
        all_done = done_cnt >= LEVELS_PER_CAT
        next_cat_open = c < 4 and self.state.cat_open(c + 1)
        gate_label = "🏆"
        gate_sub = (
            f"{CATS[c + 1][0]} Yoluna Geç →"
            if (all_done and next_cat_open)
            else ("Kategori Tamamlandı!" if all_done else "30. Bölüm Finali")
        )
        nodes.append(
            {
                "label": gate_label,
                "status": "gate_open" if all_done else "gate_locked",
                "stars": 0,
                "sub": gate_sub,
                "tag": "FİNAL" if all_done else "",
                "milestone": "🏆 Kategori Finali",
                "on_click": (
                    (lambda: self.show_levels(c + 1))
                    if (all_done and next_cat_open)
                    else self.show_categories
                ),
            }
        )

        road = RoadmapView(
            self.container,
            nodes,
            accent=accent,
            transition=transition,
            on_arrive=lambda: self._beep(880, 0.09),
            seed_key=f"grid-{c}",
        )
        road.pack(fill="both", expand=True, pady=(0, 8))

        if next_level is not None:
            RoundedButton(
                self.container,
                f"Bölüm {next_level + 1}'i Oyna",
                command=(lambda cat=c, lv=next_level: self.play_level(cat, lv)),
                primary=True,
                height=52,
                font_size=14,
            ).pack(fill="x")
        elif next_cat_open:
            RoundedButton(
                self.container,
                f"{CATS[c + 1][0]} Yoluna Geç →",
                command=(lambda: self.show_levels(c + 1)),
                primary=True,
                height=52,
                font_size=14,
            ).pack(fill="x")

    # ------------------------------------------------------------------
    # Ekran 4: Kare Bulmaca Oynanışı (Mevcut Mekanik Aynen Korundu)
    # ------------------------------------------------------------------
    def play_level(self, c: int, i: int) -> None:
        if c == 5:
            self.show_word_topics()
            return

        level = build_grid_level(c, i)
        self._clear_screen(back_action=lambda: self.show_levels(c))
        self.game = {
            **level,
            "moves": 0,
            "hist": [],
            "used": 0,
            "over": False,
            "left": level["time"],
        }

        self._header(f"{CATS[c][0]} {i + 1}", lambda: self.show_levels(c))

        diff = ["Kolay", "Orta", "Zor", "Usta"][min(3, i // 8)]
        goal_txt = "sarı" if level["goal"] else "sönük"
        tk.Label(
            self.container,
            text=f"Hedef: tüm kareler {goal_txt}.  {diff} seviye.\n3 yıldız: en fazla {level['par']} hamle.",
            bg=THEME["bg"],
            fg=THEME["mut"],
            font=(FONT_FAMILY, 10),
            justify="left",
            anchor="w",
        ).pack(fill="x", pady=(0, 8))

        info_row = tk.Frame(self.container, bg=THEME["bg"])
        info_row.pack(fill="x", pady=(0, 6))
        self.mv_lbl = tk.Label(
            info_row,
            text="",
            bg=THEME["bg"],
            fg=THEME["ink"],
            font=(FONT_FAMILY, 11, "bold"),
            anchor="w",
        )
        self.mv_lbl.pack(side="left")
        self.tm_lbl = tk.Label(
            info_row,
            text="",
            bg=THEME["bg"],
            fg=THEME["lit"],
            font=(FONT_FAMILY, 11, "bold"),
            anchor="e",
        )
        self.tm_lbl.pack(side="right")

        board_wrap = tk.Frame(self.container, bg=THEME["bg"])
        board_wrap.pack(fill="both", expand=True, pady=6)
        self.board = PuzzleBoard(
            board_wrap,
            n=level["n"],
            category=c,
            kind=level["kind"],
            on_tap=self._tap_grid,
        )
        self.board.pack(fill="both", expand=True)

        tk.Label(
            self.container,
            text=f"{CATS[c][1]}.",
            bg=THEME["bg"],
            fg=THEME["mut"],
            font=(FONT_FAMILY, 10),
            justify="center",
        ).pack(fill="x", pady=(4, 10))

        ctrl_row = tk.Frame(self.container, bg=THEME["bg"])
        ctrl_row.pack(fill="x")
        for col in range(3):
            ctrl_row.columnconfigure(col, weight=1, uniform="ctrl")

        RoundedButton(
            ctrl_row, "Geri al", self._undo_grid, height=48, font_size=11
        ).grid(row=0, column=0, sticky="ew", padx=(0, 5))

        self.hint_btn = RoundedButton(
            ctrl_row,
            f"İpucu ({self.state.data['hint']})",
            self._hint_grid,
            height=48,
            font_size=11,
        )
        self.hint_btn.grid(row=0, column=1, sticky="ew", padx=5)

        RoundedButton(
            ctrl_row,
            "Yenile",
            lambda: self.play_level(c, i),
            height=48,
            font_size=11,
        ).grid(row=0, column=2, sticky="ew", padx=(5, 0))

        self._draw_grid()
        if level["time"]:
            self._tick_timer(self.token)

    def _tick_timer(self, my_token: int) -> None:
        if my_token != self.token or not self.game or self.game["over"]:
            return
        self.timer_job = self.root.after(1000, lambda: self._on_timer(my_token))

    def _on_timer(self, my_token: int) -> None:
        if my_token != self.token or not self.game or self.game["over"]:
            return
        self.game["left"] -= 1
        self._draw_grid()
        if self.game["left"] <= 0:
            self._end_grid_game(False)
        else:
            self._tick_timer(my_token)

    def _draw_grid(self, flipped: Optional[list[int]] = None) -> None:
        if not self.game:
            return
        g = self.game
        self.board.update_board(g["st"], flipped=flipped)
        self.mv_lbl.configure(text=f"Kalan hamle: {g['limit'] - g['moves']}")
        self.tm_lbl.configure(text=f"Süre: {g['left']} sn" if g["time"] else "")

    def _apply_grid(self, p: int, v: int) -> None:
        assert self.game is not None
        g = self.game
        affected = g["hit"](p)
        for j in affected:
            g["st"][j] = (g["st"][j] + v) % g["k"]
        g["sol"][p] = (g["sol"][p] + g["k"] - v) % g["k"]
        self._draw_grid(flipped=affected)

    def _tap_grid(self, p: int) -> None:
        if not self.game or self.game["over"]:
            return
        g = self.game
        g["moves"] += 1
        g["hist"].append(p)
        self._apply_grid(p, 1)
        self._beep(300 + p * 18, 0.07)
        if all(v == g["goal"] for v in g["st"]):
            self._end_grid_game(True)
        elif g["moves"] >= g["limit"]:
            self._end_grid_game(False)

    def _undo_grid(self) -> None:
        if not self.game or self.game["over"] or not self.game["hist"]:
            return
        g = self.game
        g["used"] = 1
        g["moves"] -= 1
        self._apply_grid(g["hist"].pop(), g["k"] - 1)
        self._beep(220, 0.07)

    def _hint_grid(self) -> None:
        if not self.game or self.game["over"]:
            return
        g = self.game
        p = next((idx for idx, val in enumerate(g["sol"]) if val), -1)
        if p < 0 or self.state.data["hint"] <= 0:
            return
        if self.board.hint_idx == p:
            return
        self.state.data["hint"] -= 1
        g["used"] = 1
        self.state.save()
        self.board.set_hint(p)
        self.hint_btn.set_text(f"İpucu ({self.state.data['hint']})")
        self._beep(880, 0.08)

    def _end_grid_game(self, won: bool) -> None:
        assert self.game is not None
        g = self.game
        g["over"] = True
        if self.timer_job is not None:
            try:
                self.root.after_cancel(self.timer_job)
            except Exception:
                pass
            self.timer_job = None

        self.state.ensure_daily()
        my_token = self.token
        stars_earned = 0
        points_earned = 0
        messages: list[str] = []

        if won:
            if g["moves"] <= g["par"]:
                stars_earned = 3
            elif g["moves"] <= g["par"] + 2:
                stars_earned = 2
            else:
                stars_earned = 1

            self.state.data["win"] = int(self.state.data.get("win", 0)) + 1
            self.state.data["best"] = max(
                int(self.state.data.get("best", 0)), self.state.data["win"]
            )
            bonus_part = (g["limit"] - g["moves"]) * 10 + (g["left"] * 5 if g["time"] else 0)
            points_earned = (
                stars_earned * 100
                + bonus_part
                + min(self.state.data["win"], 10) * 20
            )
            key = f"{g['c']}-{g['i']}"
            old = self.state.data["lv"].get(key, {"s": 0, "p": 0})
            self.state.data["lv"][key] = {
                "s": max(int(old.get("s", 0)), stars_earned),
                "p": max(int(old.get("p", 0)), points_earned),
            }
            day = self.state.data["day"]
            day["w"] += 1
            day["s"] += stars_earned
            if not g["used"]:
                day["c"] += 1
            messages = self.state.collect_rewards()
            for idx, freq in enumerate((523, 659, 784, 1047)):
                self._beep(freq, 0.16, delay_ms=idx * 90)
        else:
            self.state.data["win"] = 0
            self._beep(160, 0.28)

        self.state.save()
        snapshot = dict(g)
        self.root.after(
            520,
            lambda: self._show_grid_result(
                my_token, snapshot, won, stars_earned, points_earned, messages
            ),
        )

    def _show_grid_result(
        self,
        expected_token: int,
        g: dict,
        won: bool,
        stars_earned: int,
        points_earned: int,
        messages: list[str],
    ) -> None:
        if expected_token != self.token:
            return
        c, i = g["c"], g["i"]
        self._clear_screen(back_action=lambda: self.show_levels(c))

        tk.Frame(self.container, bg=THEME["bg"]).pack(fill="both", expand=True)

        if won:
            heading = "Bölüm tamam"
        elif g["time"] and g["left"] <= 0:
            heading = "Süre doldu"
        else:
            heading = "Hamle bitti"

        tk.Label(
            self.container,
            text=heading,
            bg=THEME["bg"],
            fg=THEME["ink"],
            font=(FONT_FAMILY, 24, "bold"),
        ).pack(pady=(0, 8))

        if won:
            star_str = " ".join("★" if j < stars_earned else "☆" for j in range(3))
            tk.Label(
                self.container,
                text=star_str,
                bg=THEME["bg"],
                fg=THEME["lit"],
                font=(FONT_FAMILY, 40, "bold"),
            ).pack(pady=(0, 8))
            tk.Label(
                self.container,
                text=f"{g['moves']} hamle, {points_earned} puan\nKazanma serisi: {self.state.data['win']}",
                bg=THEME["bg"],
                fg=THEME["mut"],
                font=(FONT_FAMILY, 11),
                justify="center",
            ).pack(pady=(0, 12))
            for msg in messages:
                card = self._card_frame(self.container, done=True, pady=(0, 8))
                tk.Label(
                    card,
                    text=msg,
                    bg=THEME["card"],
                    fg=THEME["ink"],
                    font=(FONT_FAMILY, 10, "bold"),
                    anchor="w",
                    wraplength=360,
                    justify="left",
                ).pack(fill="x")
        else:
            tk.Label(
                self.container,
                text="Kenar ve köşelerden başlayıp kalan deseni oku.",
                bg=THEME["bg"],
                fg=THEME["mut"],
                font=(FONT_FAMILY, 11),
                wraplength=360,
                justify="center",
            ).pack(pady=(0, 12))

        tk.Frame(self.container, bg=THEME["bg"]).pack(fill="both", expand=True)

        if won:
            next_idx = i + 1 if i < LEVELS_PER_CAT - 1 else LEVELS_PER_CAT
            RoundedButton(
                self.container,
                f"Yolda İlerle → (Bölüm {i + 2})" if i < LEVELS_PER_CAT - 1 else "Yolda Finali Gör 🏆",
                command=(lambda: self.show_levels(c, transition=(i, next_idx))),
                primary=True,
                height=54,
                font_size=14,
            ).pack(fill="x", pady=(0, 10))

            if i < LEVELS_PER_CAT - 1:
                RoundedButton(
                    self.container,
                    f"Hemen Oyna (Bölüm {i + 2})",
                    command=(lambda: self.play_level(c, i + 1)),
                    height=48,
                    font_size=12,
                ).pack(fill="x", pady=(0, 8))

        RoundedButton(
            self.container,
            "Tekrar oyna",
            lambda: self.play_level(c, i),
            primary=not won,
            height=48,
        ).pack(fill="x", pady=(0, 8))

        RoundedButton(
            self.container,
            "Yol Haritası",
            lambda: self.show_levels(c),
            height=46,
        ).pack(fill="x")

    # ==================================================================
    # YENİ KELİME BULMACASI SİSTEMİ (8 Konu • Sonsuz Bölüm • Dinamik Zorluk)
    # ==================================================================

    # -- Ekran W1: 8 Konu Seçim Ekranı --
    def show_word_topics(self) -> None:
        self.state.ensure_daily()
        self._clear_screen(back_action=self.show_categories)
        self._header(
            "Kelime Konuları",
            self.show_categories,
            right_text="İstatistikler",
            right_fn=self.show_word_stats,
        )

        # Özet bilgi şeridi
        wstats = self.state.data["word"]["stats"]
        att = int(wstats.get("attempts", 0))
        sol = int(wstats.get("solved", 0))
        acc = int(round((sol / att) * 100)) if att > 0 else 100
        summary_card = self._card_frame(self.container, accent=THEME["lit"], pady=(0, 10))
        tk.Label(
            summary_card,
            text=(
                f"★ {self.state.word_stars()} Yıldız   •   "
                f"{wstats.get('points', 0)} Puan   •   "
                f"Seri: {wstats.get('streak', 0)}"
            ),
            bg=THEME["card"],
            fg=THEME["ink"],
            font=(FONT_FAMILY, 10, "bold"),
            anchor="w",
        ).pack(fill="x")
        tk.Label(
            summary_card,
            text=f"{sol} bulmaca çözüldü  •  Doğruluk %{acc}  •  İpucu: {self.state.data['hint']}",
            bg=THEME["card"],
            fg=THEME["mut"],
            font=(FONT_FAMILY, 9),
            anchor="w",
        ).pack(fill="x", pady=(2, 0))

        scroll = ScrollableFrame(self.container)
        scroll.pack(fill="both", expand=True)

        for topic in WORD_TOPICS:
            tid = topic["id"]
            ts = self.state.topic_state(tid)
            unlocked_ch = int(ts["unlocked"])
            completed_ch = int(ts["completed"])
            pct = self.state.topic_progress_pct(tid)
            solved_in_ch = self.state.chapter_solved_count(tid, unlocked_ch)

            btn = RoundedButton(
                scroll.inner,
                f"{topic['icon']}  {topic['name']}",
                command=(lambda t_id=tid, ch=unlocked_ch: self.show_word_chapter(t_id, ch)),
                subtitle=(
                    f"Bölüm {unlocked_ch} ({solved_in_ch}/10) • "
                    f"{completed_ch} bölüm bitti • ★ {ts['stars']} • {ts['score']} p"
                ),
                badge=f"%{pct}",
                align="left",
                height=74,
                font_size=13,
                progress=solved_in_ch / PUZZLES_PER_CHAPTER,
                accent=topic["accent"],
            )
            btn.pack(fill="x", pady=(0, 9))

    # -- Ekran W2: Konu İçindeki Ana Bölüm Yol Haritası (10 Bulmaca + Sonraki Bölüm Kapısı) --
    def show_word_chapter(
        self,
        topic_id: str,
        chapter: Optional[int] = None,
        transition: Optional[tuple[int, int]] = None,
    ) -> None:
        topic = WORD_TOPICS_BY_ID[topic_id]
        ts = self.state.topic_state(topic_id)
        unlocked = int(ts["unlocked"])
        if chapter is None or chapter < 1:
            chapter = unlocked
        if chapter > unlocked:
            chapter = unlocked

        words = self.state.ensure_chapter(topic_id, chapter)
        self._clear_screen(back_action=self.show_word_topics)
        self._header(
            f"{topic['icon']} {topic['name']}",
            self.show_word_topics,
            right_text="İstatistik",
            right_fn=self.show_word_stats,
        )

        # Bölüm seçim şeridi (Bölüm 1..unlocked + sonraki kilitli bölüm)
        nav_frame = tk.Frame(self.container, bg=THEME["bg"])
        nav_frame.pack(fill="x", pady=(0, 8))

        start_ch = max(1, chapter - 2)
        end_ch = min(unlocked, start_ch + 3)
        start_ch = max(1, end_ch - 3)

        if start_ch > 1:
            RoundedButton(
                nav_frame,
                "‹",
                command=(lambda: self.show_word_chapter(topic_id, start_ch - 1)),
                width=34,
                height=36,
                radius=10,
                font_size=13,
            ).pack(side="left", padx=(0, 4))

        for ch_num in range(start_ch, end_ch + 1):
            is_active = ch_num == chapter
            is_done = bool(ts["rewarded"].get(str(ch_num)))
            lbl = f"Böl.{ch_num}" + (" ✓" if is_done else "")
            RoundedButton(
                nav_frame,
                lbl,
                command=(lambda n=ch_num: self.show_word_chapter(topic_id, n)),
                primary=is_active,
                width=76,
                height=36,
                radius=11,
                font_size=10,
                outline_override=topic["accent"] if (is_done and not is_active) else None,
            ).pack(side="left", padx=(0, 5))

        next_locked = unlocked + 1
        RoundedButton(
            nav_frame,
            f"🔒 Böl.{next_locked}",
            disabled=True,
            width=82,
            height=36,
            radius=11,
            font_size=10,
        ).pack(side="left")

        # Bölüm özet kartı
        _td, _tl, tier_label, tier_lvl = chapter_profile(chapter)
        tier_color = DIFF_LABELS[tier_lvl][1]
        solved_cnt = self.state.chapter_solved_count(topic_id, chapter)
        ch_stars = self.state.chapter_stars(topic_id, chapter)
        lens = [topic["by_word"][w]["len"] for w in words]
        min_l, max_l = min(lens), max(lens)

        info_card = self._card_frame(self.container, accent=topic["accent"], pady=(0, 8))
        top_r = tk.Frame(info_card, bg=THEME["card"])
        top_r.pack(fill="x")
        tk.Label(
            top_r,
            text=f"Bölüm {chapter}  •  {solved_cnt}/{PUZZLES_PER_CHAPTER} Bulmaca",
            bg=THEME["card"],
            fg=THEME["ink"],
            font=(FONT_FAMILY, 11, "bold"),
            anchor="w",
        ).pack(side="left")
        tk.Label(
            top_r,
            text=f"★ {ch_stars}/30",
            bg=THEME["card"],
            fg=THEME["lit"],
            font=(FONT_FAMILY, 11, "bold"),
            anchor="e",
        ).pack(side="right")

        meta_r = tk.Frame(info_card, bg=THEME["card"])
        meta_r.pack(fill="x", pady=(5, 0))
        self._pill(meta_r, f"Zorluk: {tier_label}", fg=tier_color, bg=THEME["bg"])
        self._pill(meta_r, f"{min_l}–{max_l} harf", fg=THEME["ink"], bg=THEME["bg"])
        self._pill(meta_r, "Ödül: +3 ipucu", fg=THEME["teal"], bg=THEME["bg"])

        # 10 Bulmaca + Bölüm Kapısı Yol Haritası
        word_milestones = {
            0: f"✨ Bölüm {chapter} Başlangıcı",
            5: "⚡ Yarı Yol",
            9: "🔥 Bölüm Finali",
        }
        nodes: list[dict] = []
        next_unsolved_slot: Optional[int] = None
        for slot in range(PUZZLES_PER_CHAPTER):
            rec = ts["solved"].get(f"{chapter}-{slot}")
            is_open = self.state.is_puzzle_unlocked(topic_id, chapter, slot)
            w_len = topic["by_word"][words[slot]]["len"]

            if rec:
                status = "done"
                stars = int(rec["s"])
                sub = ""
                tag = f"{w_len} harf"
            elif is_open:
                if next_unsolved_slot is None:
                    next_unsolved_slot = slot
                    status = "current"
                    tag = "◀ Sıradaki" if (slot % 4 == 2) else "Sıradaki ▶"
                else:
                    status = "unlocked"
                    tag = ""
                stars = 0
                sub = f"{w_len} harf"
            else:
                status = "locked"
                stars = 0
                sub = "Kilitli"
                tag = ""

            nodes.append(
                {
                    "label": str(slot + 1),
                    "status": status,
                    "stars": stars,
                    "sub": sub,
                    "tag": tag,
                    "milestone": word_milestones.get(slot),
                    "on_click": (lambda s=slot: self.play_word_puzzle(topic_id, chapter, s)),
                }
            )

        # Sonraki Bölüm Kapısı (10/10 sonrası açılır)
        ch_done = solved_cnt >= PUZZLES_PER_CHAPTER
        nodes.append(
            {
                "label": "🏆",
                "status": "gate_open" if ch_done else "gate_locked",
                "stars": 0,
                "sub": f"Bölüm {chapter + 1}'e Geç →" if ch_done else f"Bölüm {chapter + 1} Kapısı",
                "tag": "AÇILDI!" if ch_done else "",
                "milestone": f"🏆 Bölüm {chapter} Ödülü (+3 İpucu)",
                "on_click": (lambda: self.show_word_chapter(topic_id, chapter + 1)),
            }
        )

        road = RoadmapView(
            self.container,
            nodes,
            accent=topic["accent"],
            transition=transition,
            on_arrive=lambda: self._beep(880, 0.09),
            seed_key=f"word-{topic_id}-{chapter}",
        )
        road.pack(fill="both", expand=True, pady=(0, 8))

        if next_unsolved_slot is not None:
            RoundedButton(
                self.container,
                f"Bulmaca {next_unsolved_slot + 1}'i Oyna",
                command=(lambda s=next_unsolved_slot: self.play_word_puzzle(topic_id, chapter, s)),
                primary=True,
                height=52,
                font_size=14,
            ).pack(fill="x")
        elif unlocked > chapter:
            RoundedButton(
                self.container,
                f"Bölüm {chapter + 1} Yoluna Geç →",
                command=(lambda: self.show_word_chapter(topic_id, chapter + 1)),
                primary=True,
                height=52,
                font_size=14,
            ).pack(fill="x")

    # -- Ekran W3: Kelime Bulmacası Oynanışı --
    def play_word_puzzle(self, topic_id: str, chapter: int, slot: int) -> None:
        topic = WORD_TOPICS_BY_ID[topic_id]
        words = self.state.ensure_chapter(topic_id, chapter)
        entry = topic["by_word"][words[slot]]
        g = build_word_puzzle(topic_id, chapter, slot, entry)

        self._clear_screen(back_action=lambda: self.show_word_chapter(topic_id, chapter))
        self.game = g

        self._header(
            f"{topic['name']} • Böl.{chapter} ({slot + 1}/10)",
            lambda: self.show_word_chapter(topic_id, chapter),
        )

        # Rozetler: Zorluk, Harf Sayısı, Aktif Seri
        badge_row = tk.Frame(self.container, bg=THEME["bg"])
        badge_row.pack(fill="x", pady=(0, 8))
        d_name, d_col = DIFF_LABELS[entry["d"]]
        self._pill(badge_row, f"Zorluk: {d_name}", fg=d_col, bg=THEME["card"])
        len_lbl = "10+ harf" if entry["len"] >= 10 else f"{entry['len']} harf"
        self._pill(badge_row, f"{entry['len']} harf ({len_lbl})", fg=THEME["ink"], bg=THEME["card"])
        cur_streak = int(self.state.data["word"]["stats"].get("streak", 0))
        if cur_streak >= 2:
            self._pill(
                badge_row,
                f"🔥 {cur_streak} Seri (+{min(cur_streak + 1, 10) * 25}p)",
                fg=THEME["lit"],
                bg=THEME["card"],
            )

        # Düşündürücü ipucu kartı
        clue_card = self._card_frame(self.container, accent=topic["accent"], pady=(0, 8))
        tk.Label(
            clue_card,
            text=g["clue"],
            bg=THEME["card"],
            fg=THEME["ink"],
            font=(FONT_FAMILY, 12),
            wraplength=370,
            justify="left",
            anchor="w",
        ).pack(fill="x")

        tk.Label(
            self.container,
            text="Harfleri sırayla seç veya klavyeden yaz. İpucusuz ve hatasız: ★★★",
            bg=THEME["bg"],
            fg=THEME["mut"],
            font=(FONT_FAMILY, 9),
            anchor="w",
        ).pack(fill="x", pady=(0, 8))

        # Cevap kutuları (5'ten 12 harfe kadar uyumlu)
        ans_wrap = tk.Frame(self.container, bg=THEME["bg"])
        ans_wrap.pack(fill="both", expand=True)
        ans_inner = tk.Frame(ans_wrap, bg=THEME["bg"])
        ans_inner.place(relx=0.5, rely=0.5, anchor="center")

        wlen = len(g["w"])
        slot_w = 36 if wlen <= 7 else (31 if wlen <= 9 else (27 if wlen <= 11 else 25))
        slot_fs = 17 if wlen <= 7 else (15 if wlen <= 9 else 13)
        self.ans_labels: list[tk.Label] = []
        for _ in g["w"]:
            box = tk.Frame(ans_inner, bg=topic["accent"], width=slot_w, height=46)
            box.pack(side="left", padx=2)
            box.pack_propagate(False)
            lbl = tk.Label(
                box,
                text="",
                bg=THEME["bg"],
                fg=THEME["ink"],
                font=(FONT_FAMILY, slot_fs, "bold"),
            )
            lbl.pack(fill="both", expand=True, pady=(0, 3))
            self.ans_labels.append(lbl)

        self.lives_lbl = tk.Label(
            self.container,
            text="",
            bg=THEME["bg"],
            fg=THEME["mut"],
            font=(FONT_FAMILY, 11, "bold"),
        )
        self.lives_lbl.pack(pady=(4, 10))

        # Harf tuşları (5 sütunlu ızgara)
        keys_frame = tk.Frame(self.container, bg=THEME["bg"])
        keys_frame.pack(fill="x", pady=(0, 12))
        for col in range(5):
            keys_frame.columnconfigure(col, weight=1, uniform="kcol")

        self.word_btns: list[RoundedButton] = []
        self.word_used: list[bool] = [False] * len(g["L"])
        for j, ch in enumerate(g["L"]):
            btn = RoundedButton(
                keys_frame,
                ch,
                command=(lambda idx=j: self._tap_word_btn(idx)),
                height=52,
                radius=13,
                font_size=15,
            )
            btn.grid(row=j // 5, column=j % 5, sticky="nsew", padx=4, pady=4)
            self.word_btns.append(btn)

        # Kontroller
        ctrl_row = tk.Frame(self.container, bg=THEME["bg"])
        ctrl_row.pack(fill="x")
        ctrl_row.columnconfigure(0, weight=1, uniform="wc")
        ctrl_row.columnconfigure(1, weight=1, uniform="wc")

        self.word_hint_btn = RoundedButton(
            ctrl_row,
            self._word_hint_label(),
            self._hint_word,
            disabled=not self._can_use_word_hint(),
            height=48,
            font_size=11,
        )
        self.word_hint_btn.grid(row=0, column=0, sticky="ew", padx=(0, 5))

        RoundedButton(
            ctrl_row,
            "Yenile",
            lambda: self.play_word_puzzle(topic_id, chapter, slot),
            height=48,
            font_size=11,
        ).grid(row=0, column=1, sticky="ew", padx=(5, 0))

        self._draw_word()

    def _can_use_word_hint(self) -> bool:
        if int(self.state.data.get("hint", 0)) > 0:
            return True
        return int(self.state.data["word"]["stats"].get("points", 0)) >= HINT_POINT_COST

    def _word_hint_label(self) -> str:
        h = int(self.state.data.get("hint", 0))
        if h > 0:
            return f"Harf aç ({h} ipucu)"
        pts = int(self.state.data["word"]["stats"].get("points", 0))
        if pts >= HINT_POINT_COST:
            return f"Harf aç ({HINT_POINT_COST}p)"
        return f"İpucu yok ({HINT_POINT_COST}p)"

    def _draw_word(self) -> None:
        if not self.game:
            return
        g = self.game
        for idx, lbl in enumerate(self.ans_labels):
            lbl.configure(text=g["w"][idx] if idx < g["pos"] else "")
        rem = max(0, 3 - g["miss"])
        hearts = "♥ " * rem + "♡ " * (3 - rem)
        self.lives_lbl.configure(
            text=f"{hearts.strip()}   •   Kalan hata hakkı: {rem}",
            fg=THEME["bad"] if rem == 0 else THEME["mut"],
        )

    def _tap_word_char(self, ch: str) -> None:
        if not self.game or self.game["over"]:
            return
        g = self.game
        for j, letter in enumerate(g["L"]):
            if not self.word_used[j] and letter == ch:
                self._tap_word_btn(j)
                return

    def _tap_word_btn(self, j: int) -> None:
        if not self.game or self.game["over"] or self.word_used[j]:
            return
        g = self.game
        if g["L"][j] == g["w"][g["pos"]]:
            self.word_used[j] = True
            self.word_btns[j].set_disabled(True)
            g["pos"] += 1
            self._beep(400 + g["pos"] * 45, 0.07)
            self._draw_word()
            if g["pos"] == len(g["w"]):
                self._end_word_puzzle(True)
        else:
            g["miss"] += 1
            self._beep(160, 0.1)
            self.word_btns[j].flash_bad()
            self._draw_word()
            if g["miss"] > 3:
                self._end_word_puzzle(False)

    def _hint_word(self) -> None:
        if not self.game or self.game["over"] or not self._can_use_word_hint():
            return
        g = self.game
        target = g["w"][g["pos"]]
        j = next(
            (k for k, ch in enumerate(g["L"]) if not self.word_used[k] and ch == target),
            -1,
        )
        if j < 0:
            return
        if int(self.state.data.get("hint", 0)) > 0:
            self.state.data["hint"] -= 1
        else:
            self.state.data["word"]["stats"]["points"] -= HINT_POINT_COST
        g["used"] += 1
        self.state.save()
        self.word_hint_btn.set_text(self._word_hint_label())
        self.word_hint_btn.set_disabled(not self._can_use_word_hint())
        self._tap_word_btn(j)

    def _end_word_puzzle(self, won: bool) -> None:
        assert self.game is not None
        g = self.game
        g["over"] = True
        my_token = self.token

        res = self.state.record_word_result(
            topic_id=g["topic_id"],
            chapter=g["chapter"],
            slot=g["slot"],
            word_entry=g["entry"],
            won=won,
            miss=g["miss"],
            used_hints=g["used"],
        )

        if won:
            notes = (523, 659, 784, 1047, 1319) if res["chapter_completed"] else (523, 659, 784, 1047)
            for idx, freq in enumerate(notes):
                self._beep(freq, 0.15, delay_ms=idx * 85)
        else:
            self._beep(160, 0.28)

        snapshot = dict(g)
        self.root.after(
            480,
            lambda: self._show_word_result(my_token, snapshot, won, res),
        )

    def _show_word_result(
        self, expected_token: int, g: dict, won: bool, res: dict
    ) -> None:
        if expected_token != self.token:
            return
        tid = g["topic_id"]
        ch = g["chapter"]
        slot = g["slot"]
        topic = WORD_TOPICS_BY_ID[tid]

        self._clear_screen(back_action=lambda: self.show_word_chapter(tid, ch))

        tk.Frame(self.container, bg=THEME["bg"]).pack(fill="both", expand=True)

        if won and res["chapter_completed"]:
            heading = f"🏆 Bölüm {ch} Tamamlandı!"
            head_col = THEME["lit"]
        elif won:
            heading = "Bulmaca Tamam!"
            head_col = THEME["ink"]
        else:
            heading = "Hakların Bitti"
            head_col = THEME["bad"]

        tk.Label(
            self.container,
            text=heading,
            bg=THEME["bg"],
            fg=head_col,
            font=(FONT_FAMILY, 22, "bold"),
        ).pack(pady=(0, 6))

        if won:
            # Animasyonlu yıldız gösterimi
            star_lbl = tk.Label(
                self.container,
                text="☆ ☆ ☆",
                bg=THEME["bg"],
                fg=THEME["lit"],
                font=(FONT_FAMILY, 38, "bold"),
            )
            star_lbl.pack(pady=(0, 8))
            my_tok = self.token

            def _reveal(k: int) -> None:
                if my_tok == self.token and star_lbl.winfo_exists():
                    s_txt = " ".join("★" if j < k else "☆" for j in range(3))
                    star_lbl.configure(text=s_txt)

            for k in range(1, res["stars"] + 1):
                self.root.after(k * 160, lambda n=k: _reveal(n))

            tk.Label(
                self.container,
                text=g["w"],
                bg=THEME["bg"],
                fg=topic["accent"],
                font=(FONT_FAMILY, 20, "bold"),
            ).pack(pady=(0, 4))

            detail = (
                f"{g['miss']} hata  •  +{res['points']} puan"
                + (f" (Seri bonusu: +{res['streak_bonus']})" if res["streak"] >= 2 else "")
                + f"\nAktif kelime serisi: {res['streak']}"
            )
            tk.Label(
                self.container,
                text=detail,
                bg=THEME["bg"],
                fg=THEME["mut"],
                font=(FONT_FAMILY, 10),
                justify="center",
            ).pack(pady=(0, 10))

            # 10/10 Bölüm tamamlama ödül kutusu
            if res["chapter_completed"]:
                ch_stars = self.state.chapter_stars(tid, ch)
                rew_card = self._card_frame(self.container, accent=THEME["lit"], pady=(0, 10))
                tk.Label(
                    rew_card,
                    text=f"✨ {topic['name']} — Bölüm {ch} Ödülü!",
                    bg=THEME["card"],
                    fg=THEME["lit"],
                    font=(FONT_FAMILY, 12, "bold"),
                    anchor="w",
                ).pack(fill="x")
                tk.Label(
                    rew_card,
                    text=(
                        f"Bölüm yıldızı: ★ {ch_stars}/30\n"
                        f"+{res['chapter_bonus_hints']} İpucu   •   "
                        f"+{res['chapter_bonus_pts']} Bonus Puan\n"
                        f"🔓 Bölüm {res['next_chapter']} kilidi açıldı!"
                    ),
                    bg=THEME["card"],
                    fg=THEME["ink"],
                    font=(FONT_FAMILY, 10),
                    justify="left",
                    anchor="w",
                ).pack(fill="x", pady=(4, 0))

            for msg in res["messages"]:
                card = self._card_frame(self.container, done=True, pady=(0, 6))
                tk.Label(
                    card,
                    text=msg,
                    bg=THEME["card"],
                    fg=THEME["ink"],
                    font=(FONT_FAMILY, 10, "bold"),
                    anchor="w",
                    wraplength=360,
                    justify="left",
                ).pack(fill="x")
        else:
            tk.Label(
                self.container,
                text="İpucu cümlesini dikkatle tekrar oku ve yeniden dene.\n(Yanlış denemede kelime serisi sıfırlanır.)",
                bg=THEME["bg"],
                fg=THEME["mut"],
                font=(FONT_FAMILY, 10),
                wraplength=360,
                justify="center",
            ).pack(pady=(6, 12))

        tk.Frame(self.container, bg=THEME["bg"]).pack(fill="both", expand=True)

        if won:
            if res["chapter_completed"] and res["next_chapter"]:
                next_ch = res["next_chapter"]
                RoundedButton(
                    self.container,
                    f"Yolda İlerle → (Bölüm {next_ch} Kapısı 🏆)",
                    command=(lambda: self.show_word_chapter(tid, ch, transition=(slot, PUZZLES_PER_CHAPTER))),
                    primary=True,
                    height=54,
                    font_size=13,
                ).pack(fill="x", pady=(0, 8))
                RoundedButton(
                    self.container,
                    f"Bölüm {next_ch} Yoluna Geç →",
                    command=(lambda: self.show_word_chapter(tid, next_ch)),
                    height=48,
                    font_size=12,
                ).pack(fill="x", pady=(0, 8))
            elif slot < PUZZLES_PER_CHAPTER - 1:
                RoundedButton(
                    self.container,
                    f"Yolda İlerle → ({slot + 2}/10)",
                    command=(lambda: self.show_word_chapter(tid, ch, transition=(slot, slot + 1))),
                    primary=True,
                    height=54,
                    font_size=14,
                ).pack(fill="x", pady=(0, 8))
                RoundedButton(
                    self.container,
                    f"Hemen Oyna ({slot + 2}/10)",
                    command=(lambda: self.play_word_puzzle(tid, ch, slot + 1)),
                    height=48,
                    font_size=12,
                ).pack(fill="x", pady=(0, 8))
            else:
                RoundedButton(
                    self.container,
                    f"Bölüm {ch + 1} Yoluna Geç →",
                    command=(lambda: self.show_word_chapter(tid, ch + 1)),
                    primary=True,
                    height=54,
                    font_size=14,
                ).pack(fill="x", pady=(0, 8))

        RoundedButton(
            self.container,
            "Tekrar oyna",
            command=(lambda: self.play_word_puzzle(tid, ch, slot)),
            primary=not won,
            height=48,
        ).pack(fill="x", pady=(0, 8))

        RoundedButton(
            self.container,
            f"Bölüm {ch} Yol Haritası",
            command=(lambda: self.show_word_chapter(tid, ch)),
            height=46,
        ).pack(fill="x")

    # -- Ekran W4: Kelime İstatistikleri --
    def show_word_stats(self) -> None:
        self._clear_screen(back_action=self.show_word_topics)
        self._header("Kelime İstatistikleri", self.show_word_topics)

        scroll = ScrollableFrame(self.container)
        scroll.pack(fill="both", expand=True)

        wstats = self.state.data["word"]["stats"]
        solved = int(wstats.get("solved", 0))
        attempts = int(wstats.get("attempts", 0))
        acc = int(round((solved / attempts) * 100)) if attempts > 0 else 100

        # KPI 2x3 kart ızgarası
        kpi_grid = tk.Frame(scroll.inner, bg=THEME["bg"])
        kpi_grid.pack(fill="x", pady=(0, 12))
        for col in range(2):
            kpi_grid.columnconfigure(col, weight=1, uniform="kpi")

        kpis = [
            ("Çözülen Kelime", str(solved), THEME["teal"]),
            ("Kazanılan Yıldız", f"★ {self.state.word_stars()}", THEME["lit"]),
            ("Doğru Cevap Oranı", f"%{acc}", "#7cc4ff"),
            ("En Uzun Seri", f"🔥 {wstats.get('best_streak', 0)}", "#ff9f68"),
            ("Kelime Puanı", str(wstats.get("points", 0)), "#b9a1ff"),
            ("Biten Bölüm", str(wstats.get("chapters_done", 0)), "#ff8fa3"),
        ]
        for idx, (label, val, col) in enumerate(kpis):
            cell = tk.Frame(kpi_grid, bg=THEME["border"])
            cell.grid(row=idx // 2, column=idx % 2, sticky="nsew", padx=4, pady=4)
            inner = tk.Frame(cell, bg=THEME["card"], padx=12, pady=10)
            inner.pack(fill="both", expand=True, padx=1, pady=1)
            tk.Label(
                inner, text=val, bg=THEME["card"], fg=col, font=(FONT_FAMILY, 16, "bold"), anchor="w"
            ).pack(fill="x")
            tk.Label(
                inner, text=label, bg=THEME["card"], fg=THEME["mut"], font=(FONT_FAMILY, 9), anchor="w"
            ).pack(fill="x", pady=(2, 0))

        tk.Label(
            scroll.inner,
            text="Kategori Bazlı İlerleme",
            bg=THEME["bg"],
            fg=THEME["ink"],
            font=(FONT_FAMILY, 14, "bold"),
            anchor="w",
        ).pack(fill="x", pady=(6, 8))

        for topic in WORD_TOPICS:
            tid = topic["id"]
            ts = self.state.topic_state(tid)
            unlocked = int(ts["unlocked"])
            done_in_cur = self.state.chapter_solved_count(tid, unlocked)
            total_sol = len(ts["solved"])
            pct = self.state.topic_progress_pct(tid)

            card = self._card_frame(scroll.inner, accent=topic["accent"], pady=(0, 8))
            row = tk.Frame(card, bg=THEME["card"])
            row.pack(fill="x")
            tk.Label(
                row,
                text=f"{topic['icon']}  {topic['name']}",
                bg=THEME["card"],
                fg=THEME["ink"],
                font=(FONT_FAMILY, 11, "bold"),
                anchor="w",
            ).pack(side="left")
            tk.Label(
                row,
                text=f"Bölüm {unlocked} (%{pct})",
                bg=THEME["card"],
                fg=topic["accent"],
                font=(FONT_FAMILY, 10, "bold"),
                anchor="e",
            ).pack(side="right")

            tk.Label(
                card,
                text=(
                    f"{total_sol} bulmaca çözüldü  •  {ts['completed']} bölüm bitti  •  "
                    f"★ {ts['stars']}  •  {ts['score']} puan"
                ),
                bg=THEME["card"],
                fg=THEME["mut"],
                font=(FONT_FAMILY, 9),
                anchor="w",
            ).pack(fill="x", pady=(3, 0))

            bar = tk.Canvas(card, height=6, bg=THEME["card"], highlightthickness=0)
            bar.pack(fill="x", pady=(6, 0))

            def _make_drawer(cv=bar, cnt=done_in_cur, color=topic["accent"]):
                def _draw(_e=None) -> None:
                    cv.delete("all")
                    bw = max(cv.winfo_width(), 40)
                    draw_rounded_rect(cv, 0, 0, bw, 6, r=3, fill="#2e3b63", outline="")
                    if cnt > 0:
                        draw_rounded_rect(
                            cv, 0, 0, max(8, bw * cnt / PUZZLES_PER_CHAPTER), 6, r=3, fill=color, outline=""
                        )
                return _draw

            bar.bind("<Configure>", _make_drawer())

    # ------------------------------------------------------------------
    # Ekran 5: Görevler ve Başarımlar (Mevcut Sistem Korundu)
    # ------------------------------------------------------------------
    def show_tasks(self) -> None:
        self.state.ensure_daily()
        self.state.collect_rewards()
        self.state.save()
        self._clear_screen(back_action=self.show_menu)
        self._header("Görevler", self.show_menu)

        scroll = ScrollableFrame(self.container)
        scroll.pack(fill="both", expand=True)

        day = self.state.data["day"]
        got = day.get("got", {})
        for j, (title, key, target, bonus) in enumerate(QUESTS):
            done = bool(got.get(str(j)))
            card = self._card_frame(scroll.inner, done=done)
            tk.Label(
                card,
                text=title + (" ✓" if done else ""),
                bg=THEME["card"],
                fg=THEME["ink"],
                font=(FONT_FAMILY, 11, "bold"),
                anchor="w",
            ).pack(fill="x")
            prog = min(int(day.get(key, 0)), target)
            tk.Label(
                card,
                text=f"{prog}/{target}, ödül {bonus} ipucu",
                bg=THEME["card"],
                fg=THEME["mut"],
                font=(FONT_FAMILY, 10),
                anchor="w",
            ).pack(fill="x", pady=(2, 0))

        tk.Label(
            scroll.inner,
            text="Başarımlar",
            bg=THEME["bg"],
            fg=THEME["ink"],
            font=(FONT_FAMILY, 17, "bold"),
            anchor="w",
        ).pack(fill="x", pady=(14, 8))

        ach_map = self.state.data.get("ach", {})
        for j, (title, desc, _reached) in enumerate(self.state.achievements()):
            done = bool(ach_map.get(str(j)))
            card = self._card_frame(scroll.inner, done=done)
            tk.Label(
                card,
                text=title + (" ✓" if done else ""),
                bg=THEME["card"],
                fg=THEME["ink"],
                font=(FONT_FAMILY, 11, "bold"),
                anchor="w",
            ).pack(fill="x")
            tk.Label(
                card,
                text=desc,
                bg=THEME["card"],
                fg=THEME["mut"],
                font=(FONT_FAMILY, 10),
                anchor="w",
            ).pack(fill="x", pady=(2, 0))


def _enable_windows_dpi() -> None:
    if sys.platform != "win32":
        return
    try:
        import ctypes

        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass


def main() -> None:
    _enable_windows_dpi()
    root = tk.Tk()
    IsilApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
