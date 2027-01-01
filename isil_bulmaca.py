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
CHAPTER_MAX_LIVES = 3
DAILY_WORD_HINTS = 5
TR_QWERTY_ROWS = ["ERTYUIOPĞÜ", "ASDFGHJKLŞ", "ZCVBNMÖÇİ"]

CATS = [
    ("Artı", "Dokunduğun kare ve 4 komşusu değişir", 2),
    ("Çapraz", "Yatay ve dikey kesişen kelimelerle çengel bulmaca", 0),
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
EMBEDDED_WORD_BANK_JSON = r"""{"version":3,"topics":[{"id":"matematik","name":"Matematik","icon":"π","accent":"#7cc4ff","desc":"Aritmetik, geometri, cebir, analiz, olasılık ve mantık","words":[{"w":"NOKTA","d":1,"s":"geometri","c":"Boyutsuz kabul edilen en temel geometrik konum."},{"w":"DOĞRU","d":1,"s":"geometri","c":"İki yönde de sonsuza uzanan, eğriliği olmayan çizgi."},{"w":"KESİR","d":1,"s":"aritmetik","c":"Bir bütünün eş parçalarından kaçının alındığını pay ve payda ile gösterir."},{"w":"RAKAM","d":1,"s":"aritmetik","c":"Sayıları yazmak için kullanılan sıfırdan dokuza kadarki işaretlerin her biri."},{"w":"ÜÇGEN","d":1,"s":"geometri","c":"İç açılarının toplamı 180 derece olan en az kenarlı çokgen."},{"w":"DAİRE","d":1,"s":"geometri","c":"Merkeze eşit uzaklıktaki noktaların sınırladığı içi dolu düzlemsel alan."},{"w":"ÇEVRE","d":1,"s":"geometri","c":"Kapalı bir geometrik şeklin dış sınırlarının toplam uzunluğu."},{"w":"HACİM","d":1,"s":"geometri","c":"Üç boyutlu bir cismin uzayda kapladığı yerin ölçüsü."},{"w":"BÖLÜM","d":1,"s":"aritmetik","c":"Bir sayının başka bir sayıya bölünmesiyle elde edilen ana sonuç."},{"w":"KALAN","d":1,"s":"aritmetik","c":"Tam bölünmeyen bir bölme işleminde bölünenden geriye artan pozitif değer."},{"w":"TABAN","d":1,"s":"cebir","c":"Üslü bir ifadede kendisiyle çarpılan alttaki temel sayı."},{"w":"BİRİM","d":1,"s":"aritmetik","c":"Ölçümlerde standart kıyaslama temeli olarak alınan tekil büyüklük."},{"w":"KENAR","d":1,"s":"geometri","c":"Çokgenlerin sınırını oluşturan doğru parçalarından her biri."},{"w":"DİKEY","d":1,"s":"geometri","c":"Yatay eksenle doksan derecelik açı yapan doğrultu."},{"w":"YATAY","d":1,"s":"geometri","c":"Ufuk çizgisine paralel uzanan doğrultu."},{"w":"SIFIR","d":1,"s":"aritmetik","c":"Toplamada etkisiz, çarpmada yutan eleman olan özel sayı."},{"w":"ÇIKTI","d":1,"s":"mantik","c":"Bir kural ya da işlem uygulandıktan sonra elde edilen sonuç değeri."},{"w":"TOPLAM","d":1,"s":"aritmetik","c":"Birden fazla niceliğin bir araya getirilmesiyle oluşan sonuç."},{"w":"ÇEMBER","d":1,"s":"geometri","c":"Sabit bir merkeze aynı mesafede bulunan noktaların kapalı eğrisi."},{"w":"ORANTI","d":1,"s":"aritmetik","c":"İki veya daha fazla oranın birbirine eşit olduğunu gösteren bağıntı."},{"w":"ÇARPIM","d":1,"s":"aritmetik","c":"İki ya da daha çok sayının katlanarak birleştirilmesiyle bulunan değer."},{"w":"KUVVET","d":1,"s":"cebir","c":"Bir sayının kendisiyle kaç kez çarpılacağını belirten üs değeri."},{"w":"YÜZDE","d":1,"s":"aritmetik","c":"Bir büyüklüğün yüz eş parçaya göre ifade edilen payı."},{"w":"DERECE","d":1,"s":"geometri","c":"Tam bir çemberin 360 eş parçasından birine karşılık gelen açı ölçüsü."},{"w":"EŞİTLİK","d":1,"s":"cebir","c":"İki ifadenin aynı sayısal değere sahip olduğunu bildiren bağıntı."},{"w":"EKSEN","d":2,"s":"geometri","c":"Bir şeklin simetrisini ya da koordinat düzleminin yönünü belirleyen çizgi."},{"w":"TERİM","d":2,"s":"cebir","c":"Bir dizide veya cebirsel ifadede artı-eksi ile ayrılan her bir parça."},{"w":"KÜMELER","d":2,"s":"mantik","c":"İyi tanımlanmış nesne topluluklarını ve kesişimlerini inceleyen temel konu."},{"w":"DÜZLEM","d":2,"s":"geometri","c":"Eni ve boyu sınırsız, kalınlığı olmayan iki boyutlu yüzey."},{"w":"GRAFİK","d":2,"s":"analiz","c":"Sayısal verilerin veya bağıntıların çizgilerle görsel temsili."},{"w":"ÇOKGEN","d":2,"s":"geometri","c":"En az üç doğru parçasının uç uca eklenmesiyle oluşan kapalı şekil."},{"w":"BEŞGEN","d":2,"s":"geometri","c":"İç açıları toplamı 540 derece olan kapalı geometrik figür."},{"w":"ALTIGEN","d":2,"s":"geometri","c":"Bal peteklerinde doğal olarak görülen, iç açıları toplamı 720 derecelik şekil."},{"w":"PRİZMA","d":2,"s":"geometri","c":"Eş ve paralel iki çokgen tabanı dikdörtgen yan yüzlerle birleştiren cisim."},{"w":"KÜRESEL","d":2,"s":"geometri","c":"Üç boyutta bir merkeze eşit uzaklıktaki yüzey yapısına sahip olan."},{"w":"SİLİNDİR","d":2,"s":"geometri","c":"İki eş daire taban ve bunları saran eğri yan yüzeyden oluşan katı cisim."},{"w":"YARIÇAP","d":2,"s":"geometri","c":"Bir çemberin merkezini üzerindeki herhangi bir noktaya bağlayan uzunluk."},{"w":"KÖŞEGEN","d":2,"s":"geometri","c":"Bir çokgende ardışık olmayan iki köşeyi birleştiren doğru parçası."},{"w":"DENKLEM","d":2,"s":"cebir","c":"İçinde bilinmeyen barındıran ve ancak belirli değerler için sağlanan eşitlik."},{"w":"KAREKÖK","d":2,"s":"cebir","c":"Kendisiyle çarpıldığında verilen sayıyı üreten pozitif değer."},{"w":"SİMETRİ","d":2,"s":"geometri","c":"Bir şeklin bir doğru veya noktaya göre ayna görüntüsüyle örtüşme özelliği."},{"w":"ÖNERME","d":2,"s":"mantik","c":"Kesin olarak doğru ya da yanlış hüküm bildiren mantıksal ifade."},{"w":"ÇARPAN","d":2,"s":"aritmetik","c":"Bir sayıyı kalansız bölebilen tam sayılardan her biri."},{"w":"ORTALAMA","d":2,"s":"olasilik","c":"Veri grubundaki değerlerin toplamının veri sayısına bölünmesiyle bulunan merkez ölçüsü."},{"w":"MEDYAN","d":2,"s":"olasilik","c":"Küçükten büyüğe sıralanmış bir veri dizisinin tam ortasında kalan değer."},{"w":"ÖLÇEK","d":2,"s":"aritmetik","c":"Gerçek boyutlar ile çizimdeki boyutlar arasındaki küçültme oranı."},{"w":"KATSAYI","d":2,"s":"cebir","c":"Cebirsel bir terimde değişkenin önünde çarpım olarak bulunan sabit sayı."},{"w":"DEĞİŞKEN","d":2,"s":"cebir","c":"Bir formülde farklı sayısal değerler alabilen harfli sembol."},{"w":"PARALEL","d":2,"s":"geometri","c":"Aynı düzlemde uzanıp sonsuza dek hiç kesişmeyen doğruların durumu."},{"w":"AÇIORTAY","d":2,"s":"geometri","c":"Bir açıyı iki eş parçaya bölen başlangıç ışını."},{"w":"TÜREV","d":3,"s":"analiz","c":"Bir fonksiyonun anlık değişim hızını ve teğetinin eğimini veren işlem."},{"w":"ELİPS","d":3,"s":"geometri","c":"İki odak noktasına uzaklıklarının toplamı sabit kalan noktaların eğrisi."},{"w":"TEĞET","d":3,"s":"geometri","c":"Bir eğriye yalnızca tek bir noktada dokunup kesmeden geçen doğru."},{"w":"LİMİT","d":3,"s":"analiz","c":"Bir değişken belirli bir değere sonsuz yakınlaştığında fonksiyonun yaklaştığı hedef."},{"w":"KİRİŞ","d":3,"s":"geometri","c":"Çember üzerindeki farklı iki noktayı doğrudan birleştiren doğru parçası."},{"w":"VEKTÖR","d":3,"s":"cebir","c":"Yalnızca büyüklüğüyle değil, doğrultusu ve yönüyle de tanımlanan nicelik."},{"w":"MATRİS","d":3,"s":"cebir","c":"Sayıların satır ve sütunlar hâlinde düzenlendiği dikdörtgen tablo."},{"w":"TEOREM","d":3,"s":"mantik","c":"Aksiyomlardan yola çıkılarak mantıksal kanıtla doğruluğu gösterilen önerme."},{"w":"AKSİYOM","d":3,"s":"mantik","c":"İspata gerek duyulmadan sistemin temeli olarak kabul edilen başlangıç ilkesi."},{"w":"RADYAN","d":3,"s":"geometri","c":"Yarıçap uzunluğuna eşit yayı gören merkez açının ölçü birimi."},{"w":"PARABOL","d":3,"s":"analiz","c":"İkinci dereceden bir fonksiyonun koordinat düzleminde çizdiği simetrik eğri."},{"w":"POLİNOM","d":3,"s":"cebir","c":"Değişkenin doğal sayı kuvvetleri ve sabit katsayılarının toplamından oluşan ifade."},{"w":"VARYANS","d":3,"s":"olasilik","c":"Verilerin ortalamadan ne kadar sapma gösterdiğini karelerle ölçen istatistik değeri."},{"w":"FAKTÖR","d":3,"s":"cebir","c":"Bir ifadeyi çarpım biçiminde ayrıştırdığımızda ortaya çıkan her bir bileşen."},{"w":"İNTEGRAL","d":3,"s":"analiz","c":"Bir eğrinin altında kalan alanı ve birikimli değişimi hesaplayan analiz işlemi."},{"w":"OLASILIK","d":3,"s":"olasilik","c":"Rastgele bir olayın gerçekleşme şansını sıfır ile bir arasında ölçen dal."},{"w":"RASYONEL","d":3,"s":"aritmetik","c":"Paydası sıfırdan farklı iki tam sayının oranı olarak yazılabilen sayı kümesi."},{"w":"KESİŞİM","d":3,"s":"mantik","c":"İki veya daha fazla kümenin ortak elemanlarından oluşan yeni küme."},{"w":"BİRLEŞİM","d":3,"s":"mantik","c":"Birden fazla kümenin tüm elemanlarının tekrarsız toplanmasıyla oluşan küme."},{"w":"YANSIMA","d":3,"s":"geometri","c":"Bir şeklin bir eksen boyunca ters çevrilerek oluşturulan eş dönüşümü."},{"w":"FONKSİYON","d":3,"s":"analiz","c":"Tanım kümesindeki her elemanı değer kümesinde tek bir elemana eşleyen kural."},{"w":"STANDART","d":3,"s":"olasilik","c":"Varyansın karekökü alınarak elde edilen yaygın dağılım sapmasının ön adı."},{"w":"BAĞINTI","d":3,"s":"mantik","c":"İki kümenin kartezyen çarpımının herhangi bir alt kümesi."},{"w":"MODÜLER","d":3,"s":"aritmetik","c":"Sayıların belirli bir bölen karşısındaki kalanlarına göre yapılan saat benzeri aritmetik."},{"w":"DENKLİK","d":3,"s":"mantik","c":"Yansıma, simetri ve geçişme özelliklerinin üçünü birden sağlayan özel ilişki."},{"w":"SKALER","d":4,"s":"cebir","c":"Yönü bulunmayan, yalnızca sayısal büyüklüğü ile ifade edilen nicelik."},{"w":"BİNOM","d":4,"s":"cebir","c":"İki terimli bir toplamın doğal sayı kuvvetlerinin açılımını veren formül."},{"w":"ASİMPTOT","d":4,"s":"analiz","c":"Bir eğrinin sonsuza giderken giderek yaklaştığı ancak hiç kesmediği doğru."},{"w":"HİPERBOL","d":4,"s":"geometri","c":"İki odağa uzaklıklarının farkı sabit kalan noktaların iki kollu eğrisi."},{"w":"FRAKTAL","d":4,"s":"geometri","c":"Yakınlaştırıldıkça her ölçekte kendine benzeyen karmaşık geometrik yapı."},{"w":"TOPOLOJİ","d":4,"s":"geometri","c":"Yırtmadan ve yapıştırmadan yapılan sürekli bükülmelerde korunan özellikleri inceler."},{"w":"KARDİNAL","d":4,"s":"mantik","c":"Sonlu veya sonsuz bir kümenin eleman büyüklüğünü tanımlayan sayı kavramı."},{"w":"LOGARİTMA","d":4,"s":"cebir","c":"Belirli bir tabanın hangi kuvvete yükseltildiğinde verilen sayıyı üreteceğini bulur."},{"w":"HİPOTENÜS","d":4,"s":"geometri","c":"Dik bir üçgende doksan derecelik açının tam karşısında yer alan en uzun kenar."},{"w":"KOORDİNAT","d":4,"s":"geometri","c":"Bir noktanın uzaydaki yerini sıralı sayılarla kesin biçimde tarif eden değerler."},{"w":"EKSTREMUM","d":4,"s":"analiz","c":"Bir fonksiyonun yerel en büyük ya da en küçük değerine ulaştığı kritik nokta."},{"w":"ARİTMETİK","d":4,"s":"aritmetik","c":"Sayıların temel özelliklerini ve dört işlem kurallarını inceleyen klasik dal."},{"w":"KARTEZYEN","d":4,"s":"geometri","c":"Birbirine dik eksenler yardımıyla cebir ile geometriyi buluşturan sistem."},{"w":"İRRASYONEL","d":4,"s":"aritmetik","c":"İki tam sayının oranı biçiminde yazılamayan ve devretmeyen ondalıklı sayı."},{"w":"EŞİTSİZLİK","d":4,"s":"cebir","c":"İki ifadenin büyüklük ya da küçüklük bakımından karşılaştırıldığı bağıntı."},{"w":"FAKTÖRİYEL","d":4,"s":"olasilik","c":"Birden verilen doğal sayıya kadar olan tüm ardışık tam sayıların çarpımı."},{"w":"DİSKRİMİNANT","d":4,"s":"cebir","c":"İkinci dereceden denklemin gerçel kök sayısını belirleyen delta ifadesi."},{"w":"PERMÜTASYON","d":4,"s":"olasilik","c":"Elemanların sıralamasının önemli olduğu farklı diziliş sayısını hesaplar."},{"w":"KOMBİNASYON","d":4,"s":"olasilik","c":"Sıralamaya bakılmaksızın bir kümeden yapılabilecek farklı seçimleri sayar."},{"w":"DETERMİNANT","d":4,"s":"cebir","c":"Bir kare matrisin tersinin alınıp alınamayacağını belirleyen özel skaler değer."},{"w":"HİPOTEZ","d":4,"s":"olasilik","c":"İstatistiksel testlerle veriye dayanarak sınanan başlangıç varsayımı."},{"w":"KORELASYON","d":4,"s":"olasilik","c":"İki rastgele değişken arasındaki doğrusal ilişkinin yönünü ve gücünü ölçer."},{"w":"REGRESYON","d":4,"s":"olasilik","c":"Bağımsız değişkenlerden yola çıkarak bağımlı değişkeni tahmin eden modelleme."},{"w":"TRİGONOMETRİ","d":4,"s":"geometri","c":"Üçgenlerin açıları ile kenar uzunlukları arasındaki sinüs ve kosinüs bağıntılarını inceler."},{"w":"DİFERANSİYEL","d":4,"s":"analiz","c":"Bir fonksiyonun sonsuz küçük değişimini ve türevli denklemleri inceleyen kavram."}]},{"id":"biyoloji","name":"Biyoloji","icon":"◈","accent":"#5fd9c2","desc":"Hücre, anatomi, genetik, botanik, mikrobiyoloji ve ekoloji","words":[{"w":"HÜCRE","d":1,"s":"hucre","c":"Tüm canlı organizmaların yapısal ve işlevsel en küçük birimi."},{"w":"ORGAN","d":1,"s":"anatomi","c":"Belirli bir görevi yerine getirmek için bir araya gelen dokular topluluğu."},{"w":"DAMAR","d":1,"s":"anatomi","c":"Kanın vücut içinde dolaşmasını sağlayan boru şeklindeki yapılar."},{"w":"BEYİN","d":1,"s":"anatomi","c":"Düşünme, hafıza ve sinir sistemini yöneten kafatası içindeki merkez."},{"w":"KEMİK","d":1,"s":"anatomi","c":"Vücuda destek ve biçim veren kalsiyumca zengin sert doku."},{"w":"TOHUM","d":1,"s":"botanik","c":"Uygun nem ve sıcaklık bulduğunda yeni bir bitkiyi filizlendiren yapı."},{"w":"ÇİÇEK","d":1,"s":"botanik","c":"Bitkilerde tozlaşma ve üreme görevini üstlenen renkli organ."},{"w":"SİNİR","d":1,"s":"anatomi","c":"Uyarıları elektriksel sinyallerle vücut boyunca ileten lif demeti."},{"w":"GÖVDE","d":1,"s":"botanik","c":"Bitkide su ve besini köklerden yapraklara taşıyan ana eksen."},{"w":"NABIZ","d":1,"s":"anatomi","c":"Kalbin her atışında atardamar duvarında hissedilen ritmik vuruş."},{"w":"DALAK","d":1,"s":"anatomi","c":"Yaşlanmış alyuvarları temizleyen ve bağışıklığa destek veren karın organı."},{"w":"EKLEM","d":1,"s":"anatomi","c":"İki veya daha fazla kemiğin hareket edebilecek biçimde buluştuğu bağlantı yeri."},{"w":"POLEN","d":1,"s":"botanik","c":"Çiçekli bitkilerde rüzgâr veya arılarla taşınan erkek üreme tozu."},{"w":"YOSUN","d":1,"s":"botanik","c":"Nemli kaya ve sularda yetişen, gerçek kök ve gövdesi olmayan basit bitki."},{"w":"BÖBREK","d":1,"s":"anatomi","c":"Kanı süzerek zararlı atıkları idrar yoluyla uzaklaştıran çift organ."},{"w":"YAPRAK","d":1,"s":"botanik","c":"Bitkilerde güneş ışığını yakalayıp besin üretiminin yoğunlaştığı yeşil bölüm."},{"w":"MİKROP","d":1,"s":"mikro","c":"Çıplak gözle görülemeyen ve bazıları hastalığa yol açabilen küçük canlılar."},{"w":"CANLI","d":1,"s":"ekoloji","c":"Beslenme, büyüme, üreme ve uyaranlara tepki verme özelliği gösteren varlık."},{"w":"MEYVE","d":1,"s":"botanik","c":"Döllenme sonrası gelişerek tohumu koruyan ve yayılmasına yardım eden bitki kısmı."},{"w":"KABUK","d":1,"s":"botanik","c":"Ağaç gövdelerini soğuktan, kuraklıktan ve zararlılardan koruyan dış tabaka."},{"w":"DOKULAR","d":1,"s":"hucre","c":"Aynı görevi paylaşan benzer hücrelerin düzenli biçimde birleştiği yapılar."},{"w":"AKCİĞER","d":1,"s":"anatomi","c":"Göğüs kafesinde bulunan ve kandaki gaz alışverişini gerçekleştiren çift organ."},{"w":"BESLENME","d":1,"s":"ekoloji","c":"Canlıların yaşam ve enerji için gerekli maddeleri dışarıdan alma süreci."},{"w":"KARACİĞER","d":1,"s":"anatomi","c":"Safra üreten, toksinleri etkisizleştiren ve kendini yenileyebilen büyük organ."},{"w":"OMURGA","d":1,"s":"anatomi","c":"Sırt boyunca dizilen kemiklerden oluşan ve omuriliği koruyan ana eksen."},{"w":"MİTOZ","d":2,"s":"hucre","c":"Kromozom sayısını sabit tutarak vücut hücrelerinin çoğalmasını sağlayan bölünme."},{"w":"MAYOZ","d":2,"s":"hucre","c":"Üreme hücrelerini oluştururken genetik çeşitlilik kazandıran bölünme türü."},{"w":"ENZİM","d":2,"s":"hucre","c":"Canlı içindeki biyokimyasal tepkimeleri harcanmadan hızlandıran protein."},{"w":"VİRÜS","d":2,"s":"mikro","c":"Kendi başına çoğalamayan, yalnızca canlı bir konak içinde aktifleşen etken."},{"w":"LARVA","d":2,"s":"ekoloji","c":"Başkalaşım geçiren böcek ve amfibilerin yumurtadan sonraki ilk evresi."},{"w":"NÖRON","d":2,"s":"anatomi","c":"Elektrokimyasal uyarıları iletmek üzere özelleşmiş temel sinir hücresi."},{"w":"MANTAR","d":2,"s":"mikro","c":"Klorofili olmadığı için kendi besinini üretemeyen, sporla çoğalan canlı grubu."},{"w":"HORMON","d":2,"s":"anatomi","c":"İç salgı bezlerinden kana karışarak hedef dokulara mesaj taşıyan düzenleyici."},{"w":"PLAZMA","d":2,"s":"anatomi","c":"Kan hücrelerinin içinde yüzdüğü, büyük ölçüde sudan oluşan sarımsı sıvı kısım."},{"w":"KIKIRDAK","d":2,"s":"anatomi","c":"Burun, kulak ve eklem uçlarında bulunan esnek ve damarsız destek dokusu."},{"w":"BAKTERİ","d":2,"s":"mikro","c":"Çekirdek zarı bulunmayan, dünyanın her ortamında yaşayabilen tek hücreli canlı."},{"w":"İSKELET","d":2,"s":"anatomi","c":"İç organları koruyan ve kaslarla birlikte hareketi sağlayan destek sistemi."},{"w":"SOLUNUM","d":2,"s":"hucre","c":"Besinlerdeki kimyasal bağ enerjisini canlıların kullanabileceği hâle getiren süreç."},{"w":"DOLAŞIM","d":2,"s":"anatomi","c":"Oksijen ve besin maddelerinin kan aracılığıyla dokulara dağıtılma sistemi."},{"w":"ALVEOLLER","d":2,"s":"anatomi","c":"Akciğerlerde kılcal damarlarla çevrili, gaz değişiminin yapıldığı minik kesecikler."},{"w":"REFLEKS","d":2,"s":"anatomi","c":"Tehlikeli uyaranlara bilinçli düşünmeden omurilik aracılığıyla verilen ani tepki."},{"w":"ALYUVAR","d":2,"s":"anatomi","c":"Kana kırmızı rengini veren ve akciğerden dokulara oksijen taşıyan hücre."},{"w":"AKYUVAR","d":2,"s":"anatomi","c":"Vücuda giren mikroorganizmalarla savaşan beyaz kan hücresi."},{"w":"SİNDİRİM","d":2,"s":"anatomi","c":"Büyük besin moleküllerinin kana geçebilecek küçük parçalara ayrılması."},{"w":"HABİTAT","d":2,"s":"ekoloji","c":"Bir türün doğada beslenip üreyerek yaşamını sürdürdüğü özgül adres."},{"w":"TOZLAŞMA","d":2,"s":"botanik","c":"Polenlerin erkek organdan dişi organın tepeciğine rüzgâr veya böceklerle taşınması."},{"w":"PARAZİT","d":2,"s":"ekoloji","c":"Başka bir canlının üzerinde ya da içinde yaşayıp ona zarar vererek beslenen tür."},{"w":"ÇİMLENME","d":2,"s":"botanik","c":"Uyku hâlindeki tohumun su emerek embriyodan yeni sürgün vermesi."},{"w":"BOŞALTIM","d":2,"s":"anatomi","c":"Hücresel faaliyetler sonucu oluşan zararlı atıkların organizmadan atılması."},{"w":"EKOTON","d":2,"s":"ekoloji","c":"İki farklı ekosistemin kesişip tür çeşitliliğinin arttığı geçiş bölgesi."},{"w":"GENOM","d":3,"s":"genetik","c":"Bir organizmanın sahip olduğu kalıtsal bilginin eksiksiz bütünlüğü."},{"w":"STOMA","d":3,"s":"botanik","c":"Yaprak yüzeyinde açılıp kapanarak gaz alışverişi ve terlemeyi ayarlayan gözenek."},{"w":"KSİLEM","d":3,"s":"botanik","c":"Bitkilerde topraktan alınan su ve mineralleri yukarı taşıyan odun boruları."},{"w":"SİNAPS","d":3,"s":"anatomi","c":"İki sinir hücresi arasında kimyasal habercilerle iletişimin kurulduğu mikro boşluk."},{"w":"LİZOZOM","d":3,"s":"hucre","c":"Yıpranmış yapıları ve yabancı parçacıkları parçalayan hücre içi sindirim organeli."},{"w":"GENETİK","d":3,"s":"genetik","c":"Kalıtsal özelliklerin kuşaktan kuşağa nasıl aktarıldığını inceleyen bilim dalı."},{"w":"RİBOZOM","d":3,"s":"hucre","c":"Tüm canlı hücrelerde amino asitleri birleştirerek protein sentezleyen organel."},{"w":"ANTİKOR","d":3,"s":"mikro","c":"Vücuda giren yabancı molekülleri tanıyıp etkisizleştiren savunma proteini."},{"w":"PROTEİN","d":3,"s":"hucre","c":"Amino asit zincirlerinden oluşan, hücrenin yapı ve onarımında görevli büyük molekül."},{"w":"PİGMENT","d":3,"s":"botanik","c":"Işığın belirli dalga boylarını soğurup dokulara renk kazandıran biyolojik madde."},{"w":"ANTİJEN","d":3,"s":"mikro","c":"Bağışıklık sistemini uyararak kendine karşı savunma tepkisi başlatan yabancı molekül."},{"w":"FENOTİP","d":3,"s":"genetik","c":"Kalıtım ile çevrenin etkileşimi sonucu canlının dışarıdan gözlenen özellikleri."},{"w":"GENOTİP","d":3,"s":"genetik","c":"Bir bireyin belirli karakterler bakımından taşıdığı gen çiftlerinin tümü."},{"w":"MUTASYON","d":3,"s":"genetik","c":"Kalıtım materyalinin diziliminde kendiliğinden veya dış etkenle oluşan kalıcı değişim."},{"w":"KROMOZOM","d":3,"s":"genetik","c":"DNA zincirinin özel proteinler etrafında sıkıca sarılmasıyla oluşan kalıtım paketi."},{"w":"ÇEKİRDEK","d":3,"s":"hucre","c":"Ökaryot hücrelerde kalıtım bilgisini koruyan ve yönetimi sağlayan merkez yapı."},{"w":"KLOROFİL","d":3,"s":"botanik","c":"Bitkilere yeşil rengini veren ve güneş ışığını soğuran temel molekül."},{"w":"PLANKTON","d":3,"s":"ekoloji","c":"Su akıntılarıyla sürüklenen ve deniz besin zincirinin temelini kuran mikro canlılar."},{"w":"EKOSİSTEM","d":3,"s":"ekoloji","c":"Belirli bir alandaki canlı toplulukları ile cansız çevrenin oluşturduğu bütün."},{"w":"POPÜLASYON","d":3,"s":"ekoloji","c":"Aynı türden bireylerin belirli bir coğrafi bölgede oluşturduğu topluluk."},{"w":"FOTOSENTEZ","d":3,"s":"botanik","c":"Işık enerjisi yardımıyla karbondioksit ve sudan organik besin sentezleme olayı."},{"w":"ÖKARYOT","d":3,"s":"hucre","c":"Zarlı çekirdek ve gelişmiş organellere sahip olan karmaşık hücre tipi."},{"w":"PROKARYOT","d":3,"s":"mikro","c":"Kalıtsal materyali zarsız biçimde serbest duran ilkel yapılı tek hücreli grup."},{"w":"FERMANTASYON","d":3,"s":"mikro","c":"Oksijen kullanılmadan glikozun mayalar veya bakterilerce parçalanarak enerji üretmesi."},{"w":"SİRKADİYEN","d":3,"s":"anatomi","c":"Canlılarda uyku ve hormon salgısını 24 saatlik döngüyle düzenleyen iç saat."},{"w":"FLOEM","d":4,"s":"botanik","c":"Yapraklarda üretilen organik besini bitkinin tüm organlarına dağıtan soymuk boruları."},{"w":"KODON","d":4,"s":"genetik","c":"Mesajcı RNA üzerinde tek bir amino asidi şifreleyen üçlü baz dizisi."},{"w":"APOPTOZ","d":4,"s":"hucre","c":"Hasarlı veya yaşlı hücrelerin dokuya zarar vermeden yürüttüğü programlı ölüm."},{"w":"BİYOSFER","d":4,"s":"ekoloji","c":"Yeryüzünde canlı yaşamının sürdüğü kara, su ve hava katmanlarının tamamı."},{"w":"DİFÜZYON","d":4,"s":"hucre","c":"Maddelerin enerji harcanmadan çok yoğun ortamdan az yoğun ortama yayılması."},{"w":"SİMBİYOZ","d":4,"s":"ekoloji","c":"Farklı iki türün uzun süre yakın ve karşılıklı etkileşim içinde yaşaması."},{"w":"ENDEMİK","d":4,"s":"ekoloji","c":"Yeryüzünde yalnızca sınırlı ve özgün bir coğrafi bölgede doğal yaşayan tür."},{"w":"LİPİTLER","d":4,"s":"hucre","c":"Suda çözünmeyen, hücre zarının çatısını kuran ve yüksek enerji depolayan yağ grubu."},{"w":"NÜKLEOTİT","d":4,"s":"genetik","c":"Azotlu baz, beş karbonlu şeker ve fosfattan oluşan DNA yapı taşı."},{"w":"EPİDERMİS","d":4,"s":"anatomi","c":"Hem bitkilerin hem omurgalıların dış yüzeyini örten koruyucu üst doku tabakası."},{"w":"MUTUALİZM","d":4,"s":"ekoloji","c":"Birlikte yaşayan iki farklı türün her ikisinin de bu ortaklıktan fayda sağladığı ilişki."},{"w":"MİKORİZA","d":4,"s":"botanik","c":"Bitki kökleri ile toprak mantarları arasında kurulan besin alışverişli ortaklık."},{"w":"BAĞIŞIKLIK","d":4,"s":"mikro","c":"Organizmanın hastalık etkenlerini tanıyıp onlara karşı direnç geliştirme yeteneği."},{"w":"MİTOKONDRİ","d":4,"s":"hucre","c":"Oksijenli enerji üretiminin gerçekleştiği, çift zarlı hücre enerji santrali."},{"w":"SİTOPLAZMA","d":4,"s":"hucre","c":"Hücre zarı ile çekirdek arasını dolduran, organellerin içinde yüzdüğü yarı akışkan ortam."},{"w":"KLOROPLAST","d":4,"s":"botanik","c":"Bitki hücrelerinde ışık tepkimelerini yürüten ve kendi DNA'sına sahip organel."},{"w":"HEMOGLOBİN","d":4,"s":"anatomi","c":"Alyuvarlarda bulunan ve demir atomu sayesinde oksijen taşıyan solunum proteini."},{"w":"ADAPTASYON","d":4,"s":"ekoloji","c":"Bir canlının yaşadığı çevre koşullarında hayatta kalma şansını artıran kalıtsal uyum."},{"w":"HOMEOSTAZİ","d":4,"s":"anatomi","c":"Dış ortam değişse bile canlının iç sıcaklığını ve kimyasal dengesini sabit tutması."},{"w":"KEMOSENTEZ","d":4,"s":"mikro","c":"Işık yerine inorganik maddelerin oksidasyon enerjisiyle organik besin üretilmesi."},{"w":"EPİGENETİK","d":4,"s":"genetik","c":"DNA dizilimi değişmeden genlerin açılıp kapanma biçimindeki kalıtsal düzenlemeleri inceler."},{"w":"METABOLİZMA","d":4,"s":"hucre","c":"Bir canlıda gerçekleşen tüm yapım ve yıkım tepkimelerinin bütünü."},{"w":"TAKSONOMİ","d":4,"s":"ekoloji","c":"Canlı türlerini akrabalık ve ortak özelliklerine göre sınıflandıran bilim dalı."},{"w":"REJENERASYON","d":4,"s":"anatomi","c":"Hasar gören dokuların ya da kopan organların canlı tarafından yeniden onarılması."},{"w":"BİYOTOP","d":4,"s":"ekoloji","c":"Belirli bir canlı topluluğuna yaşam ortamı sunan tek tip çevresel bölge."}]},{"id":"genel_kultur","name":"Genel Kültür","icon":"★","accent":"#ffc857","desc":"Sanat, edebiyat, müzik, felsefe, sinema ve dünya kültürü","words":[{"w":"MÜZİK","d":1,"s":"muzik","c":"Seslerin ritim ve armoni içinde düzenlenmesiyle oluşan evrensel sanat."},{"w":"RESİM","d":1,"s":"gorsel","c":"Çizgi ve boyalarla yüzey üzerinde görsel anlatım kurma sanatı."},{"w":"ROMAN","d":1,"s":"edebiyat","c":"Geniş zaman ve karakter kadrosuyla kurgulanmış uzun anlatı türü."},{"w":"MASAL","d":1,"s":"edebiyat","c":"Olağanüstü kahramanların yer aldığı, kuşaktan kuşağa aktarılan sözlü anlatı."},{"w":"SAHNE","d":1,"s":"sahne","c":"Oyuncuların seyirci karşısında performans sergilediği yükseltilmiş alan."},{"w":"SERGİ","d":1,"s":"gorsel","c":"Sanat eserlerinin belirli bir düzenle izleyicilere sunulduğu etkinlik."},{"w":"MİRAS","d":1,"s":"toplum","c":"Geçmiş kuşakların gelecek nesillere bıraktığı maddi veya kültürel değerler."},{"w":"TÜRKÜ","d":1,"s":"muzik","c":"Halkın sevincini, özlemini ve olaylarını yöresel ezgilerle anlatan sözlü müzik."},{"w":"RİTİM","d":1,"s":"muzik","c":"Müzikte ses ve susların zaman içindeki düzenli vurgu akışı."},{"w":"TUVAL","d":1,"s":"gorsel","c":"Ressamların üzerine yağlı boya veya akrilik çalıştığı gerilmiş dokuma bez."},{"w":"KEMAN","d":1,"s":"muzik","c":"Dört telli, omuzda tutularak yayla çalınan orkestranın en tiz yaylı çalgısı."},{"w":"DEKOR","d":1,"s":"sahne","c":"Tiyatro veya sinemada olayın geçtiği mekânı görsel olarak kuran düzenleme."},{"w":"DENEME","d":1,"s":"edebiyat","c":"Bir yazarın kişisel görüşlerini kanıt zorunluluğu olmadan samimi dille aktardığı yazı türü."},{"w":"KÜLTÜR","d":1,"s":"toplum","c":"Bir toplumun tarih boyunca ürettiği inanç, sanat, gelenek ve bilgi birikimi."},{"w":"HEYKEL","d":1,"s":"gorsel","c":"Taş, ahşap veya metalin yontulup biçimlendirilmesiyle üretilen üç boyutlu eser."},{"w":"SİNEMA","d":1,"s":"sahne","c":"Hareketli görüntü ve sesin birleşimiyle hikâye anlatan yedinci sanat."},{"w":"DESTAN","d":1,"s":"edebiyat","c":"Toplumları derinden etkileyen büyük olayları kahramanlık ekseninde anlatan uzun eser."},{"w":"PİYANO","d":1,"s":"muzik","c":"Tuşlara basıldığında keçe çekiçlerin tellere vurmasıyla ses çıkaran çalgı."},{"w":"ŞÖVALE","d":1,"s":"gorsel","c":"Ressamın çalışırken tablosunu üzerine yerleştirdiği üç ayaklı sehpa."},{"w":"REKLAM","d":1,"s":"toplum","c":"Bir ürün, hizmet ya da fikri geniş kitlelere duyurmayı amaçlayan iletişim çalışması."},{"w":"MİZAH","d":1,"s":"edebiyat","c":"Gülünç ve ince çelişkileri zekice vurgulayarak düşündüren anlatım sanatı."},{"w":"KAFİYE","d":1,"s":"edebiyat","c":"Şiirde dize sonlarındaki anlamca farklı ancak sesçe uyumlu hece benzerliği."},{"w":"GÖLGE","d":1,"s":"sahne","c":"Karagöz ve Hacivat geleneğinde perdeye yansıtılarak oynatılan tiyatro türü."},{"w":"DERGİ","d":1,"s":"toplum","c":"Belirli aralıklarla yayımlanan, sanat, bilim veya güncel yazılar içeren süreli yayın."},{"w":"SÖZLÜK","d":1,"s":"edebiyat","c":"Bir dildeki kelimelerin anlamlarını, kökenlerini ve kullanımlarını alfabetik sıralayan kitap."},{"w":"OPERA","d":2,"s":"sahne","c":"Metninin tamamı ya da büyük bölümü şarkı ve orkestra eşliğinde sahnelenen oyun."},{"w":"BESTE","d":2,"s":"muzik","c":"Bir müzisyenin notalarla özgün biçimde oluşturduğu müzik eseri."},{"w":"GURME","d":2,"s":"toplum","c":"Yemek sanatının inceliklerinden anlayan, tat konusunda seçici uzman."},{"w":"MAKAM","d":2,"s":"muzik","c":"Geleneksel Türk müziğinde bir eserin seyir ve dizi kurallarını belirleyen kalıp."},{"w":"KULİS","d":2,"s":"sahne","c":"Sahne arkasında oyuncuların hazırlandığı ve sırasını beklediği gizli alan."},{"w":"FİGÜR","d":2,"s":"gorsel","c":"Resim veya dansta belirli bir duruşu ya da insan biçimini yansıtan öge."},{"w":"KONSER","d":2,"s":"muzik","c":"Müzisyenlerin bir topluluk önünde canlı performans sunduğu dinleti."},{"w":"MİMARİ","d":2,"s":"gorsel","c":"İşlev ile estetiği birleştirerek yapı ve mekân tasarlama sanatı."},{"w":"MOZAİK","d":2,"s":"gorsel","c":"Küçük renkli taş veya cam parçalarının yan yana dizilmesiyle yapılan süsleme."},{"w":"PORTRE","d":2,"s":"gorsel","c":"Bir kişinin yüz ifadesini ve kişiliğini merkeze alan resim veya fotoğraf türü."},{"w":"SENARYO","d":2,"s":"sahne","c":"Bir filmin sahnelerini, diyaloglarını ve kamera akışını yazılı kuran ana metin."},{"w":"TİYATRO","d":2,"s":"sahne","c":"İnsan yaşamını canlı oyunculukla izleyici önünde yeniden canlandıran sanat dalı."},{"w":"FELSEFE","d":2,"s":"felsefe","c":"Varlık, bilgi ve değer üzerine akıl yürütmeye dayalı sistemli düşünme geleneği."},{"w":"SENFONİ","d":2,"s":"muzik","c":"Genellikle dört bölümden oluşan, büyük orkestra için yazılmış kapsamlı eser."},{"w":"FOLKLOR","d":2,"s":"toplum","c":"Bir halkın gelenek, türkü, dans ve inanışlarını inceleyen bilim ve kültür alanı."},{"w":"AKUSTİK","d":2,"s":"muzik","c":"Kapalı bir mekânda sesin yayılma, yankılanma ve işitilme kalitesi."},{"w":"SERAMİK","d":2,"s":"gorsel","c":"Kilin biçimlendirilip yüksek ısıda fırınlanmasıyla üretilen sanat ve zanaat dalı."},{"w":"KOMEDYA","d":2,"s":"sahne","c":"Toplumun aksayan yanlarını güldürü ögeleriyle sahneye taşıyan klasik tiyatro türü."},{"w":"TRAGEDYA","d":2,"s":"sahne","c":"İnsanın yazgı ve ahlaki çatışmalarını ağırbaşlı bir dille işleyen antik sahne türü."},{"w":"EDEBİYAT","d":2,"s":"edebiyat","c":"Duygu ve düşünceleri dilin estetik olanaklarıyla kalıcı eserlere dönüştüren sanat."},{"w":"BELGESEL","d":2,"s":"sahne","c":"Gerçek kişi, doğa veya olayları kurgusuz biçimde araştırıp aktaran sinema türü."},{"w":"ATÖLYE","d":2,"s":"gorsel","c":"Sanatçı ve zanaatkârların üretim yaptığı, uygulama odaklı çalışma mekânı."},{"w":"ARMONİ","d":2,"s":"muzik","c":"Birden fazla notanın aynı anda tınlayarak oluşturduğu uyumlu çok seslilik."},{"w":"PANTOMİM","d":2,"s":"sahne","c":"Hiç söz kullanmadan yalnızca mimik ve beden diliyle öykü anlatan sahne sanatı."},{"w":"MANİFESTO","d":2,"s":"felsefe","c":"Bir sanat akımının veya düşünce hareketinin ilkelerini açıkça ilan eden bildiri."},{"w":"BAROK","d":3,"s":"gorsel","c":"17. yüzyıl Avrupa'sında gösterişli süsleme ve güçlü ışık-gölgeyle öne çıkan akım."},{"w":"FRESK","d":3,"s":"gorsel","c":"Henüz ıslak olan kireç sıva üzerine boyaların emdirilmesiyle yapılan duvar resmi."},{"w":"SONAT","d":3,"s":"muzik","c":"Genellikle piyano veya tek bir çalgı için üç-dört bölümde yazılan klasik müzik formu."},{"w":"KÜBİZM","d":3,"s":"gorsel","c":"Nesneleri geometrik parçalara ayırıp birden çok açıdan aynı anda gösteren akım."},{"w":"HİCİV","d":3,"s":"edebiyat","c":"Kişi veya toplumsal bozuklukları keskin bir iğneleme diliyle eleştiren yazı türü."},{"w":"ESTETİK","d":3,"s":"felsefe","c":"Güzelliğin doğasını ve sanatsal beğeninin ilkelerini sorgulayan felsefe dalı."},{"w":"KÜRATÖR","d":3,"s":"gorsel","c":"Bir müze koleksiyonunu ya da sergiyi kavramsal bütünlük içinde düzenleyen uzman."},{"w":"METAFOR","d":3,"s":"edebiyat","c":"Bir kavramı ortak bir özelliği üzerinden başka bir kavramla anlatan güçlü söz sanatı."},{"w":"MONOLOG","d":3,"s":"sahne","c":"Sahnedeki bir karakterin iç dünyasını tek başına uzun bir konuşmayla aktarması."},{"w":"KONÇERTO","d":3,"s":"muzik","c":"Tek bir solist çalgı ile orkestra arasındaki diyalog üzerine kurulu klasik eser."},{"w":"ORKESTRA","d":3,"s":"muzik","c":"Yaylı, üflemeli ve vurmalı çalgıların bir şef yönetiminde birleştiği büyük topluluk."},{"w":"MİTOLOJİ","d":3,"s":"toplum","c":"Eski toplumların evrenin yaratılışı ve tanrılar hakkındaki söylenceler bütünü."},{"w":"RÖNESANS","d":3,"s":"gorsel","c":"15. yüzyılda İtalya'da başlayarak sanat ve bilimde yeniden doğuş getiren dönem."},{"w":"ANTOLOJİ","d":3,"s":"edebiyat","c":"Çeşitli yazarların seçkin eserlerinin tek bir ciltte toplanmasıyla oluşan seçki."},{"w":"RETORİK","d":3,"s":"felsefe","c":"Dinleyiciyi ikna etme ve etkili, düzenli konuşma kurma sanatı."},{"w":"ÜTOPYA","d":3,"s":"felsefe","c":"Kusursuz bir adalet ve düzen hayaliyle kurgulanan ideal toplum tasarımı."},{"w":"DİSTOPYA","d":3,"s":"edebiyat","c":"Baskıcı yönetim ve karanlık bir gelecek senaryosunu anlatan kurgu türü."},{"w":"ARKEOLOJİ","d":3,"s":"toplum","c":"Geçmiş uygarlıkları toprak ve su altından çıkarılan kalıntılarla araştıran bilim."},{"w":"BİYOGRAFİ","d":3,"s":"edebiyat","c":"Tanınmış bir kişinin yaşam öyküsünü belgelere dayanarak aktaran yazı türü."},{"w":"GASTRONOMİ","d":3,"s":"toplum","c":"Yemek kültürü, malzeme bilimi ve mutfak sanatları arasındaki ilişkiyi inceler."},{"w":"NATÜRMORT","d":3,"s":"gorsel","c":"Meyve, çiçek veya eşya gibi cansız nesnelerin düzenlendiği resim türü."},{"w":"DOĞAÇLAMA","d":3,"s":"sahne","c":"Önceden yazılmış bir metne bağlı kalmadan anlık yaratıcılıkla icra edilen performans."},{"w":"REPERTUVAR","d":3,"s":"muzik","c":"Bir sanatçının veya topluluğun sahnelemeye hazır tuttuğu eserler dağarcığı."},{"w":"SÜRREALİZM","d":3,"s":"gorsel","c":"Bilinçaltı ve düş imgelerini akıl sınırlarının ötesine taşıyan 20. yüzyıl akımı."},{"w":"EMPİRİZM","d":3,"s":"felsefe","c":"Bilginin tek güvenilir kaynağının duyu deneyimi ve gözlem olduğunu savunan görüş."},{"w":"VİTRAL","d":4,"s":"gorsel","c":"Kurşun şeritlerle birleştirilmiş renkli camlardan oluşan ışık geçirgen pencere sanatı."},{"w":"ALLEGORİ","d":4,"s":"edebiyat","c":"Soyut bir fikrin baştan sona simgesel karakter ve olaylarla canlandırılması."},{"w":"MİNYATÜR","d":4,"s":"gorsel","c":"Perspektiften çok ince işçilikle el yazmalarını süsleyen geleneksel resim."},{"w":"FİLOLOJİ","d":4,"s":"edebiyat","c":"Yazılı metinler üzerinden dillerin tarihsel gelişimini ve yapısını inceleyen disiplin."},{"w":"KÜLLİYAT","d":4,"s":"edebiyat","c":"Bir yazarın ya da düşünürün yayımlanmış bütün eserlerinin eksiksiz toplamı."},{"w":"LİBRETTO","d":4,"s":"muzik","c":"Bir opera veya müzikalin şarkı sözlerini ve diyaloglarını içeren tam metin."},{"w":"HERALDİK","d":4,"s":"toplum","c":"Tarihî aile, kent ve devlet armalarının anlamlarını ve kurallarını inceleyen dal."},{"w":"EPİGRAFİ","d":4,"s":"toplum","c":"Taş, mermer veya metal üzerine kazınmış eski yazıtları okuyup yorumlayan bilim."},{"w":"KALİGRAFİ","d":4,"s":"gorsel","c":"Harfleri belirli oranlar ve estetik akışla sanatsal biçimde yazma ustalığı."},{"w":"ETİMOLOJİ","d":4,"s":"edebiyat","c":"Sözcüklerin kökenini ve yüzyıllar içindeki anlam değişimlerini araştıran dal."},{"w":"SOSYOLOJİ","d":4,"s":"toplum","c":"İnsan topluluklarının yapısını, kurumlarını ve değişim dinamiklerini inceleyen bilim."},{"w":"DİPLOMASİ","d":4,"s":"toplum","c":"Devletler arası ilişkileri çatışma yerine müzakereyle yürütme sanatı ve yöntemi."},{"w":"DİYALEKTİK","d":4,"s":"felsefe","c":"Tez ve antitez çatışması üzerinden daha üst bir senteze ulaşan felsefi yöntem."},{"w":"ONTOLOJİ","d":4,"s":"felsefe","c":"Var olmanın temel doğasını ve kategorilerini araştıran ana felsefe alanı."},{"w":"KOREOGRAFİ","d":4,"s":"sahne","c":"Dans hareketlerinin müzik ve sahne düzenine göre adım adım tasarlanması."},{"w":"NUMİZMATİK","d":4,"s":"toplum","c":"Eski madeni paraları ve madalyonları tarihsel açıdan inceleyen uzmanlık alanı."},{"w":"DRAMATURJİ","d":4,"s":"sahne","c":"Bir sahne metninin kurgusunu, çatışmasını ve temsil biçimini çözümleyen sanat kuramı."},{"w":"VİRTÜÖZLÜK","d":4,"s":"muzik","c":"Bir müzik aletinde olağanüstü teknik ustalık ve hâkimiyet sergileme düzeyi."},{"w":"ANSİKLOPEDİ","d":4,"s":"toplum","c":"İnsan bilgisini alfabetik ya da konusal düzenle özetleyen kapsamlı başvuru eseri."},{"w":"ANTROPOLOJİ","d":4,"s":"toplum","c":"İnsanın biyolojik evrimini ve farklı toplumların kültürel çeşitliliğini inceleyen bilim."},{"w":"PALEOGRAFYA","d":4,"s":"toplum","c":"Eski çağlara ait el yazısı biçimlerini ve alfabe evrimini çözümleyen bilim."},{"w":"EPİSTEMOLOJİ","d":4,"s":"felsefe","c":"Bilginin kaynağını, sınırlarını ve doğruluk ölçütlerini irdeleyen bilgi felsefesi."},{"w":"KONTRAPUAN","d":4,"s":"muzik","c":"Bağımsız melodik çizgilerin birbirleriyle uyumlu biçimde örülmesi tekniği."},{"w":"İKONOGRAFİ","d":4,"s":"gorsel","c":"Sanat eserlerindeki görsel simgelerin ve temaların tarihsel anlamlarını çözümler."},{"w":"POLİFONİ","d":4,"s":"muzik","c":"Eşit öneme sahip birden fazla ezginin aynı anda ilerlediği çok sesli doku."}]},{"id":"hayvanlar","name":"Hayvanlar","icon":"✦","accent":"#ff9f68","desc":"Memeliler, kuşlar, deniz canlıları, sürüngenler, böcekler ve nadir türler","words":[{"w":"ASLAN","d":1,"s":"memeli","c":"Savanlarda sürü hâlinde yaşayan, erkekleri gür yeleli büyük kedigil."},{"w":"KÖPEK","d":1,"s":"memeli","c":"Keskin koku alma duyusu ve sadakatiyle bilinen evcil memeli."},{"w":"KOYUN","d":1,"s":"memeli","c":"Yünü ve sütü için beslenen, sürü güdüsü güçlü geviş getiren hayvan."},{"w":"HOROZ","d":1,"s":"kus","c":"Gün ağarırken ötüşüyle tanınan, ibikli kümes kuşu."},{"w":"TAVUK","d":1,"s":"kus","c":"Kısa mesafeler dışında uçamayan, yumurtasıyla bilinen evcil kuş."},{"w":"TİLKİ","d":1,"s":"memeli","c":"Kabarık kuyruğu ve kurnazlığıyla masallara konu olan yabani köpekgil."},{"w":"ZEBRA","d":1,"s":"memeli","c":"Her bireyde parmak izi gibi benzersiz siyah-beyaz çizgilere sahip Afrika atı."},{"w":"PANDA","d":1,"s":"memeli","c":"Beslenmesinin neredeyse tamamını bambu filizlerinin oluşturduğu siyah-beyaz ayı."},{"w":"YUNUS","d":1,"s":"deniz","c":"Ses dalgalarıyla yön bulan, zekâsı ve sosyal yaşamıyla ünlü deniz memelisi."},{"w":"GEYİK","d":1,"s":"memeli","c":"Erkekleri her yıl dökülüp yeniden uzayan dallı boynuzlar taşıyan orman hayvanı."},{"w":"ÖRDEK","d":1,"s":"kus","c":"Perdeli ayakları ve su geçirmez tüyleriyle göllerde yüzen yassı gagalı kuş."},{"w":"YILAN","d":1,"s":"surungen","c":"Bacaksız uzun gövdesiyle sürünerek ilerleyen ve deri değiştiren sürüngen."},{"w":"SİNEK","d":1,"s":"bocek","c":"Tek çift kanatla çok hızlı manevra yapabilen ve petek gözlü küçük böcek."},{"w":"BÖCEK","d":1,"s":"bocek","c":"Altı bacaklı ve dış iskeletli, yeryüzünde tür sayısı en zengin omurgasız sınıfı."},{"w":"KAPLAN","d":1,"s":"memeli","c":"Asya ormanlarında tek başına avlanan, turuncu üzerine koyu çizgili en iri kedigil."},{"w":"KARTAL","d":1,"s":"kus","c":"Yüksek kayalıklara yuva kuran, keskin görüşlü büyük yırtıcı kuş."},{"w":"TAVŞAN","d":1,"s":"memeli","c":"Uzun kulakları ve güçlü arka bacaklarıyla zıplayarak kaçan otçul memeli."},{"w":"SERÇE","d":1,"s":"kus","c":"Şehir parklarından tarlalara kadar insanlara yakın yaşayan küçük kahverengi kuş."},{"w":"KUMRU","d":1,"s":"kus","c":"Boynunda koyu halkası bulunan ve yumuşak sesiyle tanınan güvercingil."},{"w":"YARASA","d":1,"s":"memeli","c":"Gerçek anlamda kanat çırparak uçabilen tek memeli grubu."},{"w":"BALIK","d":1,"s":"deniz","c":"Solungaçlarıyla sudaki oksijeni alan, yüzgeçli soğukkanlı omurgalı."},{"w":"KARGA","d":1,"s":"kus","c":"Yüzleri hatırlayabilen ve problem çözme becerisi yüksek siyah zeki kuş."},{"w":"KURBAĞA","d":1,"s":"surungen","c":"İribaş olarak suda başlayıp yetişkinlikte hem karada hem suda yaşayan amfibi."},{"w":"KELEBEK","d":1,"s":"bocek","c":"Tırtıl ve koza evrelerinden geçip pul kaplı renkli kanatlara kavuşan böcek."},{"w":"KARINCA","d":1,"s":"bocek","c":"Kendi ağırlığının kat kat fazlasını taşıyabilen, koloniler hâlinde yaşayan sosyal böcek."},{"w":"KİRPİ","d":2,"s":"memeli","c":"Tehlike anında top gibi kıvrılarak sırtındaki dikenlerle kendini koruyan memeli."},{"w":"ŞAHİN","d":2,"s":"kus","c":"Geniş kanatlarıyla gökyüzünde daireler çizip avını gözleyen gündüz yırtıcısı."},{"w":"DOĞAN","d":2,"s":"kus","c":"Avına pike yaparken yeryüzündeki en yüksek hıza ulaşabilen yırtıcı kuş."},{"w":"SUAYGIRI","d":2,"s":"memeli","c":"Gündüzleri Afrika nehirlerinde serinleyip geceleri karada otlayan dev memeli."},{"w":"ZÜRAFA","d":2,"s":"memeli","c":"Yedi boyun omuru insanla aynı sayıda olmasına rağmen dünyanın en uzun kara hayvanı."},{"w":"TİMSAH","d":2,"s":"surungen","c":"Suyun yüzeyinde yalnızca gözleri ve burnu görünerek pusu kuran zırhlı sürüngen."},{"w":"MAYMUN","d":2,"s":"memeli","c":"Ağaç dalları arasında çevikçe hareket edebilen, sosyal yapılı primat."},{"w":"BALİNA","d":2,"s":"deniz","c":"Akciğerle soluk alıp veren, yeryüzünde yaşamış en dev memeli grubu."},{"w":"LEYLEK","d":2,"s":"kus","c":"Uzun kırmızı bacaklı, baharda sıcak bölgelerden göç ederek gelen kuş."},{"w":"BAYKUŞ","d":2,"s":"kus","c":"Başını neredeyse tam tur döndürebilen ve sessizce uçan gece yırtıcısı."},{"w":"CEYLAN","d":2,"s":"memeli","c":"İnce bacakları ve yüksek sıçrayışlarıyla avcılardan kaçan zarif toynaklı."},{"w":"SİNCAP","d":2,"s":"memeli","c":"Kış için kabuklu yemişleri toprağa saklayan, gür kuyruklu ağaç kemirgeni."},{"w":"KUNDUZ","d":2,"s":"memeli","c":"Keskin dişleriyle ağaç devirip akarsularda ahşap barajlar kuran kemirgen."},{"w":"YENGEÇ","d":2,"s":"deniz","c":"Sert kabuklu, güçlü kıskaçlı ve çoğunlukla yan yan yürüyen on bacaklı."},{"w":"İSTAKOZ","d":2,"s":"deniz","c":"Deniz tabanında yaşayan, iki büyük kıskaçlı uzun gövdeli kabuklu."},{"w":"PENGUEN","d":2,"s":"kus","c":"Kanatları yüzgece dönüşmüş, Güney Yarımküre'ye özgü uçamayan deniz kuşu."},{"w":"KANGURU","d":2,"s":"memeli","c":"Yavrusunu karnındaki kesede büyüten, güçlü arka bacaklarıyla zıplayan keseli."},{"w":"ÖRÜMCEK","d":2,"s":"bocek","c":"Sekiz bacaklı, salgıladığı ipek iplikle avını yakalamak için ağ ören eklembacaklı."},{"w":"ÇEKİRGE","d":2,"s":"bocek","c":"Güçlü arka bacaklarıyla uzun sıçrayışlar yapan ve sürtünmeyle ses çıkaran böcek."},{"w":"PAPAĞAN","d":2,"s":"kus","c":"Kıvrık gagalı, parlak tüylü ve insan seslerini taklit edebilen tropikal kuş."},{"w":"KÖSTEBEK","d":2,"s":"memeli","c":"Kürek biçimli ön pençeleriyle yer altında uzun tüneller kazan kadife tüylü memeli."},{"w":"AKBABA","d":2,"s":"kus","c":"Doğanın temizlikçisi olarak leşle beslenen, geniş kanat açıklıklı iri kuş."},{"w":"PORSUK","d":2,"s":"memeli","c":"Yüzündeki siyah-beyaz şeritleriyle tanınan, geniş yer altı yuvaları kazan sansargil."},{"w":"MİDYE","d":2,"s":"deniz","c":"Kıyılardaki kayalara tutunarak yaşayan, iki kapaklı koyu kabuklu deniz yumuşakçası."},{"w":"SALYANGOZ","d":2,"s":"bocek","c":"Sırtında spiral kabuk taşıyan, nemli ortamlarda yavaşça süzülen yumuşakça."},{"w":"VAŞAK","d":3,"s":"memeli","c":"Kulak uçlarındaki siyah püsküller ve kısa kuyruğuyla seçilen yabani kedi."},{"w":"KOALA","d":3,"s":"memeli","c":"Günün büyük bölümünü okaliptüs dallarında uyuyarak geçiren Avustralya keselisi."},{"w":"LEOPAR","d":3,"s":"memeli","c":"Avını diğer yırtıcılardan korumak için ağaç dallarına çıkarabilen benekli kedigil."},{"w":"İGUANA","d":3,"s":"surungen","c":"Tropikal Amerika'da yaşayan, sırtında tarak benzeri çıkıntıları olan iri kertenkele."},{"w":"PİRANA","d":3,"s":"deniz","c":"Güney Amerika nehirlerinde sürü hâlinde dolaşan, jilet keskinliğinde dişli balık."},{"w":"JAGUAR","d":3,"s":"memeli","c":"Amerika kıtasının en güçlü çeneli ve suyu seven büyük benekli kedigili."},{"w":"VATOZ","d":3,"s":"deniz","c":"Yassı kanatlı gövdesiyle deniz tabanında süzülen kıkırdaklı balık."},{"w":"AHTAPOT","d":3,"s":"deniz","c":"Üç kalbi, mavi kanı ve renk değiştirme yeteneği bulunan sekiz kollu canlı."},{"w":"PELİKAN","d":3,"s":"kus","c":"Alt gagasının altındaki esnek kese ile su içinden balık kepçeleyen iri kuş."},{"w":"TURNA","d":3,"s":"kus","c":"Uzun bacaklı, V düzeninde göç eden ve halk kültüründe zarafetiyle anılan kuş."},{"w":"AKREP","d":3,"s":"bocek","c":"Kıvrık kuyruğunun ucunda zehirli iğne taşıyan ve morötesi ışıkta parlayan araknid."},{"w":"FLAMİNGO","d":3,"s":"kus","c":"Pembe rengini beslendiği karides ve alglerdeki maddelerden alan uzun boyunlu kuş."},{"w":"GERGEDAN","d":3,"s":"memeli","c":"Burnunun üzerinde kemik değil sıkışmış keratinden oluşan boynuz taşıyan kalın derili."},{"w":"ŞEMPANZE","d":3,"s":"memeli","c":"Doğada dal ve taş gibi basit aletler kullanabilen, insana genetik olarak en yakın primat."},{"w":"ALBATROS","d":3,"s":"kus","c":"Açık okyanus rüzgârlarında kanat çırpmadan saatlerce süzülebilen dev deniz kuşu."},{"w":"YUSUFÇUK","d":3,"s":"bocek","c":"Dört saydam kanadını ayrı hareket ettirip havada geri uçabilen çevik böcek."},{"w":"KALAMAR","d":3,"s":"deniz","c":"Mürekkep püskürterek kaçan, on kollu ve jet itişiyle yüzen deniz yumuşakçası."},{"w":"DENİZANASI","d":3,"s":"deniz","c":"Beyni ve kalbi bulunmayan, şemsiye biçimli saydam ve yakıcı dokunaçlı canlı."},{"w":"BUKALEMUN","d":3,"s":"surungen","c":"İki gözünü birbirinden bağımsız hareket ettirebilen ve derisinin tonunu değiştiren sürüngen."},{"w":"KERTENKELE","d":3,"s":"surungen","c":"Tehlike anında kuyruğunu bırakıp sonradan yenileyebilen dört ayaklı sürüngen."},{"w":"KAPLUMBAĞA","d":3,"s":"surungen","c":"Kaburgalarıyla bütünleşmiş kemiksi zırhını ömür boyu sırtında taşıyan sürüngen."},{"w":"KIRLANGIÇ","d":3,"s":"kus","c":"Çatal kuyruklu, uçarken böcek yakalayan ve çamurdan yuva ören göçmen kuş."},{"w":"TUKAN","d":3,"s":"kus","c":"Gövdesine oranla devasa ama içi hafif süngerimsi renkli gagasıyla ünlü orman kuşu."},{"w":"DUGONG","d":3,"s":"deniz","c":"Hint-Pasifik kıyılarında yalnızca deniz çayırlarıyla beslenen barışçıl deniz ineği."},{"w":"MANTİS","d":3,"s":"bocek","c":"Ön bacaklarını dua eder gibi katlayıp avını pusuyla yakalayan kamufle böcek."},{"w":"LEMUR","d":4,"s":"nadir","c":"Doğal olarak yalnızca Madagaskar Adası'nda yaşayan, uzun halkalı kuyruklu primat."},{"w":"TAPİR","d":4,"s":"nadir","c":"Kısa ve esnek hortumuyla tropikal ormanlarda yaprak toplayan utangaç memeli."},{"w":"OKAPİ","d":4,"s":"nadir","c":"Bacakları zebra gibi çizgili olmasına rağmen zürafanın yaşayan tek yakın akrabası."},{"w":"KAKADU","d":4,"s":"kus","c":"Duygu durumuna göre başındaki gösterişli sorgucunu açıp kapatan Avustralya kuşu."},{"w":"MİRKET","d":4,"s":"nadir","c":"Çöl kolonilerinde nöbetçi bırakıp arka ayakları üzerinde dikilerek etrafı gözetleyen memeli."},{"w":"NARVAL","d":4,"s":"deniz","c":"Kuzey Kutbu sularında yaşayan ve spiral şeklinde tek uzun dişi boynuza benzeyen balina."},{"w":"MANATİ","d":4,"s":"deniz","c":"Sıcak nehir ve kıyılarda yavaşça yüzüp su bitkileriyle beslenen yuvarlak kuyruklu memeli."},{"w":"KOBRA","d":4,"s":"surungen","c":"Tehlike anında boyun derisini genişleterek başlık biçimi oluşturan zehirli yılan."},{"w":"SEMENDER","d":4,"s":"surungen","c":"Kopan uzuvlarını yenileyebilen, nemli ortamlara bağlı kuyruklu amfibi."},{"w":"PANGOLİN","d":4,"s":"nadir","c":"Vücudu üst üste binmiş sert pullarla kaplı, tehlike anında top olan tek pullu memeli."},{"w":"AKSOLOTL","d":4,"s":"surungen","c":"Başkalaşım geçirmeden yaşamı boyunca larva özellikleriyle suda kalan Meksika amfibisi."},{"w":"DENİZATI","d":4,"s":"deniz","c":"Yumurtaları dişiden alıp karnındaki kesede kuluçkaya yatıran erkekleriyle ünlü balık."},{"w":"KAPİBARA","d":4,"s":"nadir","c":"Güney Amerika sulak alanlarında sosyal sürülerle yaşayan, dünyanın en iri kemirgeni."},{"w":"TERMİT","d":4,"s":"bocek","c":"Selülozu sindirebilen ve metrelerce yüksekliğinde havalandırmalı toprak kuleler kuran böcek."},{"w":"ARMADİLLO","d":4,"s":"nadir","c":"Sırtını koruyan kemiksi plakaları bulunan, toprağı kazarak böcek arayan Amerikan memelisi."},{"w":"ORANGUTAN","d":4,"s":"memeli","c":"Kızıl tüylü, yaşamının neredeyse tamamını Borneo ve Sumatra ağaçlarında geçiren büyük maymun."},{"w":"TARANTULA","d":4,"s":"bocek","c":"İri tüylü gövdeli, ağ kurmak yerine yuvasından çıkarak avlanan büyük örümcek."},{"w":"TARDİGRAD","d":4,"s":"nadir","c":"Uzay boşluğu ve aşırı radyasyona bile dayanabilen mikroskobik su ayısı."},{"w":"NOTİLUS","d":4,"s":"deniz","c":"Logaritmik spiral biçimli odacıklı kabuğuyla derin sularda yaşayan antik kafadanbacaklı."},{"w":"ORNİTORENK","d":4,"s":"nadir","c":"Ördek gagasına benzeyen ağzıyla yumurtlayarak üreyen, Avustralya'ya özgü zehirli memeli."},{"w":"SİVRİSİNEK","d":4,"s":"bocek","c":"Yalnızca dişileri yumurta gelişimi için kan emen, ince uzun bacaklı böcek."},{"w":"AĞAÇKAKAN","d":4,"s":"kus","c":"Darbe emici kafatası sayesinde ağaç gövdelerini hızla delip larva çıkaran kuş."},{"w":"SİNEKKUŞU","d":4,"s":"kus","c":"Saniyede onlarca kez kanat çırparak havada asılı kalıp çiçek özü emen minik kuş."},{"w":"KARINCAYİYEN","d":4,"s":"nadir","c":"Dişsiz uzun burnu ve yapışkan diliyle yuvalardan günde binlerce böcek toplayan memeli."},{"w":"KILIÇBALIĞI","d":4,"s":"deniz","c":"Üst çenesi uzun yassı bir mızrağa dönüşmüş, açık denizlerin çok hızlı avcı balığı."}]},{"id":"kimya","name":"Kimya","icon":"⚗","accent":"#b9a1ff","desc":"Laboratuvar, tepkimeler, madde halleri, atom bağları, organik ve elementler","words":[{"w":"BUHAR","d":1,"s":"madde","c":"Sıvının ısı alarak gaz fazına geçmesiyle oluşan fiziksel hâl."},{"w":"ERİME","d":1,"s":"madde","c":"Katı bir maddenin ısı alarak düzenli yapısını kaybedip akışkanlaşması."},{"w":"DONMA","d":1,"s":"madde","c":"Sıvı maddenin çevreye ısı vererek katı hâle geçiş süreci."},{"w":"YANMA","d":1,"s":"tepkime","c":"Bir maddenin oksijenle hızla birleşip ısı ve ışık açığa çıkarması."},{"w":"BEHER","d":1,"s":"lab","c":"Laboratuvarda sıvı karıştırmak ve ısıtmak için kullanılan ağızlı silindir cam kap."},{"w":"PİPET","d":1,"s":"lab","c":"Az miktardaki sıvıyı hassas hacimle aktarmaya yarayan ince cam boru."},{"w":"BÜRET","d":1,"s":"lab","c":"Altında musluğu bulunan ve damla damla sıvı eklemeyi sağlayan dereceli tüp."},{"w":"SABUN","d":1,"s":"organik","c":"Bitkisel veya hayvansal yağların bazlarla tepkimesinden elde edilen temizleyici."},{"w":"ALKOL","d":1,"s":"organik","c":"Yapısında hidroksil grubu barındıran, dezenfektan ve çözücü olarak kullanılan bileşik."},{"w":"GÜBRE","d":1,"s":"organik","c":"Toprağa azot ve fosfor gibi besin maddeleri kazandırmak için eklenen kimyasal."},{"w":"PASLANMA","d":1,"s":"tepkime","c":"Metallerin nemli havada oksijenle yavaş tepkimeye girerek yüzeyde oksit tabakası kurması."},{"w":"SÜZME","d":1,"s":"lab","c":"Katı parçacıkları sıvıdan ayırmak için gözenekli kâğıt veya elek kullanma işlemi."},{"w":"ALAŞIM","d":1,"s":"madde","c":"En az biri metal olan birden fazla elementin eritilerek oluşturduğu homojen karışım."},{"w":"ÇÖKELTİ","d":1,"s":"tepkime","c":"İki çözelti karıştırıldığında kabın dibinde biriken çözünmez katı madde."},{"w":"TERAZİ","d":1,"s":"lab","c":"Deney öncesinde maddelerin kütlesini hassas biçimde ölçen temel araç."},{"w":"ÇÖZÜCÜ","d":1,"s":"madde","c":"Bir çözeltide miktarı genellikle daha fazla olan ve diğer maddeyi dağıtan ortam."},{"w":"NİŞASTA","d":1,"s":"organik","c":"Bitkilerin glikozu depoladığı, iyot damlatıldığında koyu maviye dönen polimer."},{"w":"REÇİNE","d":1,"s":"organik","c":"Ağaçlardan sızan veya sentetik üretilen, vernik ve yapıştırıcılarda kullanılan madde."},{"w":"KAUÇUK","d":1,"s":"organik","c":"Yüksek esnekliği sayesinde lastik üretiminde kullanılan doğal veya sentetik polimer."},{"w":"DEMİR","d":1,"s":"element","c":"Çeliğin ana bileşeni olan ve manyetik özellik gösteren yaygın geçiş metali."},{"w":"ALTIN","d":1,"s":"element","c":"Asitlerin çoğundan etkilenmeyen, yüksek iletkenliğe sahip sarı soy metal."},{"w":"BAKIR","d":1,"s":"element","c":"Kızıl rengi ve kolay tel yapılabilmesi sayesinde elektrik hatlarında seçilen metal."},{"w":"KARBON","d":1,"s":"element","c":"Hem elması hem grafiti oluşturan, tüm organik moleküllerin omurga elementi."},{"w":"KÜKÜRT","d":1,"s":"element","c":"Yanardağ ağızlarında doğal biriken, barut ve sülfürik asit üretimindeki sarı ametal."},{"w":"KAYNAMA","d":1,"s":"madde","c":"Sıvının buhar basıncının dış basınca eşitlendiği anda her yerinde oluşan hızlı gazlaşma."},{"w":"PROTON","d":2,"s":"atom","c":"Atom çekirdeğinde bulunan ve elementin kimliğini belirleyen artı yüklü parçacık."},{"w":"NÖTRON","d":2,"s":"atom","c":"Çekirdekte protonlarla birlikte yer alan, elektrik yükü sıfır olan parçacık."},{"w":"ELEMENT","d":2,"s":"atom","c":"Aynı proton sayısına sahip atomlardan oluşan, kimyasal yolla parçalanamayan saf madde."},{"w":"MOLEKÜL","d":2,"s":"atom","c":"İki veya daha fazla atomun kovalent bağlarla bir araya gelerek kurduğu birim."},{"w":"BİLEŞİK","d":2,"s":"madde","c":"Farklı elementlerin belirli oranlarda kimyasal bağ kurarak oluşturduğu yeni madde."},{"w":"KARIŞIM","d":2,"s":"madde","c":"Birden fazla maddenin kendi kimliğini kaybetmeden fiziksel olarak bir arada bulunması."},{"w":"ÇÖZELTİ","d":2,"s":"madde","c":"Bir maddenin başka bir madde içinde gözle ayrılmayacak biçimde homojen dağılması."},{"w":"DERİŞİM","d":2,"s":"madde","c":"Birim hacimdeki çözeltide çözünmüş madde miktarının ölçüsü."},{"w":"ÇÖZÜNEN","d":2,"s":"madde","c":"Bir sıvı veya gaz ortam içinde dağılarak homojen yapıya katılan madde."},{"w":"NÖTRAL","d":2,"s":"tepkime","c":"pH değeri yedi olan, ne asidik ne de bazik özellik gösteren denge durumu."},{"w":"GLİKOZ","d":2,"s":"organik","c":"Canlıların temel enerji kaynağı olan altı karbonlu basit şeker molekülü."},{"w":"DETERJAN","d":2,"s":"organik","c":"Sert sularda bile köpürüp kirleri uzaklaştırabilen petrol türevli yüzey aktif madde."},{"w":"SELÜLOZ","d":2,"s":"organik","c":"Bitki hücre duvarının ana yapısını oluşturan ve kâğıt üretiminde kullanılan lifli polimer."},{"w":"DAMITMA","d":2,"s":"lab","c":"Sıvı karışımları kaynama noktası farkından yararlanarak ayırma yöntemi."},{"w":"KRİSTAL","d":2,"s":"madde","c":"Atom veya iyonların üç boyutlu düzenli geometrik kafes kurduğu katı."},{"w":"YOĞUNLUK","d":2,"s":"madde","c":"Bir maddenin birim hacmine düşen kütle miktarını veren ayırt edici özellik."},{"w":"SOYGAZ","d":2,"s":"atom","c":"Son katmanı tam dolu olduğu için tepkimeye girme isteği çok düşük kararlı gaz grubu."},{"w":"KATYON","d":2,"s":"atom","c":"Bir atomun elektron vermesiyle oluşan pozitif elektrik yüklü iyon."},{"w":"ANYON","d":2,"s":"atom","c":"Bir atomun dışarıdan elektron almasıyla oluşan negatif elektrik yüklü iyon."},{"w":"KATOT","d":2,"s":"tepkime","c":"Elektrokimyasal hücrede indirgenme tepkimesinin gerçekleştiği elektrot."},{"w":"OKSİJEN","d":2,"s":"element","c":"Yanma ve solunumun temel gazı olan, atmosferin yaklaşık beşte birini oluşturan ametal."},{"w":"HİDROJEN","d":2,"s":"element","c":"Evrende en bol bulunan, çekirdeğinde tek proton taşıyan en hafif element."},{"w":"SODYUM","d":2,"s":"element","c":"Suyla temas ettiğinde şiddetli tepkime veren, sofra tuzundaki yumuşak metal."},{"w":"HELYUM","d":2,"s":"element","c":"Yanıcı olmadığı için zeplin ve balonları kaldırmada tercih edilen hafif gaz."},{"w":"KOROZYON","d":2,"s":"tepkime","c":"Metallerin çevresel kimyasal etkilerle zaman içinde aşınıp bozunması."},{"w":"İZOTOP","d":3,"s":"atom","c":"Proton sayıları aynı, nötron sayıları farklı olduğu için kütleleri değişen atomlar."},{"w":"VALANS","d":3,"s":"atom","c":"Bir atomun kimyasal bağ yapımında kullandığı en dış katman elektronlarına verilen ad."},{"w":"ESTER","d":3,"s":"organik","c":"Karboksilik asit ile alkol tepkimesinden doğan, meyvelere hoş koku veren bileşik."},{"w":"ALKAN","d":3,"s":"organik","c":"Karbon atomları arasında yalnızca tekli bağ bulunan doymuş organik zincir."},{"w":"ALKEN","d":3,"s":"organik","c":"Yapısında en az bir karbon-karbon ikili bağı içeren doymamış organik aile."},{"w":"KETON","d":3,"s":"organik","c":"Karbonil grubunun iki karbon atomu arasında yer aldığı, asetonun da dahil olduğu sınıf."},{"w":"BENZEN","d":3,"s":"organik","c":"Altı karbonlu düzlemsel halkasıyla aromatik bileşiklerin temel yapı taşı."},{"w":"HALOJEN","d":3,"s":"atom","c":"Periyodik tablonun 7A grubunda yer alan, metallerle kolayca tuz oluşturan tepkimeci grup."},{"w":"POLİMER","d":3,"s":"madde","c":"Çok sayıda küçük monomer biriminin zincir gibi tekrarlanmasıyla oluşan dev molekül."},{"w":"MONOMER","d":3,"s":"madde","c":"Birbirine eklenerek uzun zincirli makromolekülleri kuran küçük temel birim."},{"w":"AEROZOL","d":3,"s":"madde","c":"Katı veya sıvı minik parçacıkların bir gaz ortamı içinde asılı kalmasıyla oluşan sistem."},{"w":"KOLOİT","d":3,"s":"madde","c":"Çıplak gözle homojen görünen ancak ışığı saçan ara boyutlu parçacık dağılımı."},{"w":"ORBİTAL","d":3,"s":"atom","c":"Bir elektronun çekirdek çevresinde bulunma olasılığının en yüksek olduğu üç boyutlu bölge."},{"w":"ELEKTRON","d":3,"s":"atom","c":"Çekirdek etrafındaki enerji katmanlarında bulunan ve kimyasal bağları kuran eksi parçacık."},{"w":"KOVALENT","d":3,"s":"atom","c":"Ametal atomlarının elektronlarını ortaklaşa kullanmasıyla oluşan güçlü kimyasal bağ."},{"w":"İYONİK","d":3,"s":"atom","c":"Zıt elektrik yüklü parçacıklar arasındaki elektrostatik çekimle kurulan bağ türü."},{"w":"EMÜLSİYON","d":3,"s":"madde","c":"Birbiri içinde çözünmeyen yağ ve su gibi iki sıvının damlacıklar hâlinde dağılması."},{"w":"İNDİKATÖR","d":3,"s":"lab","c":"Ortamın asitlik veya bazlık derecesine göre renk değiştirerek bilgi veren belirteç."},{"w":"KATALİZÖR","d":3,"s":"tepkime","c":"Aktivasyon enerjisini düşürerek tepkimeyi hızlandıran ancak sonunda değişmeden çıkan madde."},{"w":"TİTRASYON","d":3,"s":"lab","c":"Derişimi bilinen çözelti damlatarak bilinmeyen çözeltinin derişimini ölçme analizi."},{"w":"HİDROLİZ","d":3,"s":"tepkime","c":"Su molekülünün katılımıyla büyük kimyasal bağların parçalanarak küçük birimlere ayrılması."},{"w":"VİSKOZİTE","d":3,"s":"madde","c":"Bir sıvının akmaya karşı gösterdiği iç sürtünme direncinin ölçüsü."},{"w":"FOSFOR","d":3,"s":"element","c":"Kibrit üretiminde ve hücrenin enerji taşıyıcısı ATP molekülünde bulunan ametal."},{"w":"KALSİYUM","d":3,"s":"element","c":"Kireç taşının, mermerin ve canlı iskeletinin temelini kuran toprak alkali metali."},{"w":"SANTRİFÜJ","d":3,"s":"lab","c":"Yüksek hızda döndürerek yoğunluğu farklı karışım bileşenlerini ayıran laboratuvar cihazı."},{"w":"İZOMER","d":4,"s":"organik","c":"Kapalı formülleri aynı ancak atom dizilimleri farklı olduğu için özellikleri değişen bileşikler."},{"w":"AMFOTER","d":4,"s":"tepkime","c":"Karşısındaki maddeye göre hem asit hem de baz gibi davranabilen özel yapı."},{"w":"ALLOTROP","d":4,"s":"atom","c":"Aynı elementin atomlarının uzayda farklı dizilmesiyle ortaya çıkan değişik biçimleri."},{"w":"MOLARİTE","d":4,"s":"madde","c":"Bir litre çözeltide çözünmüş maddenin mol sayısını ifade eden derişim birimi."},{"w":"ENTROPİ","d":4,"s":"tepkime","c":"Bir sistemdeki düzensizlik ve enerji dağılımının nicel ölçüsü."},{"w":"ENTALPİ","d":4,"s":"tepkime","c":"Sabit basınç altında gerçekleşen bir tepkimenin toplam ısı içeriği değişimi."},{"w":"REAKSİYON","d":4,"s":"tepkime","c":"Kimyasal bağların kopup yenilerinin kurulmasıyla maddelerin dönüşüm süreci."},{"w":"EKZOTERMİK","d":4,"s":"tepkime","c":"Gerçekleşirken dış ortama ısı enerjisi salarak çevreyi ısıtan tepkime türü."},{"w":"ENDOTERMİK","d":4,"s":"tepkime","c":"İlerleyebilmek için çevresinden sürekli ısı soğuran tepkime türü."},{"w":"ELEKTROLİZ","d":4,"s":"tepkime","c":"Doğru akım enerjisiyle bir bileşiği anot ve katot uçlarında bileşenlerine ayırma işlemi."},{"w":"OKSİDASYON","d":4,"s":"tepkime","c":"Bir atomun ya da iyonun elektron vererek yükseltgenme basamağının artması olayı."},{"w":"REDÜKSİYON","d":4,"s":"tepkime","c":"Bir taneciğin dışarıdan elektron kazanarak indirgenme basamağının düşmesi."},{"w":"SÜSPANSİYON","d":4,"s":"madde","c":"Çözünmeyen katı parçacıkların sıvı içinde zamanla dibe çökebilecek biçimde dağılması."},{"w":"SÜBLİMASYON","d":4,"s":"madde","c":"Bir katının sıvı hâle hiç uğramadan doğrudan gaz fazına geçmesi olayı."},{"w":"HİDROKARBON","d":4,"s":"organik","c":"Yalnızca 1 ve 6 atom numaralı elementlerden oluşan, petrol ve yakıtların temelini kuran aile."},{"w":"DESİKATÖR","d":4,"s":"lab","c":"Nem çekici maddelerle numuneleri kuru ortamda muhafaza eden hava sızdırmaz kap."},{"w":"KALORİMETRE","d":4,"s":"lab","c":"Kimyasal tepkimelerde açığa çıkan veya soğurulan ısı miktarını ölçen yalıtımlı düzenek."},{"w":"KROMATOGRAFİ","d":4,"s":"lab","c":"Karışım bileşenlerini sabit ve hareketli fazlar arasındaki ilerleme hızı farkıyla ayırır."},{"w":"TERMODİNAMİK","d":4,"s":"tepkime","c":"Isı, iş, entropi ve enerji dönüşümlerinin evrensel yasalarını inceleyen bilim dalı."},{"w":"STOKİYOMETRİ","d":4,"s":"tepkime","c":"Kimyasal tepkimelerde girenler ile ürünler arasındaki nicel kütle ve mol hesaplamaları."},{"w":"ELEKTROKİMYA","d":4,"s":"tepkime","c":"Akım enerjisi ile kimyasal değişimler arasındaki karşılıklı dönüşümü inceleyen bilim dalı."},{"w":"TAMPONLAMA","d":4,"s":"tepkime","c":"Az miktarda asit veya baz eklense bile çözeltinin pH değerini sabit tutma mekanizması."},{"w":"TİTANYUM","d":4,"s":"element","c":"Hafifliği, yüksek dayanımı ve biyouyumluluğuyla uzay ve protezlerde seçilen metal."},{"w":"MAGNEZYUM","d":4,"s":"element","c":"Klorofil molekülünün merkezinde yer alan ve yakıldığında parlak beyaz ışık saçan metal."},{"w":"ALÜMİNYUM","d":4,"s":"element","c":"Yer kabuğunda en bol bulunan, hafifliği nedeniyle havacılıkta vazgeçilmez metal."}]},{"id":"cografya","name":"Coğrafya","icon":"◎","accent":"#6be585","desc":"Yeryüzü şekilleri, iklim, su bilimi, haritalar, jeoloji ve beşerî coğrafya","words":[{"w":"DENİZ","d":1,"s":"su","c":"Kıtaların kenarlarında yer alan, okyanuslardan küçük tuzlu su kütlesi."},{"w":"NEHİR","d":1,"s":"su","c":"Yüksek yerlerden doğup yatak boyunca akarak deniz veya göle dökülen büyük akarsu."},{"w":"ORMAN","d":1,"s":"iklim","c":"Ağaçların ve alt bitki örtüsünün geniş alanlarda yoğunlaşarak oluşturduğu örtü."},{"w":"BOĞAZ","d":1,"s":"su","c":"İki deniz parçasını birbirine bağlayan doğal ve dar su geçidi."},{"w":"İKLİM","d":1,"s":"iklim","c":"Bir bölgede uzun yıllar boyunca gözlenen hava olaylarının ortalama karakteri."},{"w":"KUZEY","d":1,"s":"harita","c":"Pusula ibresinin yöneldiği ve haritalarda genellikle üst tarafı gösteren ana yön."},{"w":"GÜNEY","d":1,"s":"harita","c":"Antarktika kıtasının bulunduğu, öğle güneşinin Türkiye'de yöneldiği ana yön."},{"w":"BULUT","d":1,"s":"iklim","c":"Yükselen su buharının soğuyup yoğunlaşmasıyla gökyüzünde asılı kalan damlacık kümesi."},{"w":"IRMAK","d":1,"s":"su","c":"Genellikle yıl boyunca su taşıyan ve denize ulaşan büyük akarsu."},{"w":"YAMAÇ","d":1,"s":"yeryuzu","c":"Bir dağın veya tepenin doruktan eteklere doğru eğimli inen yan yüzeyi."},{"w":"KUMUL","d":1,"s":"yeryuzu","c":"Çöl ve kıyılarda rüzgârın savurduğu ince tanelerin oluşturduğu hareketli tepecik."},{"w":"NÜFUS","d":1,"s":"beseri","c":"Belirli bir sınır içinde yaşayan toplam insan sayısı."},{"w":"ŞEHİR","d":1,"s":"beseri","c":"Tarım dışı ekonomik etkinliklerin yoğunlaştığı kalabalık yerleşim merkezi."},{"w":"TARIM","d":1,"s":"beseri","c":"Toprağı işleyip bitki yetiştirerek gıda ve ham madde üretme faaliyeti."},{"w":"KÖRFEZ","d":1,"s":"su","c":"Denizin karanın içine doğru genişçe sokulduğu, koydaki girintiden büyük su alanı."},{"w":"TOPRAK","d":1,"s":"yeryuzu","c":"Kayaçların ayrışması ve organik kalıntılarla oluşan, bitkileri besleyen ince üst katman."},{"w":"ŞELALE","d":1,"s":"su","c":"Akarsuyun yatağındaki dik bir basamaktan yüksekten dökülmesiyle oluşan çağlayan."},{"w":"RÜZGAR","d":1,"s":"iklim","c":"Havanın yüksek basınç alanından alçak basınç alanına doğru yatay hareketi."},{"w":"YAĞMUR","d":1,"s":"iklim","c":"Yoğunlaşan bulut damlacıklarının ağırlaşıp sıvı hâlde yeryüzüne düşmesi."},{"w":"MAĞARA","d":1,"s":"yeryuzu","c":"Yer altındaki suların kayaçları eritmesiyle veya dalgalarla oluşan doğal oyuk."},{"w":"KAYNAK","d":1,"s":"su","c":"Yer altı sularının doğal olarak yeryüzüne çıkıp akışa geçtiği nokta."},{"w":"KANYON","d":1,"s":"yeryuzu","c":"Akarsuyun yüzyıllar boyu sert kayaları derin ve dik duvarlarla yarmasıyla oluşan vadi."},{"w":"LİMAN","d":1,"s":"beseri","c":"Gemilerin dalgalardan korunarak yanaşıp yük ve yolcu indirdiği kıyı tesisi."},{"w":"MADEN","d":1,"s":"jeoloji","c":"Yer kabuğundan ekonomik değer taşıdığı için çıkarılan doğal mineral yatağı."},{"w":"BOZKIR","d":1,"s":"iklim","c":"Yarı kurak karasal bölgelerde ilkbaharda yeşerip yazın sararan kısa ot topluluğu."},{"w":"YAYLA","d":2,"s":"yeryuzu","c":"Dağlık bölgelerde yüksekte bulunan, yazın serinliğiyle bilinen düz otlak alanı."},{"w":"PLATO","d":2,"s":"yeryuzu","c":"Akarsularla derin biçimde yarılmış, çevresine göre yüksekte kalan geniş düzlük."},{"w":"DELTA","d":2,"s":"yeryuzu","c":"Akarsuyun taşıdığı alüvyonları denize döküldüğü ağızda biriktirerek oluşturduğu ova."},{"w":"BUZUL","d":2,"s":"su","c":"Kutup ve yüksek zirvelerde karların sıkışıp ağır ağır hareket eden dev buz kütlesi."},{"w":"MUSON","d":2,"s":"iklim","c":"Güney ve Doğu Asya'da mevsimsel yön değiştirerek yazın bol yağış getiren rüzgâr."},{"w":"POYRAZ","d":2,"s":"iklim","c":"Türkiye'ye kuzeydoğu yönünden eserek özellikle kışın soğuk ve kuru hava getiren rüzgâr."},{"w":"LODOS","d":2,"s":"iklim","c":"Güneybatıdan eserek sıcaklıkları yükselten ve deniz ulaşımını etkileyen sıcak rüzgâr."},{"w":"HARİTA","d":2,"s":"harita","c":"Yeryüzünün tümünün ya da bir bölümünün ölçekli biçimde düzleme aktarılması."},{"w":"DEPREM","d":2,"s":"jeoloji","c":"Yer kabuğundaki fay hatlarında biriken enerjinin ani kırılmayla sarsıntı üretmesi."},{"w":"BASINÇ","d":2,"s":"iklim","c":"Atmosferi oluşturan gazların ağırlıkları nedeniyle yeryüzüne uyguladığı kuvvet."},{"w":"GELGİT","d":2,"s":"su","c":"Ay ve Güneş'in çekim etkisiyle okyanus sularının günde iki kez alçalıp yükselmesi."},{"w":"OKYANUS","d":2,"s":"su","c":"Kıtaları birbirinden ayıran, gezegen yüzeyinin büyük bölümünü örten dev tuzlu su havzası."},{"w":"EKVATOR","d":2,"s":"harita","c":"Dünya'yı Kuzey ve Güney yarımküre olarak iki eşit parçaya bölen hayali çember."},{"w":"RAKIM","d":2,"s":"harita","c":"Herhangi bir noktanın ortalama deniz seviyesinden metre cinsinden yüksekliği."},{"w":"YANARDAĞ","d":2,"s":"jeoloji","c":"Yer altındaki magmanın yüzeye lav, kül ve gaz olarak püskürdüğü dağ yapısı."},{"w":"YARIMADA","d":2,"s":"yeryuzu","c":"Üç tarafı sularla çevrili olup bir kenarıyla ana karaya bağlı kara parçası."},{"w":"AKINTI","d":2,"s":"su","c":"Deniz ve okyanus sularının sıcaklık, tuzluluk ve rüzgârla belirli yönde akışı."},{"w":"KIRAĞI","d":2,"s":"iklim","c":"Soğuk gecelerde su buharının sıfırın altında doğrudan buz kristallerine dönüşmesi."},{"w":"GÖÇMEN","d":2,"s":"beseri","c":"Ekonomik, doğal veya toplumsal nedenlerle yaşadığı yeri kalıcı değiştiren kişi."},{"w":"TURİZM","d":2,"s":"beseri","c":"Dinlenme, gezi ve kültür amacıyla yapılan, ülke ekonomisine katkı sağlayan hareketlilik."},{"w":"HAVZA","d":2,"s":"su","c":"Bir akarsuyun tüm kollarıyla birlikte sularını topladığı coğrafi alan."},{"w":"KUTUP","d":2,"s":"harita","c":"Dünya'nın dönme ekseninin yüzeyi deldiği en kuzey ve en güney uç noktaları."},{"w":"FALEZ","d":2,"s":"yeryuzu","c":"Dağların kıyıya paralel uzandığı yerlerde dalga aşındırmasıyla oluşan dik uçurum."},{"w":"SİRKÜLASYON","d":2,"s":"iklim","c":"Atmosferdeki hava kütlelerinin küresel ölçekte sürekli dolaşım düzeni."},{"w":"DÖNENCE","d":2,"s":"harita","c":"Güneş ışınlarının yıl içinde dik açıyla ulaşabildiği en son enlem sınırları."},{"w":"ENLEM","d":3,"s":"harita","c":"Bir noktanın Ekvator'a olan açısal uzaklığını derece cinsinden belirten değer."},{"w":"SAVAN","d":3,"s":"iklim","c":"Tropikal kuşakta uzun otlar ve seyrek ağaçlarla kaplı geniş iklim bölgesi."},{"w":"LAGÜN","d":3,"s":"su","c":"Kıyı oku tarafından denizden ayrılarak sığ göle dönüşen kıyı set oluşumu."},{"w":"KARST","d":3,"s":"yeryuzu","c":"Kireç taşı gibi eriyebilen kayaçların suyla şekillendirdiği özel arazi yapısı."},{"w":"MAGMA","d":3,"s":"jeoloji","c":"Yer kabuğunun altında yüksek sıcaklık ve basınçla erimiş hâlde bulunan kayaç kütlesi."},{"w":"BOYLAM","d":3,"s":"harita","c":"Bir yerin başlangıç meridyenine olan doğu veya batı yönlü açısal mesafesi."},{"w":"TUNDRA","d":3,"s":"iklim","c":"Kutup altına yakın, yılın çoğu donmuş topraklı ve ağaçsız yosunsu bitki bölgesi."},{"w":"FİYORT","d":3,"s":"yeryuzu","c":"Eski buzul vadilerinin deniz suları altında kalmasıyla oluşan dik yamaçlı dar körfez."},{"w":"KRATER","d":3,"s":"jeoloji","c":"Volkanik patlama veya gök taşı çarpması sonucu oluşan huni biçimli çukur."},{"w":"TAYGA","d":3,"s":"iklim","c":"Kuzey Yarımküre'nin soğuk kuşağını saran geniş iğne yapraklı orman kuşağı."},{"w":"LEJANT","d":3,"s":"harita","c":"Bir haritada kullanılan renk, çizgi ve simgelerin ne anlama geldiğini açıklayan kutu."},{"w":"GAYZER","d":3,"s":"jeoloji","c":"Volkanik alanlarda yer altındaki sıcak su ve buharın aralıklarla fışkırdığı kaynak."},{"w":"EROZYON","d":3,"s":"yeryuzu","c":"Verimli üst toprağın rüzgâr ve akarsular tarafından yavaşça aşındırılıp taşınması."},{"w":"HEYELAN","d":3,"s":"yeryuzu","c":"Eğimli ve suya doymuş yamaçlardaki toprak ve kaya kütlesinin kütlece kayması."},{"w":"YÖRÜNGE","d":3,"s":"harita","c":"Dünya'nın Güneş çevresinde yıllık dolanımını tamamlarken izlediği eliptik yol."},{"w":"MERİDYEN","d":3,"s":"harita","c":"İki kutup noktasını birleştiren ve yerel saat farklarını belirleyen hayali yay."},{"w":"ATMOSFER","d":3,"s":"iklim","c":"Gezegeni çepeçevre sararak yaşamı ve iklim dengesini mümkün kılan gaz örtüsü."},{"w":"EKİNOKS","d":3,"s":"harita","c":"Güneş ışınlarının Ekvator'a dik düştüğü ve dünyanın her yerinde gece-gündüzün eşitlendiği gün."},{"w":"METROPOL","d":3,"s":"beseri","c":"Çevresindeki yerleşimleri ekonomik ve kültürel olarak kendine bağlayan dev anakent."},{"w":"TRAVERTEN","d":3,"s":"yeryuzu","c":"Kalsiyumca zengin termal suların çökelmesiyle oluşan basamaklı beyaz kayaç."},{"w":"OBRUK","d":3,"s":"yeryuzu","c":"Yer altı mağara tavanlarının çökmesiyle oluşan derin, kuyu biçimli karstik çukur."},{"w":"TOMBOLO","d":3,"s":"yeryuzu","c":"Kıyıdaki bir adanın dalga biriktirmesiyle oluşan kum dili üzerinden anakaraya bağlanması."},{"w":"ALİZELER","d":3,"s":"iklim","c":"30 derece enlemlerinden Ekvator'a doğru yıl boyu düzenli esen sürekli rüzgârlar."},{"w":"KURAKLIK","d":3,"s":"iklim","c":"Yağışların uzun süre ortalamanın altında kalmasıyla su kaynaklarının hızla azalması."},{"w":"KENTLEŞME","d":3,"s":"beseri","c":"Sanayi ve hizmet sektörlerinin büyümesiyle nüfusun şehirlerde yoğunlaşması süreci."},{"w":"İZOBAR","d":4,"s":"harita","c":"Hava haritalarında aynı atmosfer basıncına sahip noktaları birleştiren eğri."},{"w":"İZOTERM","d":4,"s":"harita","c":"Harita üzerinde aynı ortalama sıcaklığa sahip noktaları birleştiren eş sıcaklık eğrisi."},{"w":"ALÜVYON","d":4,"s":"yeryuzu","c":"Akarsuların taşıyıp eğimin azaldığı yerlerde biriktirdiği mineralce zengin tortul malzeme."},{"w":"İZOHİPS","d":4,"s":"harita","c":"Topoğrafya haritalarında deniz seviyesinden aynı yükseklikteki noktaları birleştiren çizgi."},{"w":"KALDERA","d":4,"s":"jeoloji","c":"Şiddetli volkanik patlama sonrası magma odasının çökmesiyle oluşan dev çanak."},{"w":"TSUNAMİ","d":4,"s":"su","c":"Deniz tabanındaki deprem veya heyelanların tetiklediği yıkıcı uzun dalga dizisi."},{"w":"MOREN","d":4,"s":"yeryuzu","c":"Hareket eden buzulların koparıp sürükleyerek eridiği yerde yığdığı taş-toprak birikintisi."},{"w":"ESTUAR","d":4,"s":"su","c":"Gelgit genliğinin yüksek olduğu kıyılarda akarsu ağzının huni gibi genişlemesi."},{"w":"TAKIMADA","d":4,"s":"yeryuzu","c":"Bir deniz ya da okyanus bölgesinde birbirine yakın kümelenmiş adalar grubu."},{"w":"TEKTONİK","d":4,"s":"jeoloji","c":"Yer kabuğunu oluşturan levhaların hareket ve çarpışmalarıyla ilişkili süreç."},{"w":"MENDERES","d":4,"s":"su","c":"Eğimi çok azalmış akarsuların geniş S biçimli kıvrımlar çizerek akmasıyla oluşan şekil."},{"w":"SİSMOLOJİ","d":4,"s":"jeoloji","c":"Deprem dalgalarının yayılımını ve yerin iç katman yapısını inceleyen yer bilimi."},{"w":"JEOTERMAL","d":4,"s":"jeoloji","c":"Yerin derinliklerindeki doğal ısı kaynaklarından elde edilen yenilenebilir enerji türü."},{"w":"TROPOSFER","d":4,"s":"iklim","c":"Atmosferin yeryüzüne en yakın, yağış ve rüzgâr gibi tüm hava olaylarının yaşandığı katmanı."},{"w":"LİTOSFER","d":4,"s":"jeoloji","c":"Yer kabuğu ile üst mantonun katı bölümünden oluşan taş küre katmanı."},{"w":"PERMAFROST","d":4,"s":"iklim","c":"Kutup çevresinde en az iki yıl üst üste donmuş hâlde kalan kalıcı buzlu toprak."},{"w":"STRATOSFER","d":4,"s":"iklim","c":"Ozon tabakasını barındıran ve ultraviyole ışınları süzerek yaşamı koruyan atmosfer katmanı."},{"w":"DEMOGRAFİ","d":4,"s":"beseri","c":"Doğum, ölüm, göç ve yaş dağılımı üzerinden nüfus dinamiklerini inceleyen bilim."},{"w":"OROJENEZ","d":4,"s":"jeoloji","c":"Levha çarpışmaları sonucu tortul tabakaların kıvrılıp yükselerek sıra dağları kurması."},{"w":"KARTOGRAFYA","d":4,"s":"harita","c":"Harita tasarımını, projeksiyon yöntemlerini ve mekânsal gösterimi inceleyen bilim dalı."},{"w":"HİDROGRAFYA","d":4,"s":"su","c":"Okyanus, deniz, göl ve akarsuların fiziksel dağılışını ve özelliklerini inceler."},{"w":"KLİMATOLOJİ","d":4,"s":"iklim","c":"Uzun dönemli hava rejimlerini ve küresel iklim değişikliklerini araştıran bilim dalı."},{"w":"JEOMORFOLOJİ","d":4,"s":"yeryuzu","c":"Yeryüzündeki dağ, vadi ve ova gibi yer şekillerinin oluşum süreçlerini inceler."},{"w":"PROJEKSİYON","d":4,"s":"harita","c":"Küresel yeryüzünü en az bozulmayla düz harita kâğıdına aktarma matematik yöntemi."},{"w":"EPİROJENEZ","d":4,"s":"jeoloji","c":"Geniş kara parçalarının çok yavaş biçimde toptan alçalıp yükselmesi hareketi."}]},{"id":"tarih","name":"Tarih","icon":"⚑","accent":"#ff8fa3","desc":"İlk Çağ, Türk-İslam, Osmanlı, dünya tarihi, yönetim ve tarihsel kaynaklar","words":[{"w":"SAVAŞ","d":1,"s":"siyaset","c":"Devletler veya topluluklar arasında silahlı güç kullanılarak yürütülen çatışma."},{"w":"BARIŞ","d":1,"s":"siyaset","c":"Çatışmaların sona erdiği, anlaşma ve güven ortamının hâkim olduğu dönem."},{"w":"SARAY","d":1,"s":"osmanli","c":"Hükümdarların yaşadığı ve devlet işlerinin yönetildiği görkemli yapı kompleksi."},{"w":"HAKAN","d":1,"s":"turk","c":"Eski Türk devletlerinde en yüksek yöneticiye verilen hükümdar unvanı."},{"w":"FETİH","d":1,"s":"osmanli","c":"Bir bölgenin veya kentin askerî sefer sonucunda yeni bir yönetime katılması."},{"w":"TUĞRA","d":1,"s":"osmanli","c":"Osmanlı padişahlarının ferman ve belgelerde imza yerine kullandığı hat sanatı simgesi."},{"w":"ZAFER","d":1,"s":"siyaset","c":"Askerî veya siyasi bir mücadelenin üstünlük ve başarıyla sonuçlanması."},{"w":"DESTE","d":1,"s":"kaynak","c":"Eski arşivlerde belirli düzenle bağlanıp korunan belge grubu."},{"w":"SİKKE","d":1,"s":"kaynak","c":"Devletlerin bağımsızlık simgesi olarak darphanede bastırdığı eski madeni para."},{"w":"KERVANSARAY","d":1,"s":"turk","c":"Tarihî ticaret yollarında tüccarların güvenle konaklaması için yapılan han kompleksi."},{"w":"YAZIT","d":1,"s":"kaynak","c":"Taş veya anıt üzerine kazınarak gelecek çağlara bırakılan kalıcı tarihî metin."},{"w":"MÜHÜR","d":1,"s":"kaynak","c":"Resmî belgelerin doğruluğunu onaylamak için basılan kişisel veya resmî damga."},{"w":"DEVLET","d":1,"s":"siyaset","c":"Belirli bir toprak ve halk üzerinde egemenlik kuran örgütlü siyasi yapı."},{"w":"SULTAN","d":1,"s":"turk","c":"İslam ve Türk tarihinde hükümdarlık yetkisi taşıyan yönetici unvanı."},{"w":"KERVAN","d":1,"s":"dunya","c":"Tarihî ticaret yollarında güvenlik için birlikte ilerleyen tüccar kafilesi."},{"w":"FERMAN","d":1,"s":"osmanli","c":"Padişahın emir ve kararlarını bildiren, tuğralı resmî yazılı buyruk."},{"w":"MECLİS","d":1,"s":"siyaset","c":"Halk temsilcilerinin yasama ve yönetim kararlarını almak üzere toplandığı kurul."},{"w":"MİLLET","d":1,"s":"siyaset","c":"Ortak tarih, dil ve kültür bilinci etrafında kenetlenmiş insan topluluğu."},{"w":"YÜZYIL","d":1,"s":"kaynak","c":"Tarihsel dönemleri ölçmede kullanılan yüz yıllık zaman dilimi."},{"w":"KALKAN","d":1,"s":"ilkcag","c":"Eski ordularda ok ve kılıç darbelerinden korunmak için taşınan savunma donanımı."},{"w":"SEFER","d":1,"s":"osmanli","c":"Bir ordunun belirli bir hedef doğrultusunda uzun mesafeli askerî harekete çıkması."},{"w":"HAZİNE","d":1,"s":"siyaset","c":"Devletin vergi gelirlerinin ve değerli varlıklarının saklandığı mali merkez."},{"w":"ANAYASA","d":1,"s":"siyaset","c":"Bir devletin temel yönetim düzenini ve yurttaş haklarını belirleyen en üst yasa."},{"w":"HANEDAN","d":1,"s":"siyaset","c":"Aynı soydan gelerek kuşaklar boyu ülke yönetimini sürdüren hükümdar ailesi."},{"w":"BAŞKENT","d":1,"s":"siyaset","c":"Bir devletin yönetim organlarının ve hükümetinin yerleşik bulunduğu ana kent."},{"w":"VEZİR","d":2,"s":"turk","c":"Türk-İslam devletlerinde hükümdarın en yakın yardımcısı ve yüksek devlet görevlisi."},{"w":"SÜMER","d":2,"s":"ilkcag","c":"Çivi yazısını icat ederek tarihin yazılı dönemini başlatan Mezopotamya uygarlığı."},{"w":"HİTİT","d":2,"s":"ilkcag","c":"Başkenti Hattuşa olan ve Mısır ile Kadeş Antlaşması'nı imzalayan Anadolu devleti."},{"w":"ANTİK","d":2,"s":"ilkcag","c":"İlk Çağ'ın klasik Yunan ve Roma dünyasına ait kültürel ve tarihî dönem."},{"w":"MUMYA","d":2,"s":"ilkcag","c":"Eski Mısır'da ölümden sonraki yaşam inancıyla bozulmaması için ilaçlanan beden."},{"w":"TİMAR","d":2,"s":"osmanli","c":"Osmanlı'da devlet topraklarının vergi geliri karşılığında asker besleme düzeni."},{"w":"DİVAN","d":2,"s":"osmanli","c":"Devletin en önemli siyasi ve hukuki kararlarının görüşüldüğü yüksek danışma kurulu."},{"w":"BİZANS","d":2,"s":"dunya","c":"Merkezi Konstantinopolis olan ve bin yılı aşkın süren Doğu Roma devleti."},{"w":"FRİGYA","d":2,"s":"ilkcag","c":"Başkenti Gordion olan, tarım yasaları ve dokumacılığıyla ünlü Anadolu uygarlığı."},{"w":"URARTU","d":2,"s":"ilkcag","c":"Van Gölü çevresinde kurulan, taş işçiliği ve sulama kanallarıyla tanınan krallık."},{"w":"OSMANLI","d":2,"s":"osmanli","c":"Üç kıtaya yayılarak altı yüzyıldan fazla hüküm süren büyük Türk devleti."},{"w":"PADİŞAH","d":2,"s":"osmanli","c":"Osmanlı yönetim sisteminde devletin mutlak başı olan hükümdar unvanı."},{"w":"PİRAMİT","d":2,"s":"ilkcag","c":"Eski Mısır firavunları için taş bloklarla inşa edilen anıtsal mezar yapısı."},{"w":"KUŞATMA","d":2,"s":"dunya","c":"Bir kalenin ya da kentin dış bağlantısını keserek teslim almaya yönelik askerî harekât."},{"w":"DONANMA","d":2,"s":"osmanli","c":"Bir devletin denizlerdeki güvenliğini ve seferlerini yürüten savaş gemileri filosu."},{"w":"MEDRESE","d":2,"s":"turk","c":"Selçuklu ve Osmanlı dönemlerinde bilim ve hukuk eğitimi verilen yüksek okul."},{"w":"KÜLLİYE","d":2,"s":"osmanli","c":"Merkezinde cami bulunan; aşevi, hamam, okul ve kütüphaneyi toplayan yapı bütünü."},{"w":"ARŞİV","d":2,"s":"kaynak","c":"Devlet ve kurumlara ait tarihî belgelerin sınıflandırılıp korunduğu bilgi hazinesi."},{"w":"FİRAVUN","d":2,"s":"ilkcag","c":"Eski Mısır'da hem siyasi hem dinî otoriteyi elinde tutan mutlak hükümdar."},{"w":"GÖKTÜRK","d":2,"s":"turk","c":"Türk adını resmî devlet adı olarak ilk kez kullanan ve Orhun Yazıtları'nı bırakan devlet."},{"w":"UYGURLAR","d":2,"s":"turk","c":"Yerleşik yaşama geçip kentler kuran ve matbaa tekniğini kullanan eski Türk devleti."},{"w":"ANLAŞMA","d":2,"s":"siyaset","c":"Devletlerin barış, sınır veya ticaret koşullarını belirlediği resmî yazılı metin."},{"w":"İHTİLAL","d":2,"s":"dunya","c":"Mevcut siyasi ve toplumsal düzeni kökten ve hızlı biçimde değiştiren büyük hareket."},{"w":"KEŞİFLER","d":2,"s":"dunya","c":"15. ve 16. yüzyıllarda yeni okyanus yolları ve kıtaların bulunmasıyla başlayan çağ."},{"w":"MATBAA","d":2,"s":"dunya","c":"Kitapların hızla çoğaltılmasını sağlayarak bilginin yayılmasında çığır açan icat."},{"w":"YABGU","d":3,"s":"turk","c":"Eski Türk devletlerinde kağandan sonra gelen ve batı kanadını yöneten yüksek unvan."},{"w":"ATABEY","d":3,"s":"turk","c":"Selçuklularda şehzadelerin devlet yönetiminde yetişmesinden sorumlu deneyimli eğitmen."},{"w":"PAPİRÜS","d":3,"s":"kaynak","c":"Nil kıyısındaki sazlıklardan üretilen, Eski Mısır'ın temel yazı malzemesi."},{"w":"MONARŞİ","d":3,"s":"siyaset","c":"Egemenliğin kalıtsal olarak tek bir hanedan veya hükümdarda toplandığı yönetim biçimi."},{"w":"LONCA","d":3,"s":"osmanli","c":"Aynı meslekten esnaf ve zanaatkârların kalite ve fiyat denetimi yaptığı örgüt."},{"w":"AHİLİK","d":3,"s":"turk","c":"Anadolu'da mesleki eğitim ile ahlaki dayanışmayı birleştiren esnaf kurumu."},{"w":"SELÇUKLU","d":3,"s":"turk","c":"Malazgirt Zaferi ile Anadolu'nun kapılarını Türklere açan büyük devlet."},{"w":"YENİÇERİ","d":3,"s":"osmanli","c":"Osmanlı ordusunda doğrudan padişaha bağlı, daimi ve maaşlı yaya asker ocağı."},{"w":"TANZİMAT","d":3,"s":"osmanli","c":"1839'da ilan edilen fermanla hukuk, yönetim ve toplumda modernleşme başlatan dönem."},{"w":"KURULTAY","d":3,"s":"turk","c":"Eski Türk devletlerinde siyasi, askerî ve ekonomik kararların görüşüldüğü yüksek meclis."},{"w":"DEVŞİRME","d":3,"s":"osmanli","c":"Osmanlı'da devlet adamı ve asker yetiştirmek için uygulanan eğitim ve seçim sistemi."},{"w":"PARŞÖMEN","d":3,"s":"kaynak","c":"Bergama'da geliştirilen, işlenmiş hayvan derisinden yapılan dayanıklı yazı sayfası."},{"w":"ZİGGURAT","d":3,"s":"ilkcag","c":"Mezopotamya'da tapınak, depo ve gözlemevi olarak kullanılan basamaklı kule."},{"w":"SİPAHİ","d":3,"s":"osmanli","c":"Eyaletlerde tımar gelirleriyle beslenen ve sefer zamanı orduya katılan atlı asker."},{"w":"KRONOLOJİ","d":3,"s":"kaynak","c":"Tarihsel olayları oluş sırasına göre zaman çizelgesine yerleştiren yardımcı bilim."},{"w":"MEDENİYET","d":3,"s":"dunya","c":"Şehirleşme, yazı, hukuk ve sanat kurumlarıyla gelişmiş yüksek toplum düzeni."},{"w":"CUMHURİYET","d":3,"s":"siyaset","c":"Egemenliğin millete ait olduğu, yöneticilerin seçimle belirlendiği devlet rejimi."},{"w":"REFORM","d":3,"s":"dunya","c":"16. yüzyıl Avrupa'sında kilise otoritesini sarsıp yeni mezhepleri doğuran hareket."},{"w":"SKOLASTİK","d":3,"s":"dunya","c":"Orta Çağ Avrupa'sında deney ve gözlem yerine dogmalara dayalı düşünce sistemi."},{"w":"KAPIKULU","d":3,"s":"osmanli","c":"Merkezde üç ayda bir ulufe maaşı alan daimi Osmanlı ordu sınıfı."},{"w":"ŞEHZADE","d":3,"s":"osmanli","c":"Tahta geçmeden önce sancaklarda yönetim deneyimi kazanan padişah oğlu."},{"w":"KONGRE","d":3,"s":"siyaset","c":"Millî Mücadele döneminde ulusal kararların alındığı bölgesel ve genel toplantı."},{"w":"MANDACILIK","d":3,"s":"dunya","c":"Birinci Dünya Savaşı sonrası büyük devletlerin başka ülkeleri himaye adı altında yönetmesi."},{"w":"SANAYİLEŞME","d":3,"s":"dunya","c":"Buhar gücü ve fabrikalarla el emeğinden seri üretime geçişi sağlayan büyük dönüşüm."},{"w":"ANAKRONİZM","d":3,"s":"kaynak","c":"Bir döneme ait olmayan nesne veya fikri yanlışlıkla başka bir çağa yerleştirme hatası."},{"w":"ISLAHAT","d":4,"s":"osmanli","c":"Bozulan devlet kurumlarını çağın gereklerine göre iyileştirmeyi amaçlayan düzenleme."},{"w":"İLTİZAM","d":4,"s":"osmanli","c":"Osmanlı'da vergi toplama hakkının açık artırmayla peşin bedel karşılığı devredilmesi."},{"w":"MÜTAREKE","d":4,"s":"siyaset","c":"Savaşan tarafların kesin barış antlaşması öncesinde çatışmaları durdurma sözleşmesi."},{"w":"OLİGARŞİ","d":4,"s":"siyaset","c":"Siyasi gücün yalnızca ayrıcalıklı küçük bir zümrenin elinde bulunduğu yönetim düzeni."},{"w":"TEOKRASİ","d":4,"s":"siyaset","c":"Devlet otoritesinin ve yasaların doğrudan dinî kurallara dayandırıldığı rejim."},{"w":"FEODALİTE","d":4,"s":"dunya","c":"Orta Çağ Avrupa'sında toprak mülkiyeti ve derebeylik sadakatine dayalı düzen."},{"w":"SATRAPLIK","d":4,"s":"ilkcag","c":"Pers İmparatorluğu'nda geniş toprakları yönetmek için kurulan eyalet valiliği düzeni."},{"w":"MEŞRUTİYET","d":4,"s":"osmanli","c":"Hükümdar yetkilerinin bir anayasa ve seçilmiş meclisle sınırlandırıldığı yönetim şekli."},{"w":"HİYEROGLİF","d":4,"s":"kaynak","c":"Nesne ve sesleri stilize resim sembolleriyle aktaran Eski Mısır yazı sistemi."},{"w":"VAKAYİNAME","d":4,"s":"kaynak","c":"Devlet tarihçilerinin yaşanan olayları yıl sırasıyla kaydettiği resmî tarih kitabı."},{"w":"MÜSADERE","d":4,"s":"osmanli","c":"Devletin haksız kazanç veya görev suistimali hâlinde bir yetkilinin mallarına el koyması."},{"w":"EKBERİYET","d":4,"s":"osmanli","c":"Taht kavgalarını azaltmak için hanedanın en yaşlı ve olgun üyesinin tahta çıkması kuralı."},{"w":"MEZOPOTAMYA","d":4,"s":"ilkcag","c":"Dicle ile Fırat nehirleri arasında ilk şehirlerin ve yazının doğduğu bereketli bölge."},{"w":"KAPİTÜLASYON","d":4,"s":"osmanli","c":"Bir devletin yabancı uyruklulara tanıdığı tek taraflı ticari ve hukuki ayrıcalıklar."},{"w":"İMPARATORLUK","d":4,"s":"siyaset","c":"Farklı etnik ve kültürel toplulukları tek bir merkezî egemenlik altında toplayan dev devlet."},{"w":"SÖMÜRGECİLİK","d":4,"s":"dunya","c":"Güçlü devletlerin başka coğrafyaların kaynak ve pazarlarını kendi çıkarına bağlaması."},{"w":"KRONİKÇİLİK","d":4,"s":"kaynak","c":"Olayları derin neden-sonuç analizi yapmadan yalnızca yıl sırasıyla kaydetme geleneği."},{"w":"HELENİZM","d":4,"s":"ilkcag","c":"Büyük İskender seferleriyle Doğu ve Yunan kültürlerinin kaynaştığı tarihî dönem."},{"w":"MERKANTİLİZM","d":4,"s":"dunya","c":"Bir ülkenin zenginliğini elindeki altın ve gümüş birikimine bağlayan ekonomi anlayışı."},{"w":"İLMİYE","d":4,"s":"osmanli","c":"Osmanlı devlet düzeninde eğitim, hukuk ve din hizmetlerini yürüten yönetici sınıf."},{"w":"DİPLOMATİK","d":4,"s":"kaynak","c":"Ferman, berat ve antlaşma gibi resmî belgelerin biçim ve gerçekliğini inceleyen bilim."},{"w":"SEYAHATNAME","d":4,"s":"kaynak","c":"Gezginlerin farklı ülke ve kentlerdeki gözlemlerini aktardığı tarihî gezi eseri."},{"w":"FEDERASYON","d":4,"s":"siyaset","c":"Birden fazla özerk eyaletin ortak bir anayasa altında birleştiği devlet modeli."},{"w":"ŞERİYE","d":4,"s":"osmanli","c":"Osmanlı kadılarının karar ve kayıtlarını tuttuğu yerel mahkeme sicillerinin adı."},{"w":"SİCİLLER","d":4,"s":"kaynak","c":"Mahkeme ve devlet dairelerinde yüzyıllarca biriken resmî karar defterleri."}]},{"id":"teknoloji","name":"Teknoloji","icon":"⚡","accent":"#64dfdf","desc":"Donanım, yazılım, ağ güvenliği, veri bilimi, elektronik ve uzay teknolojisi","words":[{"w":"EKRAN","d":1,"s":"donanim","c":"Cihazların görsel bilgiyi kullanıcıya yansıttığı görüntüleme yüzeyi."},{"w":"ROBOT","d":1,"s":"elektronik","c":"Programlanarak belirli görevleri otonom ya da kontrollü biçimde yapan makine."},{"w":"RADYO","d":1,"s":"iletisim","c":"Elektromanyetik dalgalarla ses yayınlarını uzak mesafelere taşıyan iletişim aracı."},{"w":"LAZER","d":1,"s":"elektronik","c":"Aynı faz ve dalga boyunda yoğunlaştırılmış, sapmadan ilerleyen güçlü ışık demeti."},{"w":"MODEM","d":1,"s":"ag","c":"Sayısal verileri iletişim hattı sinyallerine çevirip internet bağlantısı kuran aygıt."},{"w":"DOSYA","d":1,"s":"yazilim","c":"Bilgisayarda belirli bir adla saklanan veri, belge veya program birimi."},{"w":"ŞİFRE","d":1,"s":"ag","c":"Yetkisiz erişimi engellemek için kimlik doğrulamada kullanılan gizli karakter dizisi."},{"w":"KABLO","d":1,"s":"donanim","c":"Elektrik enerjisini veya veri sinyallerini ileten yalıtılmış tel demeti."},{"w":"ROKET","d":1,"s":"iletisim","c":"Yakıt tepkimesiyle itki üreterek yükleri atmosfer dışına taşıyan uzay aracı."},{"w":"RADAR","d":1,"s":"iletisim","c":"Yansıyan radyo dalgalarıyla uzaktaki cisimlerin yön ve hızını saptayan sistem."},{"w":"ANTEN","d":1,"s":"iletisim","c":"Elektromanyetik dalgaları havaya yayan veya havadan yakalayan metal yapı."},{"w":"SİNYAL","d":1,"s":"iletisim","c":"Bilgiyi elektrik akımı veya dalga biçiminde bir noktadan diğerine taşıyan işaret."},{"w":"KLAVYE","d":1,"s":"donanim","c":"Harf, rakam ve komutları tuşlar aracılığıyla bilgisayara aktaran giriş birimi."},{"w":"BELLEK","d":1,"s":"donanim","c":"İşlenen veri ve komutların geçici ya da kalıcı olarak tutulduğu depolama alanı."},{"w":"KAMERA","d":1,"s":"donanim","c":"Işığı lens ve algılayıcı yardımıyla fotoğraf veya hareketli görüntüye dönüştüren aygıt."},{"w":"KLASÖR","d":1,"s":"yazilim","c":"Bilgisayardaki belgeleri düzenli gruplar hâlinde bir arada tutan sanal dizin."},{"w":"TABLET","d":1,"s":"donanim","c":"Fiziksel klavye olmadan dokunmatik ekranla yönetilen ince taşınabilir bilgisayar."},{"w":"KULAKLIK","d":1,"s":"donanim","c":"Elektrik sinyallerini doğrudan kulağa yakın küçük hoparlörle sese çeviren aksesuar."},{"w":"BAĞLANTI","d":1,"s":"ag","c":"İki cihazın veya bir web adresinin başka bir kaynağa erişim kurması."},{"w":"KODLAMA","d":1,"s":"yazilim","c":"Bilgisayarın uygulayacağı komutları belirli bir programlama diliyle yazma işi."},{"w":"SÜRÜCÜ","d":1,"s":"yazilim","c":"İşletim sisteminin yazıcı veya ekran kartı gibi bir donanımla konuşmasını sağlayan yazılım."},{"w":"MİKROFON","d":1,"s":"donanim","c":"Havadaki ses titreşimlerini elektrik sinyaline dönüştüren kayıt birimi."},{"w":"HOPARLÖR","d":1,"s":"donanim","c":"Elektriksel ses verisini titreşim yoluyla duyulabilir ses dalgalarına çeviren aygıt."},{"w":"TARAYICI","d":1,"s":"yazilim","c":"Web sayfalarını indirip kullanıcıya etkileşimli biçimde gösteren temel uygulama."},{"w":"GÜNCELLEME","d":1,"s":"yazilim","c":"Mevcut bir programa yeni özellikler ekleyen veya güvenlik açıklarını kapatan sürüm."},{"w":"OPTİK","d":2,"s":"elektronik","c":"Veri aktarımında veya okumada elektrik yerine ışık ışınlarını kullanan teknoloji."},{"w":"DİJİTAL","d":2,"s":"yazilim","c":"Bilgiyi sürekli dalga yerine sıfır ve birlerden oluşan ayrık değerlerle işleyen sistem."},{"w":"SUNUCU","d":2,"s":"ag","c":"Ağ üzerindeki diğer cihazların isteklerine yanıt verip hizmet sağlayan güçlü bilgisayar."},{"w":"PİKSEL","d":2,"s":"donanim","c":"Dijital bir görüntüyü oluşturan en küçük renkli nokta birimi."},{"w":"SENSÖR","d":2,"s":"elektronik","c":"Sıcaklık, ışık veya hareket gibi fiziksel değişimleri elektronik sinyale çeviren algılayıcı."},{"w":"YAZICI","d":2,"s":"donanim","c":"Dijital metin ve grafikleri kâğıt ya da üç boyutlu nesne olarak üreten çevre birimi."},{"w":"DİYOT","d":2,"s":"elektronik","c":"Elektrik akımının devre içinde yalnızca tek yönde geçmesine izin veren eleman."},{"w":"DRONE","d":2,"s":"iletisim","c":"İçinde pilot bulunmadan uzaktan ya da otonom yönetilen çok pervaneli hava aracı."},{"w":"YAZILIM","d":2,"s":"yazilim","c":"Donanımın hangi işleri nasıl yapacağını belirleyen kod ve programların bütünü."},{"w":"DONANIM","d":2,"s":"donanim","c":"Bir bilişim sisteminin elle tutulabilen tüm fiziksel ve elektronik parçaları."},{"w":"İŞLEMCİ","d":2,"s":"donanim","c":"Komutları yorumlayıp aritmetik ve mantıksal hesaplamaları yürüten bilgisayar beyni."},{"w":"BATARYA","d":2,"s":"elektronik","c":"Kimyasal enerjiyi depolayarak taşınabilir cihazlara elektrik gücü sağlayan birim."},{"w":"İNTERNET","d":2,"s":"ag","c":"Dünya genelindeki bilgisayar ağlarını ortak kurallarla birbirine bağlayan küresel ağ."},{"w":"UYGULAMA","d":2,"s":"yazilim","c":"Son kullanıcının telefon veya bilgisayarda belirli bir işi yapması için geliştirilen program."},{"w":"ARAYÜZ","d":2,"s":"yazilim","c":"İnsan ile yazılım ya da iki farklı sistem arasında etkileşimi sağlayan tasarım katmanı."},{"w":"GÜVENLİK","d":2,"s":"ag","c":"Bilişim sistemlerini yetkisiz erişim, veri hırsızlığı ve saldırılara karşı koruma alanı."},{"w":"ÖNBELLEK","d":2,"s":"donanim","c":"Sık erişilen verileri çok daha hızlı okumak için işlemciye yakın tutan geçici depo."},{"w":"ÇÖZÜNÜRLÜK","d":2,"s":"donanim","c":"Bir ekranın yatay ve dikey eksende gösterebildiği toplam nokta yoğunluğu."},{"w":"KABLOSUZ","d":2,"s":"ag","c":"Fiziksel iletken olmadan radyo veya kızılötesi dalgalarla veri aktaran bağlantı türü."},{"w":"YÖNLENDİRİCİ","d":2,"s":"ag","c":"Veri paketlerini birden fazla ağ arasında en uygun yoldan hedefe ileten cihaz."},{"w":"VERİTABANI","d":2,"s":"yapay","c":"Büyük miktardaki düzenli bilginin hızlı sorgulanmak üzere depolandığı sistem."},{"w":"GÖRÜNTÜLEME","d":2,"s":"donanim","c":"Verilerin ekran, projektör veya tıbbi tarayıcıyla görsel çıktıya dönüştürülmesi."},{"w":"YÜKLEME","d":2,"s":"ag","c":"Yerel cihazdaki bir dosya veya verinin uzak bir sunucuya aktarılması işlemi."},{"w":"İNDİRME","d":2,"s":"ag","c":"Uzak bir sunucudan gelen yazılım veya dosyaların yerel depolamaya kopyalanması."},{"w":"SENKRON","d":2,"s":"yazilim","c":"Birden fazla cihazdaki veri veya saat akışının aynı anda birebir uyumlu tutulması."},{"w":"OTONOM","d":3,"s":"yapay","c":"İnsan müdahalesi olmadan çevresini algılayıp kendi kararlarıyla hareket edebilen sistem."},{"w":"ANAKART","d":3,"s":"donanim","c":"İşlemci, bellek ve tüm bileşenlerin birbiriyle haberleşmesini sağlayan temel devre levhası."},{"w":"FREKANS","d":3,"s":"elektronik","c":"Bir sinyalin veya işlemci saatinin saniyedeki titreşim ya da döngü sayısı."},{"w":"KUANTUM","d":3,"s":"yapay","c":"Klasik bitler yerine süperpozisyon hâlindeki kübitlerle hesaplama yapan yeni nesil yaklaşım."},{"w":"PROTOKOL","d":3,"s":"ag","c":"Ağ üzerindeki cihazların birbirini doğru anlaması için uyduğu iletişim kuralları bütünü."},{"w":"MİKROÇİP","d":3,"s":"elektronik","c":"Yarı iletken yonga üzerine milyonlarca devrenin sığdırıldığı minyatür elektronik parça."},{"w":"HOLOGRAM","d":3,"s":"elektronik","c":"Lazer girişimi sayesinde üç boyutlu derinlik hissi veren gelişmiş ışık görüntüsü."},{"w":"MODÜLERLİK","d":3,"s":"yazilim","c":"Büyük bir yazılımı bağımsız, değiştirilebilir parçalara bölerek tasarlama ilkesi."},{"w":"ALGORİTMA","d":3,"s":"yazilim","c":"Bir problemi çözmek için sonlu ve kesin adımlarla tanımlanan mantıksal yöntem."},{"w":"ŞİFRELEME","d":3,"s":"ag","c":"Verileri yalnızca doğru anahtara sahip kişilerin okuyabileceği gizli biçime dönüştürme."},{"w":"DERLEYİCİ","d":3,"s":"yazilim","c":"İnsanların yazdığı kaynak kodu bilgisayarın doğrudan çalıştıracağı makine diline çevirir."},{"w":"YORUMLAYICI","d":3,"s":"yazilim","c":"Kaynak kodu önceden makine dosyasına çevirmeden satır satır anında yürüten program."},{"w":"OTOMASYON","d":3,"s":"elektronik","c":"Tekrarlayan üretim veya yazılım süreçlerinin insan emeği en aza indirilerek yürütülmesi."},{"w":"YEDEKLEME","d":3,"s":"ag","c":"Veri kaybına karşı dosyaların başka bir depolama ortamında kopyasını saklama süreci."},{"w":"GECİKME","d":3,"s":"ag","c":"Bir veri paketinin gönderildiği andan hedefe ulaştığı ana kadar geçen bekleme süresi."},{"w":"VERİYOLU","d":3,"s":"donanim","c":"İşlemci, bellek ve çevre birimleri arasında bitlerin taşındığı anakart iletişim hattı."},{"w":"DOĞRULAMA","d":3,"s":"ag","c":"Kullanıcının veya verinin gerçekten iddia edilen kaynağa ait olduğunu kanıtlama adımı."},{"w":"SÜRÜMLEME","d":3,"s":"yazilim","c":"Yazılım kodundaki değişiklik geçmişini dallar ve kayıtlarla düzenli takip etme sistemi."},{"w":"KÜMELEME","d":3,"s":"yapay","c":"Etiketsiz verileri benzerlik özelliklerine göre otomatik gruplara ayıran öğrenme yöntemi."},{"w":"KONDANSATÖR","d":3,"s":"elektronik","c":"Elektrik yükünü elektrik alanında kısa süreli depolayıp gerektiğinde boşaltan devre elemanı."},{"w":"DİRENÇLER","d":3,"s":"elektronik","c":"Devreden geçen elektrik akımını sınırlayıp gerilim bölünmesi sağlayan temel bileşenler."},{"w":"İŞARETÇİ","d":3,"s":"yazilim","c":"Doğrudan veriyi değil, o verinin bellek içindeki adres konumunu saklayan değişken."},{"w":"KONTEYNER","d":3,"s":"yazilim","c":"Bir uygulamayı tüm bağımlılıklarıyla birlikte yalıtılmış paket hâlinde çalıştıran yapı."},{"w":"YAPILANDIRMA","d":3,"s":"yazilim","c":"Bir sistemin çalışma parametrelerini ortama göre ayarlayıp yönetme süreci."},{"w":"JİROSKOP","d":3,"s":"elektronik","c":"Telefon, uçak ve uydularda açısal dönüş ve denge yönelimini ölçen sensör."},{"w":"TELEMETRİ","d":4,"s":"iletisim","c":"Uzaktaki araç veya uydulardan ölçüm verilerinin kablosuz olarak merkeze aktarılması."},{"w":"SİMÜLASYON","d":4,"s":"yapay","c":"Gerçek bir sistemin davranışını bilgisayar ortamında matematiksel modelle canlandırma."},{"w":"TRANSİSTÖR","d":4,"s":"elektronik","c":"Elektrik akımını anahtarlayıp yükselten, modern dijital elektroniğin temel yapı taşı."},{"w":"BİYOMETRİK","d":4,"s":"ag","c":"Parmak izi veya iris gibi kişiye özgü fiziksel izlerle kimlik doğrulayan teknoloji."},{"w":"SİBERNETİK","d":4,"s":"yapay","c":"Canlılar ile makinelerdeki geri bildirim, iletişim ve kontrol mekanizmalarını inceleyen bilim."},{"w":"SANALLAŞMA","d":4,"s":"yazilim","c":"Tek bir fiziksel sunucu üzerinde birbirinden yalıtılmış birden fazla işletim sistemi çalıştırma."},{"w":"BLOKZİNCİR","d":4,"s":"ag","c":"İşlemlerin kriptografik özetlerle birbirine bağlanıp dağıtık defterde tutulduğu yapı."},{"w":"FİBEROPTİK","d":4,"s":"iletisim","c":"İnce cam lifler içinden ışık darbeleri göndererek çok yüksek hızda veri ileten hat."},{"w":"YARIİLETKEN","d":4,"s":"elektronik","c":"İletkenliği sıcaklık veya katkı maddesiyle hassas biçimde ayarlanabilen silisyum tabanlı malzeme."},{"w":"KRİPTOGRAFİ","d":4,"s":"ag","c":"Bilgi güvenliğini ve gizliliğini matematiksel yöntemlerle sağlamayı inceleyen uzmanlık alanı."},{"w":"MİKROİŞLEMCİ","d":4,"s":"donanim","c":"Merkezî işlem biriminin tüm işlevlerini tek bir tümleşik devre yongasında birleştiren parça."},{"w":"HEURİSTİK","d":4,"s":"yapay","c":"Kesin çözüm çok yavaş olduğunda yeterince iyi sonuca hızla ulaşan sezgisel yöntem."},{"w":"MODÜLASYON","d":4,"s":"iletisim","c":"Bilgi sinyalini uzaklara taşımak için yüksek frekanslı taşıyıcı dalgaya bindirme işlemi."},{"w":"DEMODÜLASYON","d":4,"s":"iletisim","c":"Taşıyıcı radyo dalgasından orijinal ses veya veri bilgisini yeniden ayıklama süreci."},{"w":"PARALELİZM","d":4,"s":"yazilim","c":"Bir hesaplama işini aynı anda birden fazla işlemci çekirdeğine bölerek hızlandırma."},{"w":"ASENKRON","d":4,"s":"yazilim","c":"Uzun süren bir işlemin bitmesini beklemeden diğer görevlerin akmasını sağlayan yürütme."},{"w":"HİPERVİZÖR","d":4,"s":"yazilim","c":"Fiziksel donanım kaynaklarını sanal makineler arasında yönetip paylaştıran yazılım katmanı."},{"w":"MİKRODENETİM","d":4,"s":"elektronik","c":"İşlemci, bellek ve giriş-çıkış pinlerini tek gömülü çipte toplayan kompakt kontrol birimi."},{"w":"FOTOVOLTAİK","d":4,"s":"elektronik","c":"Güneş ışığını hareketli parça olmadan doğrudan elektrik akımına dönüştüren hücre etkisi."},{"w":"SÜPERİLETKEN","d":4,"s":"elektronik","c":"Çok düşük sıcaklıklarda elektrik direnci sıfıra inen ve manyetik alan iten özel malzeme."},{"w":"ÖZYİNELEME","d":4,"s":"yazilim","c":"Bir fonksiyonun daha küçük alt problemleri çözmek için kendi kendini çağırması tekniği."},{"w":"POLİMORFİZM","d":4,"s":"yazilim","c":"Farklı nesne türlerinin aynı arayüz çağrısına kendi davranışlarıyla yanıt verebilmesi."},{"w":"SOYUTLAMA","d":4,"s":"yazilim","c":"Karmaşık uygulama ayrıntılarını gizleyip kullanıcıya yalnızca temel işlevleri sunma ilkesi."},{"w":"DEŞİFRE","d":4,"s":"ag","c":"Gizlenmiş veriyi doğru anahtar kullanarak tekrar okunabilir açık metne dönüştürme."},{"w":"İNDEKSLEME","d":4,"s":"yapay","c":"Milyonlarca kayıt arasında arama süresini milisaniyelere indiren hızlı erişim yapısı."}]}]}"""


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
            sub = str(item.get("s", "genel")).strip() or "genel"
            clean_words.append(
                {
                    "w": w,
                    "d": d,
                    "s": sub,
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


def _build_cross_topics() -> list[dict]:
    all_words: list[dict] = []
    for t in WORD_TOPICS:
        all_words.extend(t["words"])
    karma = {
        "id": "karma",
        "name": "Karma Çapraz",
        "icon": "✚",
        "accent": "#5fd9c2",
        "desc": "Tüm 8 konudan karışık kesişen çapraz bulmacalar",
        "words": all_words,
        "by_word": {x["w"]: x for x in all_words},
    }
    return [karma] + list(WORD_TOPICS)


CROSS_TOPICS: list[dict] = _build_cross_topics()
CROSS_TOPICS_BY_ID: dict[str, dict] = {t["id"]: t for t in CROSS_TOPICS}


def cross_chapter_profile(chapter: int) -> tuple[int, int, int, int, str, int]:
    """
    Çapraz bulmaca bölüm profili:
    (target_words, max_diff, max_len, max_dim, tier_label, tier_lvl)
    """
    if chapter <= 1:
        return (5, 2, 7, 10, "Kolay", 1)
    if chapter == 2:
        return (6, 2, 8, 11, "Orta", 2)
    if chapter == 3:
        return (7, 3, 9, 11, "Orta-İleri", 3)
    if chapter == 4:
        return (7, 4, 10, 12, "İleri", 3)
    return (8, 4, 11, 12, f"Uzman • Sv.{chapter - 4}", 4)


def generate_crossword(
    topic_id: str,
    chapter: int,
    slot: int,
    used_words: Optional[list[str]] = None,
) -> dict:
    """
    Deterministik, sıkı çapraz bulmaca kurallarına %100 uyan (çakışmasız,
    yanlış komşu temasız, tam bağlantılı) numaralı çapraz ızgara üretir.
    """
    topic = CROSS_TOPICS_BY_ID[topic_id]
    target_n, max_diff, max_len, max_dim, _lbl, _tlvl = cross_chapter_profile(chapter)
    used_set = set(used_words or [])
    pool = topic["words"]

    # Adayları önceliklendir: taze kelimeler -> uygun zorluk ve uzunluk -> orta uzunluk
    def _cand_rank(item: dict, attempt: int) -> tuple:
        w = item["w"]
        in_used = 1 if w in used_set else 0
        diff_over = max(0, item["d"] - max_diff)
        len_over = max(0, item["len"] - max_len)
        ideal_diff = min(4, 1 + (chapter - 1))
        diff_dist = abs(item["d"] - ideal_diff)
        tie = _deterministic_hash(f"cw:{topic_id}:{chapter}:{slot}:{attempt}:{w}") % 997
        return (in_used, diff_over, len_over, diff_dist, tie)

    best_layout: Optional[tuple[int, dict, list[dict]]] = None

    for attempt in range(4):
        ordered = sorted(pool, key=lambda it: _cand_rank(it, attempt))
        candidates = ordered[:90]
        if not candidates:
            candidates = list(pool)

        # İlk çapayı seç (bol sesli harfli 5-8 harfli kelime daha çok kesişim üretir)
        anchor_pool = [it for it in candidates[:25] if 5 <= it["len"] <= min(8, max_len)] or candidates[:10]
        anchor = anchor_pool[attempt % len(anchor_pool)]

        grid: dict[tuple[int, int], str] = {}
        cell_dirs: dict[tuple[int, int], set[str]] = {}
        placed: list[dict] = []
        placed_set: set[str] = set()

        def _commit(item: dict, sr: int, sc: int, d_dir: str) -> None:
            dr, dc = (0, 1) if d_dir == "H" else (1, 0)
            w = item["w"]
            for i, ch in enumerate(w):
                pos = (sr + i * dr, sc + i * dc)
                grid[pos] = ch
                cell_dirs.setdefault(pos, set()).add(d_dir)
            placed.append(
                {"w": w, "c": item["c"], "d": item["d"], "r": sr, "col": sc, "dir": d_dir}
            )
            placed_set.add(w)

        _commit(anchor, 0, 0, "H")
        min_r, max_r, min_c, max_c = 0, 0, 0, len(anchor["w"]) - 1

        def _try_place(item: dict, sr: int, sc: int, d_dir: str) -> Optional[tuple[int, int, int, int, int]]:
            w = item["w"]
            dr, dc = (0, 1) if d_dir == "H" else (1, 0)
            # Başlangıç öncesi ve bitiş sonrası boş olmalı
            if (sr - dr, sc - dc) in grid or (sr + len(w) * dr, sc + len(w) * dc) in grid:
                return None

            inter = 0
            nr_min, nr_max, nc_min, nc_max = min_r, max_r, min_c, max_c
            for i, ch in enumerate(w):
                r = sr + i * dr
                c = sc + i * dc
                if r < nr_min:
                    nr_min = r
                if r > nr_max:
                    nr_max = r
                if c < nc_min:
                    nc_min = c
                if c > nc_max:
                    nc_max = c
                if (r, c) in grid:
                    if grid[(r, c)] != ch:
                        return None
                    if d_dir in cell_dirs[(r, c)]:
                        return None
                    inter += 1
                else:
                    # Yeni yerleştirilen boş hücrenin dikey/yatay komşuları boş olmalı
                    if d_dir == "H":
                        if (r - 1, c) in grid or (r + 1, c) in grid:
                            return None
                    else:
                        if (r, c - 1) in grid or (r, c + 1) in grid:
                            return None
            if inter < 1:
                return None
            if (nr_max - nr_min + 1) > max_dim or (nc_max - nc_min + 1) > max_dim:
                return None
            return (inter, nr_min, nr_max, nc_min, nc_max)

        # Iteratif olarak hedef kelime sayısına kadar kesişen kelimeler ekle
        for _step in range(target_n - 1):
            h_cnt = sum(1 for p in placed if p["dir"] == "H")
            v_cnt = len(placed) - h_cnt
            best_move = None
            best_score = -10**9

            for item in candidates:
                w = item["w"]
                if w in placed_set:
                    continue
                for (er, ec), gch in list(grid.items()):
                    for k, ch in enumerate(w):
                        if ch != gch:
                            continue
                        for d_dir in ("V", "H"):
                            sr = er if d_dir == "H" else er - k
                            sc = ec - k if d_dir == "H" else ec
                            res = _try_place(item, sr, sc, d_dir)
                            if res is None:
                                continue
                            inter, nrmn, nrmx, ncmn, ncmx = res
                            bh = nrmx - nrmn + 1
                            bw = ncmx - ncmn + 1
                            bal = 22 if ((d_dir == "V" and v_cnt <= h_cnt) or (d_dir == "H" and h_cnt < v_cnt)) else 0
                            sc_val = inter * 45 + bal - (bh + bw) * 7 - abs(bh - bw) * 4
                            if sc_val > best_score:
                                best_score = sc_val
                                best_move = (item, sr, sc, d_dir, nrmn, nrmx, ncmn, ncmx)
            if best_move is None:
                break
            item, sr, sc, d_dir, min_r, max_r, min_c, max_c = best_move
            _commit(item, sr, sc, d_dir)

        bh = max_r - min_r + 1
        bw = max_c - min_c + 1
        inter_total = sum(1 for v in cell_dirs.values() if len(v) > 1)
        layout_score = len(placed) * 200 + inter_total * 50 - (bh + bw) * 8 - abs(bh - bw) * 6
        if best_layout is None or layout_score > best_layout[0]:
            best_layout = (layout_score, dict(grid), list(placed))

    assert best_layout is not None
    _lsc, raw_grid, raw_placed = best_layout

    # Koordinatları (0, 0) tabanına normalize et
    min_r = min(r for r, _c in raw_grid)
    max_r = max(r for r, _c in raw_grid)
    min_c = min(c for _r, c in raw_grid)
    max_c = max(c for _r, c in raw_grid)
    rows = max_r - min_r + 1
    cols = max_c - min_c + 1

    norm_grid: dict[tuple[int, int], str] = {
        (r - min_r, c - min_c): ch for (r, c), ch in raw_grid.items()
    }
    words_out: list[dict] = []
    for p in raw_placed:
        nr, nc = p["r"] - min_r, p["col"] - min_c
        dr, dc = (0, 1) if p["dir"] == "H" else (1, 0)
        cells = [(nr + i * dr, nc + i * dc) for i in range(len(p["w"]))]
        words_out.append(
            {
                "w": p["w"],
                "c": p["c"],
                "d": p["d"],
                "r": nr,
                "col": nc,
                "dir": p["dir"],
                "cells": cells,
                "num": 0,
            }
        )

    # Klasik okuma sırasıyla (yukarıdan aşağıya, soldan sağa) numara ata
    starts_map: dict[tuple[int, int], list[dict]] = {}
    for wd in words_out:
        starts_map.setdefault((wd["r"], wd["col"]), []).append(wd)

    cell_nums: dict[tuple[int, int], int] = {}
    cur_num = 1
    for r in range(rows):
        for c in range(cols):
            if (r, c) in starts_map:
                cell_nums[(r, c)] = cur_num
                for wd in starts_map[(r, c)]:
                    wd["num"] = cur_num
                cur_num += 1

    words_out.sort(key=lambda x: (0 if x["dir"] == "H" else 1, x["num"]))

    return {
        "c": 1,
        "topic_id": topic_id,
        "chapter": chapter,
        "slot": slot,
        "rows": rows,
        "cols": cols,
        "grid": norm_grid,
        "cell_nums": cell_nums,
        "words": words_out,
        "entries": {pos: "" for pos in norm_grid},
        "locked": set(),
        "solved_words": set(),
        "bad_cells": set(),
        "active_word_idx": 0,
        "cursor": words_out[0]["cells"][0],
        "miss": 0,
        "used": 0,
        "over": False,
    }


def chapter_profile(chapter: int) -> tuple[list[int], list[int], str, int]:
    """
    100 kelimelik havuz için 10+ bölümlük kademeli zorluk ve harf sayısı eğrisi.
    Dönüş: (target_diffs, target_lens, tier_label, tier_level)
    """
    profiles = {
        1: ([1, 1, 1, 1, 1, 1, 1, 1, 1, 1], [5, 5, 5, 5, 5, 5, 5, 6, 6, 6], "Kolay", 1),
        2: ([1, 1, 1, 1, 1, 1, 1, 1, 1, 1], [5, 5, 5, 5, 6, 6, 6, 6, 7, 7], "Kolay", 1),
        3: ([1, 1, 1, 1, 1, 2, 2, 2, 2, 2], [5, 5, 6, 6, 6, 6, 6, 7, 7, 7], "Kolay-Orta", 1),
        4: ([2, 2, 2, 2, 2, 2, 2, 2, 2, 2], [5, 6, 6, 6, 6, 7, 7, 7, 7, 8], "Orta", 2),
        5: ([2, 2, 2, 2, 2, 2, 2, 2, 2, 2], [6, 6, 6, 7, 7, 7, 7, 8, 8, 8], "Orta", 2),
        6: ([3, 3, 3, 3, 3, 3, 3, 3, 3, 3], [6, 6, 7, 7, 7, 7, 8, 8, 8, 9], "Orta-İleri", 3),
        7: ([3, 3, 3, 3, 3, 3, 3, 3, 3, 3], [6, 7, 7, 7, 8, 8, 8, 8, 9, 9], "İleri", 3),
        8: ([3, 3, 3, 3, 3, 4, 4, 4, 4, 4], [7, 7, 7, 8, 8, 8, 9, 9, 10, 10], "İleri", 3),
        9: ([4, 4, 4, 4, 4, 4, 4, 4, 4, 4], [7, 7, 8, 8, 8, 9, 9, 10, 10, 10], "Uzman", 4),
        10: ([4, 4, 4, 4, 4, 4, 4, 4, 4, 4], [7, 8, 8, 9, 9, 10, 10, 10, 10, 10], "Uzman", 4),
    }
    if chapter in profiles:
        return profiles[chapter]
    if chapter < 1:
        return profiles[1]
    return (
        [3, 3, 3, 4, 4, 4, 4, 4, 4, 4],
        [7, 7, 8, 8, 8, 9, 9, 10, 10, 10],
        f"Uzman • Sv.{chapter - 9}",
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
        "ch_lives": {},
        "used": [],
        "score": 0,
        "stars": 0,
    }


def _default_word_state() -> dict:
    return {
        "topics": {t["id"]: _default_word_topic_state() for t in WORD_TOPICS},
        "daily_hints": DAILY_WORD_HINTS,
        "daily_hints_date": "",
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


def _default_cross_topic_state() -> dict:
    return {
        "unlocked": 1,
        "completed": 0,
        "solved": {},
        "rewarded": {},
        "used": [],
        "score": 0,
        "stars": 0,
    }


def _default_cross_state() -> dict:
    return {
        "topics": {t["id"]: _default_cross_topic_state() for t in CROSS_TOPICS},
        "stats": {
            "solved": 0,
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
            "cross": _default_cross_state(),
        }
        self.load()
        self._ensure_word_schema()
        self._ensure_cross_schema()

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
            ts.setdefault("ch_lives", {})
            ts.setdefault("used", [])
            ts.setdefault("score", 0)
            ts.setdefault("stars", 0)
        w.setdefault("daily_hints", DAILY_WORD_HINTS)
        w.setdefault("daily_hints_date", "")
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

    def _ensure_cross_schema(self) -> None:
        cr = self.data.setdefault("cross", _default_cross_state())
        if not isinstance(cr, dict):
            cr = _default_cross_state()
            self.data["cross"] = cr
        topics = cr.setdefault("topics", {})
        for t in CROSS_TOPICS:
            ts = topics.setdefault(t["id"], _default_cross_topic_state())
            ts.setdefault("unlocked", 1)
            ts.setdefault("completed", 0)
            ts.setdefault("solved", {})
            ts.setdefault("rewarded", {})
            ts.setdefault("used", [])
            ts.setdefault("score", 0)
            ts.setdefault("stars", 0)
        st = cr.setdefault("stats", {})
        for k in ("solved", "points", "total_stars", "chapters_done"):
            st.setdefault(k, 0)

    def cross_topic_state(self, topic_id: str) -> dict:
        self._ensure_cross_schema()
        return self.data["cross"]["topics"][topic_id]

    def cross_chapter_solved_count(self, topic_id: str, chapter: int) -> int:
        ts = self.cross_topic_state(topic_id)
        return sum(
            1 for s in range(PUZZLES_PER_CHAPTER) if f"{chapter}-{s}" in ts["solved"]
        )

    def cross_chapter_stars(self, topic_id: str, chapter: int) -> int:
        ts = self.cross_topic_state(topic_id)
        return sum(
            int(ts["solved"][f"{chapter}-{s}"].get("s", 0))
            for s in range(PUZZLES_PER_CHAPTER)
            if f"{chapter}-{s}" in ts["solved"]
        )

    def is_cross_unlocked(self, topic_id: str, chapter: int, slot: int) -> bool:
        ts = self.cross_topic_state(topic_id)
        if chapter > int(ts["unlocked"]):
            return False
        if slot == 0:
            return True
        return f"{chapter}-{slot - 1}" in ts["solved"]

    def record_cross_result(
        self,
        topic_id: str,
        chapter: int,
        slot: int,
        words_list: list[str],
        miss: int,
        used_hints: int,
    ) -> dict:
        self.ensure_daily()
        ts = self.cross_topic_state(topic_id)
        cstats = self.data["cross"]["stats"]

        penalty = miss + used_hints
        stars = 3 if (miss == 0 and used_hints == 0) else (2 if penalty <= 2 else 1)

        self.data["win"] = int(self.data.get("win", 0)) + 1
        self.data["best"] = max(int(self.data.get("best", 0)), self.data["win"])
        pts = stars * 120 + len(words_list) * 45 + min(self.data["win"], 10) * 20

        pkey = f"{chapter}-{slot}"
        old = ts["solved"].get(pkey)
        if old is None:
            ts["solved"][pkey] = {"s": stars, "p": pts}
            cstats["solved"] = int(cstats.get("solved", 0)) + 1
            cstats["points"] = int(cstats.get("points", 0)) + pts
        else:
            ns = max(int(old.get("s", 0)), stars)
            np = max(int(old.get("p", 0)), pts)
            cstats["points"] = int(cstats.get("points", 0)) + max(0, np - int(old.get("p", 0))) + 25
            ts["solved"][pkey] = {"s": ns, "p": np}

        # Kullanılan kelimeleri kaydet (sonraki çapraz bulmacalarda tekrar azaltılsın)
        used = [w for w in ts.get("used", []) if w not in words_list]
        used.extend(words_list)
        ts["used"] = used[-400:]

        ts["stars"] = sum(int(v.get("s", 0)) for v in ts["solved"].values())
        ch_bonus_sum = sum(500 + int(k) * 100 for k in ts["rewarded"].keys())
        ts["score"] = sum(int(v.get("p", 0)) for v in ts["solved"].values()) + ch_bonus_sum

        day = self.data["day"]
        day["w"] += 1
        day["s"] += stars
        if used_hints == 0:
            day["c"] += 1

        ch_done = False
        bonus_pts = 0
        next_ch = None
        ch_key = str(chapter)
        if (
            self.cross_chapter_solved_count(topic_id, chapter) >= PUZZLES_PER_CHAPTER
            and not ts["rewarded"].get(ch_key)
        ):
            bonus_pts = 500 + chapter * 100
            ts["rewarded"][ch_key] = 1
            ts["completed"] = len(ts["rewarded"])
            ts["unlocked"] = max(int(ts["unlocked"]), chapter + 1)
            ts["score"] += bonus_pts
            cstats["points"] = int(cstats.get("points", 0)) + bonus_pts
            cstats["chapters_done"] = sum(
                int(x.get("completed", 0)) for x in self.data["cross"]["topics"].values()
            )
            ch_done = True
            next_ch = chapter + 1

        cstats["total_stars"] = self.cross_stars()
        msgs = self.collect_rewards()
        self.save()
        return {
            "stars": stars,
            "points": pts,
            "chapter_completed": ch_done,
            "chapter_bonus_pts": bonus_pts,
            "next_chapter": next_ch,
            "messages": msgs,
        }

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
        self.ensure_daily_word_hints()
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

    def ensure_daily_word_hints(self) -> int:
        """Her gün başı sabit 5 harf açma hakkı verir; gün içinde bitince yenilenmez."""
        self._ensure_word_schema()
        today = self._day_str(0)
        w = self.data["word"]
        if w.get("daily_hints_date") != today:
            w["daily_hints_date"] = today
            w["daily_hints"] = DAILY_WORD_HINTS
            self.save()
        return max(0, int(w.get("daily_hints", 0)))

    def word_hints_left(self) -> int:
        return self.ensure_daily_word_hints()

    def consume_word_hint(self) -> bool:
        if self.ensure_daily_word_hints() <= 0:
            return False
        self.data["word"]["daily_hints"] = int(self.data["word"]["daily_hints"]) - 1
        self.save()
        return True

    def get_chapter_lives(self, topic_id: str, chapter: int) -> int:
        ts = self.topic_state(topic_id)
        val = ts["ch_lives"].get(str(chapter), CHAPTER_MAX_LIVES)
        return max(0, min(CHAPTER_MAX_LIVES, int(val)))

    def lose_chapter_life(self, topic_id: str, chapter: int) -> int:
        ts = self.topic_state(topic_id)
        rem = max(0, self.get_chapter_lives(topic_id, chapter) - 1)
        ts["ch_lives"][str(chapter)] = rem
        self.save()
        return rem

    def fail_and_reroll_chapter(self, topic_id: str, chapter: int) -> list[str]:
        """
        Bölümdeki 3 yanlış hakkı dolduğunda bölümü 1. soruya döndürür
        ve önceki soruları tekrar etmeyecek şekilde taze 10 yeni soru oluşturur.
        """
        self.ensure_daily()
        ts = self.topic_state(topic_id)
        stats = self.data["word"]["stats"]
        ch_key = str(chapter)
        old_words = list(ts["chapters"].get(ch_key, []))

        stats["attempts"] = int(stats.get("attempts", 0)) + 1
        stats["streak"] = 0
        self.data["win"] = 0

        # Henüz tamamlanmamış bir bölümse ilerlemeyi 0/10'a çek (1. soruya dön)
        if not ts["rewarded"].get(ch_key):
            for s in range(PUZZLES_PER_CHAPTER):
                ts["solved"].pop(f"{chapter}-{s}", None)
            ts["stars"] = sum(int(v.get("s", 0)) for v in ts["solved"].values())
            chapter_bonus_sum = sum(
                500 + int(k) * 100 for k in ts["rewarded"].keys()
            )
            ts["score"] = (
                sum(int(v.get("p", 0)) for v in ts["solved"].values()) + chapter_bonus_sum
            )
            stats["total_stars"] = self.word_stars()

        # Eski soruları görülmüş olarak işaretle ve bölümü tamamen farklı sorularla yenile
        if old_words:
            used_list = [w for w in ts.get("used", []) if w not in old_words]
            used_list.extend(old_words)
            ts["used"] = used_list[-400:]
        ts["chapters"].pop(ch_key, None)
        ts["ch_lives"][ch_key] = CHAPTER_MAX_LIVES
        fresh = self.ensure_chapter(
            topic_id, chapter, exclude_words=set(old_words), force_new=True
        )
        self.save()
        return fresh

    # -- Kare bulmaca + çapraz + kelime toplam metrikleri --
    def grid_stars(self) -> int:
        return sum(
            int(x.get("s", 0))
            for k, x in self.data["lv"].items()
            if not k.startswith("5-") and not k.startswith("1-")
        )

    def cross_stars(self) -> int:
        self._ensure_cross_schema()
        return sum(
            int(ts.get("stars", 0))
            for ts in self.data["cross"]["topics"].values()
        )

    def word_stars(self) -> int:
        return sum(
            int(ts.get("stars", 0))
            for ts in self.data["word"]["topics"].values()
        )

    def stars(self) -> int:
        return self.grid_stars() + self.cross_stars() + self.word_stars()

    def grid_score(self) -> int:
        return sum(
            int(x.get("p", 0))
            for k, x in self.data["lv"].items()
            if not k.startswith("5-") and not k.startswith("1-")
        )

    def cross_score(self) -> int:
        self._ensure_cross_schema()
        return sum(
            int(ts.get("score", 0))
            for ts in self.data["cross"]["topics"].values()
        )

    def word_score(self) -> int:
        return sum(
            int(ts.get("score", 0))
            for ts in self.data["word"]["topics"].values()
        )

    def score(self) -> int:
        return self.grid_score() + self.cross_score() + self.word_score()

    def count(self, c: int) -> int:
        if c == 1:
            self._ensure_cross_schema()
            return sum(
                len(ts.get("solved", {}))
                for ts in self.data["cross"]["topics"].values()
            )
        if c == 5:
            return sum(
                len(ts.get("solved", {}))
                for ts in self.data["word"]["topics"].values()
            )
        prefix = f"{c}-"
        return sum(1 for k in self.data["lv"] if k.startswith(prefix))

    def total_completed_puzzles(self) -> int:
        grid_done = sum(
            1 for k in self.data["lv"] if not k.startswith("5-") and not k.startswith("1-")
        )
        return grid_done + self.count(1) + self.count(5)

    def cat_open(self, c: int) -> bool:
        if c in (0, 1, 5):
            return True
        if c == 2:
            return self.count(0) >= NEED or self.count(1) >= NEED
        return self.count(c - 1) >= NEED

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

    def ensure_chapter(
        self,
        topic_id: str,
        chapter: int,
        *,
        exclude_words: Optional[set[str]] = None,
        force_new: bool = False,
    ) -> list[str]:
        """
        Belirtilen konu ve ana bölüm için 10 kelimelik benzersiz ve alt konu açısından
        dengeli seri oluşturur. Havuzdaki tüm kelimeler tüketilmeden tekrar yapmaz;
        henüz hiç çözülmemiş eski bölümlerde tekrar varsa genişletilmiş havuzla yeniler.
        """
        ts = self.topic_state(topic_id)
        ch_key = str(chapter)
        topic = WORD_TOPICS_BY_ID[topic_id]
        pool = topic["words"]
        by_word = topic["by_word"]
        excl = exclude_words or set()

        # Diğer tüm bölümlerde kullanılmış kelimelerin sırasını çıkar
        other_seq: list[str] = []
        for k_str in sorted(ts["chapters"].keys(), key=lambda x: int(x) if x.isdigit() else 0):
            if k_str == ch_key:
                continue
            ch_list = ts["chapters"].get(k_str)
            if isinstance(ch_list, list):
                other_seq.extend(w for w in ch_list if w in by_word)
        for w in ts.get("used", []):
            if w in by_word and w not in other_seq:
                other_seq.append(w)

        other_set = set(other_seq) | excl
        unused_avail = sum(1 for item in pool if item["w"] not in other_set)

        existing = ts["chapters"].get(ch_key)
        if (
            not force_new
            and isinstance(existing, list)
            and len(existing) == PUZZLES_PER_CHAPTER
            and all(w in by_word for w in existing)
        ):
            solved_in_ch = self.chapter_solved_count(topic_id, chapter)
            has_repeat = any(w in other_set for w in existing)
            # Oyuncu bu bölümden en az 1 bulmaca çözdüyse asla bozma;
            # hiç çözülmemişse ve yeni havuzda taze kelimeler varsa tekrarları temizle
            if solved_in_ch > 0 or not (has_repeat and unused_avail >= PUZZLES_PER_CHAPTER):
                return existing

        target_diffs, target_lens, _label, _tier = chapter_profile(chapter)
        last_seen: dict[str, int] = {}
        for idx, w in enumerate(other_seq):
            last_seen[w] = idx
        hist_len = len(other_seq)
        reroll_salt = len(ts.get("used", []))

        chosen: list[str] = []
        chosen_set: set[str] = set()
        sub_counts: dict[str, int] = {}

        # Kalan (henüz görülmemiş) kelimelerdeki alt konu paylarını hesapla
        avail_items = [it for it in pool if it["w"] not in last_seen and it["w"] not in excl] or pool
        avail_total = max(1, len(avail_items))
        avail_sub: dict[str, int] = {}
        for it in avail_items:
            sk = it.get("s", "genel")
            avail_sub[sk] = avail_sub.get(sk, 0) + 1

        for slot in range(PUZZLES_PER_CHAPTER):
            td = target_diffs[slot]
            tl = target_lens[slot]
            best_word = None
            best_score = None

            for item in pool:
                w = item["w"]
                if w in chosen_set:
                    continue
                if w in excl:
                    recency_pen = 120000
                elif w in last_seen:
                    age = hist_len - last_seen[w]
                    if age <= PUZZLES_PER_CHAPTER * 4:
                        recency_pen = 60000 - age * 200
                    else:
                        recency_pen = 25000 - min(age, 200) * 60
                else:
                    recency_pen = 0
                diff_pen = abs(item["d"] - td) * 600
                len_pen = abs(item["bucket"] - tl) * 45
                sk = item.get("s", "genel")
                fair_share = max(1.0, (avail_sub.get(sk, 1) / avail_total) * PUZZLES_PER_CHAPTER)
                sub_pen = int((sub_counts.get(sk, 0) / fair_share) * 180)
                tie = _deterministic_hash(f"{topic_id}:{chapter}:{slot}:{reroll_salt}:{w}") % 29
                total = recency_pen + diff_pen + len_pen + sub_pen + tie
                if best_score is None or total < best_score:
                    best_score = total
                    best_word = w

            if best_word is None:
                best_word = pool[slot % len(pool)]["w"]

            chosen.append(best_word)
            chosen_set.add(best_word)
            sub_key = by_word[best_word].get("s", "genel")
            sub_counts[sub_key] = sub_counts.get(sub_key, 0) + 1
            last_seen[best_word] = hist_len + slot

        ts["chapters"][ch_key] = chosen
        other_seq.extend(chosen)
        ts["used"] = other_seq[-400:]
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

        # 10/10 Bölüm tamamlama kontrolü (günlük 5 harf açma hakkına dokunmaz!)
        ch_key = str(chapter)
        if self.chapter_solved_count(topic_id, chapter) >= PUZZLES_PER_CHAPTER:
            ts["ch_lives"][ch_key] = CHAPTER_MAX_LIVES
            if not ts["rewarded"].get(ch_key):
                bonus_pts = 500 + chapter * 100
                ts["rewarded"][ch_key] = 1
                ts["completed"] = len(ts["rewarded"])
                ts["unlocked"] = max(int(ts["unlocked"]), chapter + 1)
                ts["score"] += bonus_pts
                stats["points"] = int(stats.get("points", 0)) + bonus_pts
                stats["chapters_done"] = sum(
                    int(t_st.get("completed", 0))
                    for t_st in self.data["word"]["topics"].values()
                )
                # Sonraki bölümü önceden hazırla
                self.ensure_chapter(topic_id, chapter + 1)
                result_info["chapter_completed"] = True
                result_info["chapter_bonus_pts"] = bonus_pts
                result_info["chapter_bonus_hints"] = 0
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
    """
    Kolay/Orta (d <= 2) sorularda karışık harf tuşları,
    İleri/Uzman (d >= 3) sorularda düz Türkçe klavye ile serbest yazım modu kurar.
    """
    word = entry["w"]
    is_free = int(entry["d"]) >= 3
    letters: list[str] = []
    if not is_free:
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
        "mode": "free" if is_free else "tiles",
        "topic_id": topic_id,
        "chapter": chapter,
        "slot": slot,
        "entry": entry,
        "w": word,
        "clue": entry["c"],
        "diff": entry["d"],
        "L": letters,
        "typed": [""] * len(word),
        "locked": {},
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
# Çapraz Bulmaca Izgarası (Tkinter Canvas)
# ---------------------------------------------------------------------------
class CrosswordBoard(tk.Canvas):
    """Yatay ve dikey kesişen numaralı çapraz bulmaca ızgarası."""

    def __init__(
        self,
        parent: tk.Widget,
        game_data: dict,
        accent: str,
        on_select: Callable[[tuple[int, int]], None],
    ) -> None:
        super().__init__(
            parent,
            width=380,
            height=300,
            bg=THEME["bg"],
            highlightthickness=0,
            bd=0,
            cursor="hand2",
        )
        self.g = game_data
        self.accent = accent
        self.on_select = on_select
        self.cell_rects: dict[tuple[int, int], tuple[float, float, float, float]] = {}

        self.bind("<Configure>", lambda _e: self.redraw())
        self.bind("<Button-1>", self._on_click)

    def _on_click(self, e: tk.Event) -> None:
        for pos, (x1, y1, x2, y2) in self.cell_rects.items():
            if x1 <= e.x <= x2 and y1 <= e.y <= y2:
                self.on_select(pos)
                return

    def redraw(self) -> None:
        self.delete("all")
        g = self.g
        w = max(self.winfo_width(), 220)
        h = max(self.winfo_height(), 180)
        rows, cols = g["rows"], g["cols"]
        pad = 6
        gap = 3 if max(rows, cols) <= 10 else 2
        cell = min(
            (w - 2 * pad - gap * (cols - 1)) / cols,
            (h - 2 * pad - gap * (rows - 1)) / rows,
            40.0,
        )
        grid_w = cols * cell + (cols - 1) * gap
        grid_h = rows * cell + (rows - 1) * gap
        ox = (w - grid_w) / 2
        oy = (h - grid_h) / 2
        rad = max(4.0, min(8.0, cell * 0.18))

        active_word = g["words"][g["active_word_idx"]]
        active_cells = set(active_word["cells"])
        solved_cells: set[tuple[int, int]] = set()
        for w_idx in g["solved_words"]:
            solved_cells.update(g["words"][w_idx]["cells"])

        self.cell_rects = {}
        num_fs = max(7, int(cell * 0.24))
        ch_fs = max(10, int(cell * 0.48))

        for (r, c) in g["grid"]:
            x1 = ox + c * (cell + gap)
            y1 = oy + r * (cell + gap)
            x2 = x1 + cell
            y2 = y1 + cell
            self.cell_rects[(r, c)] = (x1, y1, x2, y2)

            is_cur = (r, c) == g["cursor"]
            is_act = (r, c) in active_cells
            is_sol = (r, c) in solved_cells
            is_bad = (r, c) in g["bad_cells"]
            is_lck = (r, c) in g["locked"]

            if is_bad:
                fill = "#592234"
                outline = THEME["bad"]
                ow = 2
            elif is_cur:
                fill = "#334780"
                outline = THEME["lit"]
                ow = 3
            elif is_sol:
                fill = "#1c4a48"
                outline = THEME["teal"]
                ow = 2 if is_act else 1
            elif is_act:
                fill = "#28396b"
                outline = self.accent
                ow = 2
            else:
                fill = THEME["card"]
                outline = "#324375"
                ow = 1

            draw_rounded_rect(
                self, x1, y1, x2, y2, r=rad, fill=fill, outline=outline, width=ow
            )

            num = g["cell_nums"].get((r, c))
            if num is not None:
                self.create_text(
                    x1 + 3,
                    y1 + 2,
                    text=str(num),
                    fill=THEME["lit"] if is_act else THEME["mut"],
                    anchor="nw",
                    font=(FONT_FAMILY, num_fs, "bold"),
                )

            ch = g["entries"].get((r, c), "")
            if ch:
                fg = (
                    THEME["bad"]
                    if is_bad
                    else (
                        THEME["lit"]
                        if is_lck
                        else (THEME["teal_hi"] if is_sol else THEME["ink"])
                    )
                )
                self.create_text(
                    (x1 + x2) / 2,
                    (y1 + y2) / 2 + (2 if num is not None else 0),
                    text=ch,
                    fill=fg,
                    font=(FONT_FAMILY, ch_fs, "bold"),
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
        cat = self.game.get("c")
        if cat == 1:
            if e.keysym == "BackSpace":
                self._cross_backspace()
                return
            if e.keysym in ("Return", "KP_Enter"):
                self._cross_check()
                return
            if e.keysym == "Tab":
                self._cross_step_clue(1)
                return
            if e.keysym in ("Left", "Right", "Up", "Down"):
                self._cross_arrow(e.keysym)
                return
            ch = e.char
            if ch:
                up = tr_upper(ch)
                if up in TR_ALPHABET:
                    self._cross_type_char(up)
            return
        if cat == 5:
            if self.game.get("mode") == "free":
                if e.keysym == "BackSpace":
                    self._free_backspace()
                    return
                if e.keysym in ("Return", "KP_Enter"):
                    self._free_submit()
                    return
            ch = e.char
            if not ch:
                return
            up = tr_upper(ch)
            if up in TR_ALPHABET:
                if self.game.get("mode") == "free":
                    self._free_type_char(up)
                else:
                    self._tap_word_char(up)
        else:
            ch = e.char
            if not ch:
                return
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
        for c in (4, 3, 2, 0):
            if self.state.cat_open(c):
                for i in range(LEVELS_PER_CAT):
                    if f"{c}-{i}" not in self.state.data["lv"]:
                        self.play_level(c, i)
                        return
        self.show_categories()

    # ------------------------------------------------------------------
    # Ekran 2: Kategoriler (Kare Bulmacalar + Çapraz Bulmaca + 8 Konulu Kelime)
    # ------------------------------------------------------------------
    def show_categories(self) -> None:
        self._clear_screen(back_action=self.show_menu)
        self._header("Kategoriler", self.show_menu)

        scroll = ScrollableFrame(self.container)
        scroll.pack(fill="both", expand=True)

        for c, (name, desc, _k) in enumerate(CATS):
            is_open = self.state.cat_open(c)
            done_cnt = self.state.count(c)
            if c == 1:
                ch_done = int(self.state.data["cross"]["stats"].get("chapters_done", 0))
                title = f"{name} ({done_cnt} bulmaca)"
                subtitle = f"Karma + 8 konu çengel bulmaca • {ch_done} bölüm bitti"
                prog = min(1.0, (done_cnt % 10) / 10 if done_cnt > 0 else 0.0)
                cmd: Callable[[], None] = self.show_cross_topics
            elif c == 5:
                ch_done = int(self.state.data["word"]["stats"].get("chapters_done", 0))
                title = f"{name} ({done_cnt} bulmaca)"
                subtitle = f"8 konu, sonsuz bölüm • {ch_done} bölüm tamamlandı"
                prog = min(1.0, (done_cnt % 10) / 10 if done_cnt > 0 else 0.0)
                cmd = self.show_word_topics
            else:
                title = f"{name} ({done_cnt}/{LEVELS_PER_CAT})"
                if is_open:
                    subtitle = desc
                elif c == 2:
                    subtitle = f"Artı veya Çapraz'da {NEED} bölüm bitir"
                else:
                    subtitle = f"Önceki kategoride {NEED} bölüm bitir"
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
    # Ekran 3: Yol Haritası — Kare Bulmacalar (0, 2, 3, 4)
    # ------------------------------------------------------------------
    def show_levels(
        self, c: int, transition: Optional[tuple[int, int]] = None
    ) -> None:
        if c == 1:
            self.show_cross_topics()
            return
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
        if c == 1:
            self.show_cross_topics()
            return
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
            text=(
                f"{sol} bulmaca çözüldü  •  Doğruluk %{acc}  •  "
                f"Günlük Harf Açma: {self.state.word_hints_left()}/{DAILY_WORD_HINTS}"
            ),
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
        ch_lives = self.state.get_chapter_lives(topic_id, chapter)
        self._pill(meta_r, f"Zorluk: {tier_label}", fg=tier_color, bg=THEME["bg"])
        self._pill(meta_r, f"{min_l}–{max_l} harf", fg=THEME["ink"], bg=THEME["bg"])
        self._pill(
            meta_r,
            f"♥ {ch_lives}/{CHAPTER_MAX_LIVES} Hak",
            fg=THEME["bad"] if ch_lives <= 1 else THEME["teal"],
            bg=THEME["bg"],
        )
        self._pill(meta_r, f"+{500 + chapter * 100}p", fg=THEME["lit"], bg=THEME["bg"])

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
                "milestone": f"🏆 Bölüm {chapter} Ödülü (+{500 + chapter * 100} Puan)",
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

    # -- Ekran W3: Kelime Bulmacası Oynanışı (Kolay/Orta: Karışık Harfler • Zor/Uzman: Düz Klavye) --
    def play_word_puzzle(self, topic_id: str, chapter: int, slot: int) -> None:
        self.state.ensure_daily_word_hints()
        topic = WORD_TOPICS_BY_ID[topic_id]
        words = self.state.ensure_chapter(topic_id, chapter)
        entry = topic["by_word"][words[slot]]
        g = build_word_puzzle(topic_id, chapter, slot, entry)

        self._clear_screen(back_action=lambda: self.show_word_chapter(topic_id, chapter))
        self.game = g
        is_free = g["mode"] == "free"

        self._header(
            f"{topic['name']} • Böl.{chapter} ({slot + 1}/10)",
            lambda: self.show_word_chapter(topic_id, chapter),
        )

        # Rozetler: Zorluk, Harf Sayısı, Giriş Modu, Seri
        badge_row = tk.Frame(self.container, bg=THEME["bg"])
        badge_row.pack(fill="x", pady=(0, 8))
        d_name, d_col = DIFF_LABELS[entry["d"]]
        self._pill(badge_row, f"Zorluk: {d_name}", fg=d_col, bg=THEME["card"])
        self._pill(badge_row, f"{entry['len']} harf", fg=THEME["ink"], bg=THEME["card"])
        if is_free:
            self._pill(badge_row, "⌨ Düz Klavye", fg=THEME["lit"], bg=THEME["card"])
        cur_streak = int(self.state.data["word"]["stats"].get("streak", 0))
        if cur_streak >= 2:
            self._pill(
                badge_row,
                f"🔥 {cur_streak} Seri",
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

        help_txt = (
            "Zor mod: İpucu harf yok! Düz klavyeden cevabı sıfırdan yaz ve onayla."
            if is_free
            else "Harfleri sırayla seç veya klavyeden yaz. 3 hak tüm bölüm için geçerlidir."
        )
        tk.Label(
            self.container,
            text=help_txt,
            bg=THEME["bg"],
            fg=THEME["mut"],
            font=(FONT_FAMILY, 9),
            anchor="w",
        ).pack(fill="x", pady=(0, 6))

        # Cevap kutuları (5'ten 12 harfe kadar uyumlu)
        ans_wrap = tk.Frame(self.container, bg=THEME["bg"])
        ans_wrap.pack(fill="both", expand=True)
        ans_inner = tk.Frame(ans_wrap, bg=THEME["bg"])
        ans_inner.place(relx=0.5, rely=0.5, anchor="center")

        wlen = len(g["w"])
        slot_w = 36 if wlen <= 7 else (31 if wlen <= 9 else (27 if wlen <= 11 else 25))
        slot_fs = 17 if wlen <= 7 else (15 if wlen <= 9 else 13)
        self.ans_boxes: list[tk.Frame] = []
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
            self.ans_boxes.append(box)
            self.ans_labels.append(lbl)

        self.lives_lbl = tk.Label(
            self.container,
            text="",
            bg=THEME["bg"],
            fg=THEME["mut"],
            font=(FONT_FAMILY, 11, "bold"),
        )
        self.lives_lbl.pack(pady=(4, 8))

        self.word_btns: list[RoundedButton] = []
        self.word_used: list[bool] = []
        self.free_submit_btn: Optional[RoundedButton] = None

        if is_free:
            # Düz 29 harfli Türkçe klavye (karışık ipucu harfleri yok!)
            kb_wrap = tk.Frame(self.container, bg=THEME["bg"])
            kb_wrap.pack(fill="x", pady=(0, 8))
            for r_idx, row_chars in enumerate(TR_QWERTY_ROWS):
                r_frame = tk.Frame(kb_wrap, bg=THEME["bg"])
                r_frame.pack(fill="x", pady=2)
                for col_i in range(len(row_chars)):
                    r_frame.columnconfigure(col_i, weight=1, uniform=f"qk{r_idx}")
                for col_i, ch in enumerate(row_chars):
                    btn = RoundedButton(
                        r_frame,
                        ch,
                        command=(lambda letter=ch: self._free_type_char(letter)),
                        height=42,
                        radius=10,
                        font_size=12,
                    )
                    btn.grid(row=0, column=col_i, sticky="nsew", padx=2)

            act_row = tk.Frame(self.container, bg=THEME["bg"])
            act_row.pack(fill="x", pady=(4, 8))
            act_row.columnconfigure(0, weight=1, uniform="fa")
            act_row.columnconfigure(1, weight=2, uniform="fa")

            RoundedButton(
                act_row,
                "⌫ Sil",
                self._free_backspace,
                height=44,
                radius=12,
                font_size=11,
            ).grid(row=0, column=0, sticky="ew", padx=(0, 5))

            self.free_submit_btn = RoundedButton(
                act_row,
                "✓ Kontrol Et",
                self._free_submit,
                primary=True,
                disabled=True,
                height=44,
                radius=12,
                font_size=12,
            )
            self.free_submit_btn.grid(row=0, column=1, sticky="ew", padx=(5, 0))
        else:
            # Kolay & Orta: Karışık harf tuşları (5 sütunlu ızgara)
            keys_frame = tk.Frame(self.container, bg=THEME["bg"])
            keys_frame.pack(fill="x", pady=(0, 10))
            for col in range(5):
                keys_frame.columnconfigure(col, weight=1, uniform="kcol")

            self.word_used = [False] * len(g["L"])
            for j, ch in enumerate(g["L"]):
                btn = RoundedButton(
                    keys_frame,
                    ch,
                    command=(lambda idx=j: self._tap_word_btn(idx)),
                    height=50,
                    radius=13,
                    font_size=15,
                )
                btn.grid(row=j // 5, column=j % 5, sticky="nsew", padx=4, pady=4)
                self.word_btns.append(btn)

        # Kontroller (Günlük sabit 5 harf açma hakkı + Temizle/Yenile)
        ctrl_row = tk.Frame(self.container, bg=THEME["bg"])
        ctrl_row.pack(fill="x")
        ctrl_row.columnconfigure(0, weight=2, uniform="wc")
        ctrl_row.columnconfigure(1, weight=1, uniform="wc")

        self.word_hint_btn = RoundedButton(
            ctrl_row,
            self._word_hint_label(),
            self._hint_word,
            disabled=not self._can_use_word_hint(),
            height=46,
            font_size=11,
        )
        self.word_hint_btn.grid(row=0, column=0, sticky="ew", padx=(0, 5))

        RoundedButton(
            ctrl_row,
            "Temizle" if is_free else "Yenile",
            (self._free_clear if is_free else (lambda: self.play_word_puzzle(topic_id, chapter, slot))),
            height=46,
            font_size=11,
        ).grid(row=0, column=1, sticky="ew", padx=(5, 0))

        self._draw_word()

    def _can_use_word_hint(self) -> bool:
        return self.state.word_hints_left() > 0

    def _word_hint_label(self) -> str:
        rem = self.state.word_hints_left()
        if rem > 0:
            return f"Harf aç ({rem}/{DAILY_WORD_HINTS} günlük)"
        return "Harf aç bitti (Yarın 5 hak)"

    def _draw_word(self, flash_bad: bool = False) -> None:
        if not self.game:
            return
        g = self.game
        accent = WORD_TOPICS_BY_ID[g["topic_id"]]["accent"]
        if g["mode"] == "free":
            first_empty = next(
                (i for i in range(len(g["w"])) if not g["typed"][i] and i not in g["locked"]),
                -1,
            )
            for idx, lbl in enumerate(self.ans_labels):
                if idx in g["locked"]:
                    lbl.configure(text=g["locked"][idx], fg=THEME["lit"])
                    self.ans_boxes[idx].configure(bg=THEME["lit"])
                else:
                    ch = g["typed"][idx]
                    lbl.configure(text=ch, fg=THEME["bad"] if flash_bad else THEME["ink"])
                    self.ans_boxes[idx].configure(
                        bg=THEME["bad"] if flash_bad else (THEME["white"] if idx == first_empty else accent)
                    )
            if self.free_submit_btn is not None:
                all_filled = all(
                    (i in g["locked"]) or bool(g["typed"][i]) for i in range(len(g["w"]))
                )
                self.free_submit_btn.set_disabled(not all_filled or g["over"])
        else:
            for idx, lbl in enumerate(self.ans_labels):
                lbl.configure(text=g["w"][idx] if idx < g["pos"] else "", fg=THEME["ink"])

        rem = self.state.get_chapter_lives(g["topic_id"], g["chapter"])
        hearts = "♥ " * rem + "♡ " * (CHAPTER_MAX_LIVES - rem)
        self.lives_lbl.configure(
            text=f"{hearts.strip()}   •   Bölüm hakkı: {rem}/{CHAPTER_MAX_LIVES}",
            fg=THEME["bad"] if rem <= 1 else THEME["mut"],
        )

    def _free_type_char(self, ch: str) -> None:
        if not self.game or self.game["over"] or self.game["mode"] != "free":
            return
        g = self.game
        idx = next(
            (i for i in range(len(g["w"])) if i not in g["locked"] and not g["typed"][i]),
            -1,
        )
        if idx < 0:
            return
        g["typed"][idx] = ch
        self._beep(420 + idx * 30, 0.05)
        self._draw_word()

    def _free_backspace(self) -> None:
        if not self.game or self.game["over"] or self.game["mode"] != "free":
            return
        g = self.game
        for i in range(len(g["w"]) - 1, -1, -1):
            if i not in g["locked"] and g["typed"][i]:
                g["typed"][i] = ""
                self._beep(240, 0.05)
                self._draw_word()
                return

    def _free_clear(self) -> None:
        if not self.game or self.game["over"] or self.game["mode"] != "free":
            return
        g = self.game
        for i in range(len(g["w"])):
            if i not in g["locked"]:
                g["typed"][i] = ""
        self._draw_word()

    def _free_submit(self) -> None:
        if not self.game or self.game["over"] or self.game["mode"] != "free":
            return
        g = self.game
        chars = [g["locked"].get(i) or g["typed"][i] for i in range(len(g["w"]))]
        if any(not c for c in chars):
            return
        guess = "".join(chars)
        if guess == g["w"]:
            self._end_word_puzzle(True)
        else:
            g["miss"] += 1
            rem = self.state.lose_chapter_life(g["topic_id"], g["chapter"])
            self._beep(160, 0.14)
            self._draw_word(flash_bad=True)
            if rem <= 0:
                self._fail_word_chapter()
            else:
                my_tok = self.token
                def _reset_after_flash() -> None:
                    if my_tok == self.token and self.game and not self.game["over"]:
                        for i in range(len(self.game["w"])):
                            if i not in self.game["locked"]:
                                self.game["typed"][i] = ""
                        self._draw_word(flash_bad=False)
                self.root.after(360, _reset_after_flash)

    def _tap_word_char(self, ch: str) -> None:
        if not self.game or self.game["over"] or self.game["mode"] != "tiles":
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
            rem = self.state.lose_chapter_life(g["topic_id"], g["chapter"])
            self._beep(160, 0.12)
            self.word_btns[j].flash_bad()
            self._draw_word()
            if rem <= 0:
                self._fail_word_chapter()

    def _hint_word(self) -> None:
        if not self.game or self.game["over"] or not self._can_use_word_hint():
            return
        g = self.game
        if g["mode"] == "free":
            # Kilitli olmayan ilk boş veya hatalı harf konumunu aç ve kilitle
            target_idx = next(
                (i for i in range(len(g["w"])) if i not in g["locked"] and g["typed"][i] != g["w"][i]),
                next((i for i in range(len(g["w"])) if i not in g["locked"]), -1),
            )
            if target_idx < 0:
                return
            if not self.state.consume_word_hint():
                return
            g["used"] += 1
            g["locked"][target_idx] = g["w"][target_idx]
            g["typed"][target_idx] = g["w"][target_idx]
            self._beep(760, 0.08)
            self.word_hint_btn.set_text(self._word_hint_label())
            self.word_hint_btn.set_disabled(not self._can_use_word_hint())
            self._draw_word()
            chars = [g["locked"].get(i) or g["typed"][i] for i in range(len(g["w"]))]
            if "".join(chars) == g["w"]:
                self._end_word_puzzle(True)
        else:
            target = g["w"][g["pos"]]
            j = next(
                (k for k, ch in enumerate(g["L"]) if not self.word_used[k] and ch == target),
                -1,
            )
            if j < 0:
                return
            if not self.state.consume_word_hint():
                return
            g["used"] += 1
            self.word_hint_btn.set_text(self._word_hint_label())
            self.word_hint_btn.set_disabled(not self._can_use_word_hint())
            self._tap_word_btn(j)

    def _fail_word_chapter(self) -> None:
        """Bölümün 3 hakkı doldu: bölümü taze sorularla yenile ve 1. soruya döndür."""
        assert self.game is not None
        g = self.game
        g["over"] = True
        my_token = self.token
        self.state.fail_and_reroll_chapter(g["topic_id"], g["chapter"])
        self._beep(160, 0.28)
        snapshot = dict(g)
        self.root.after(
            480,
            lambda: self._show_word_result(my_token, snapshot, False, {"chapter_reset": True}),
        )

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

        if won and res.get("chapter_completed"):
            heading = f"🏆 Bölüm {ch} Tamamlandı!"
            head_col = THEME["lit"]
        elif won:
            heading = "Bulmaca Tamam!"
            head_col = THEME["ink"]
        else:
            heading = "Bölüm Hakların Bitti!"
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
                text=(
                    f"Bölüm {ch} için verilen 3 yanlış hakkın doldu.\n"
                    "Bölüm 1. sorudan başlayacak şekilde tamamen YENİ sorularla yenilendi;\n"
                    "önceki sorular tekrar karşına çıkmayacak!"
                ),
                bg=THEME["bg"],
                fg=THEME["mut"],
                font=(FONT_FAMILY, 10),
                wraplength=370,
                justify="center",
            ).pack(pady=(6, 12))

        tk.Frame(self.container, bg=THEME["bg"]).pack(fill="both", expand=True)

        if won:
            if res.get("chapter_completed") and res.get("next_chapter"):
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
                height=48,
            ).pack(fill="x", pady=(0, 8))
        else:
            RoundedButton(
                self.container,
                "Yeni Sorularla Başla (1/10)",
                command=(lambda: self.play_word_puzzle(tid, ch, 0)),
                primary=True,
                height=54,
                font_size=14,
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

    # ==================================================================
    # ÇAPRAZ BULMACA (CROSSWORD — Karma + 8 Konu • Sonsuz Yol Haritası)
    # ==================================================================
    def show_cross_topics(self) -> None:
        self.state.ensure_daily()
        self._clear_screen(back_action=self.show_categories)
        self._header("Çapraz Bulmaca", self.show_categories)

        cstats = self.state.data["cross"]["stats"]
        summary_card = self._card_frame(self.container, accent=THEME["teal"], pady=(0, 10))
        tk.Label(
            summary_card,
            text=(
                f"★ {self.state.cross_stars()} Yıldız   •   "
                f"{cstats.get('points', 0)} Puan   •   "
                f"{cstats.get('solved', 0)} Bulmaca"
            ),
            bg=THEME["card"],
            fg=THEME["ink"],
            font=(FONT_FAMILY, 10, "bold"),
            anchor="w",
        ).pack(fill="x")
        tk.Label(
            summary_card,
            text=(
                f"Yatay ve dikey kesişen kelimeleri çöz  •  "
                f"Günlük Harf Açma: {self.state.word_hints_left()}/{DAILY_WORD_HINTS}"
            ),
            bg=THEME["card"],
            fg=THEME["mut"],
            font=(FONT_FAMILY, 9),
            anchor="w",
        ).pack(fill="x", pady=(2, 0))

        scroll = ScrollableFrame(self.container)
        scroll.pack(fill="both", expand=True)

        for topic in CROSS_TOPICS:
            tid = topic["id"]
            ts = self.state.cross_topic_state(tid)
            unlocked_ch = int(ts["unlocked"])
            done_in_ch = self.state.cross_chapter_solved_count(tid, unlocked_ch)
            pct = int(round((done_in_ch / PUZZLES_PER_CHAPTER) * 100))

            RoundedButton(
                scroll.inner,
                f"{topic['icon']}  {topic['name']}",
                command=(lambda t_id=tid, ch=unlocked_ch: self.show_cross_chapter(t_id, ch)),
                subtitle=(
                    f"Bölüm {unlocked_ch} ({done_in_ch}/10) • "
                    f"{ts['completed']} bölüm bitti • ★ {ts['stars']} • {ts['score']} p"
                ),
                badge=f"%{pct}",
                align="left",
                height=74,
                font_size=13,
                progress=done_in_ch / PUZZLES_PER_CHAPTER,
                accent=topic["accent"],
            ).pack(fill="x", pady=(0, 9))

    def show_cross_chapter(
        self,
        topic_id: str,
        chapter: Optional[int] = None,
        transition: Optional[tuple[int, int]] = None,
    ) -> None:
        topic = CROSS_TOPICS_BY_ID[topic_id]
        ts = self.state.cross_topic_state(topic_id)
        unlocked = int(ts["unlocked"])
        if chapter is None or chapter < 1:
            chapter = unlocked
        if chapter > unlocked:
            chapter = unlocked

        self._clear_screen(back_action=self.show_cross_topics)
        self._header(f"{topic['icon']} {topic['name']}", self.show_cross_topics)

        # Bölüm sekmeleri
        nav_frame = tk.Frame(self.container, bg=THEME["bg"])
        nav_frame.pack(fill="x", pady=(0, 8))

        start_ch = max(1, chapter - 2)
        end_ch = min(unlocked, start_ch + 3)
        start_ch = max(1, end_ch - 3)
        if start_ch > 1:
            RoundedButton(
                nav_frame,
                "‹",
                command=(lambda: self.show_cross_chapter(topic_id, start_ch - 1)),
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
                command=(lambda n=ch_num: self.show_cross_chapter(topic_id, n)),
                primary=is_active,
                width=76,
                height=36,
                radius=11,
                font_size=10,
                outline_override=topic["accent"] if (is_done and not is_active) else None,
            ).pack(side="left", padx=(0, 5))

        RoundedButton(
            nav_frame,
            f"🔒 Böl.{unlocked + 1}",
            disabled=True,
            width=82,
            height=36,
            radius=11,
            font_size=10,
        ).pack(side="left")

        target_n, _md, _ml, _mdim, tier_label, tier_lvl = cross_chapter_profile(chapter)
        tier_color = DIFF_LABELS[tier_lvl][1]
        solved_cnt = self.state.cross_chapter_solved_count(topic_id, chapter)
        ch_stars = self.state.cross_chapter_stars(topic_id, chapter)

        info_card = self._card_frame(self.container, accent=topic["accent"], pady=(0, 8))
        top_r = tk.Frame(info_card, bg=THEME["card"])
        top_r.pack(fill="x")
        tk.Label(
            top_r,
            text=f"Çapraz Bölüm {chapter}  •  {solved_cnt}/10",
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
        self._pill(meta_r, f"~{target_n} kelime", fg=THEME["ink"], bg=THEME["bg"])
        self._pill(meta_r, f"+{500 + chapter * 100}p", fg=THEME["lit"], bg=THEME["bg"])

        milestones = {
            0: f"✚ Bölüm {chapter} Başlangıcı",
            5: "⚡ Yarı Yol",
            9: "🔥 Bölüm Finali",
        }
        nodes: list[dict] = []
        next_slot: Optional[int] = None
        for slot in range(PUZZLES_PER_CHAPTER):
            rec = ts["solved"].get(f"{chapter}-{slot}")
            is_open = self.state.is_cross_unlocked(topic_id, chapter, slot)
            if rec:
                status = "done"
                stars = int(rec["s"])
                sub = ""
                tag = "Çapraz"
            elif is_open:
                if next_slot is None:
                    next_slot = slot
                    status = "current"
                    tag = "◀ Sıradaki" if (slot % 4 == 2) else "Sıradaki ▶"
                else:
                    status = "unlocked"
                    tag = ""
                stars = 0
                sub = f"~{target_n} kelime"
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
                    "milestone": milestones.get(slot),
                    "on_click": (lambda s=slot: self.play_crossword(topic_id, chapter, s)),
                }
            )

        ch_done = solved_cnt >= PUZZLES_PER_CHAPTER
        nodes.append(
            {
                "label": "🏆",
                "status": "gate_open" if ch_done else "gate_locked",
                "stars": 0,
                "sub": f"Bölüm {chapter + 1}'e Geç →" if ch_done else f"Bölüm {chapter + 1} Kapısı",
                "tag": "AÇILDI!" if ch_done else "",
                "milestone": f"🏆 Bölüm {chapter} Ödülü (+{500 + chapter * 100} Puan)",
                "on_click": (lambda: self.show_cross_chapter(topic_id, chapter + 1)),
            }
        )

        road = RoadmapView(
            self.container,
            nodes,
            accent=topic["accent"],
            transition=transition,
            on_arrive=lambda: self._beep(880, 0.09),
            seed_key=f"cross-{topic_id}-{chapter}",
        )
        road.pack(fill="both", expand=True, pady=(0, 8))

        if next_slot is not None:
            RoundedButton(
                self.container,
                f"Çapraz {next_slot + 1}'i Oyna",
                command=(lambda s=next_slot: self.play_crossword(topic_id, chapter, s)),
                primary=True,
                height=52,
                font_size=14,
            ).pack(fill="x")
        elif unlocked > chapter:
            RoundedButton(
                self.container,
                f"Bölüm {chapter + 1} Yoluna Geç →",
                command=(lambda: self.show_cross_chapter(topic_id, chapter + 1)),
                primary=True,
                height=52,
                font_size=14,
            ).pack(fill="x")

    def play_crossword(
        self,
        topic_id: str,
        chapter: int,
        slot: int,
        existing_game: Optional[dict] = None,
    ) -> None:
        self.state.ensure_daily_word_hints()
        topic = CROSS_TOPICS_BY_ID[topic_id]
        ts = self.state.cross_topic_state(topic_id)
        g = existing_game or generate_crossword(topic_id, chapter, slot, ts.get("used", []))

        self._clear_screen(back_action=lambda: self.show_cross_chapter(topic_id, chapter))
        self.game = g

        self._header(
            f"{topic['name']} • Böl.{chapter} ({slot + 1}/10)",
            lambda: self.show_cross_chapter(topic_id, chapter),
            right_text=f"İpuçları ({len(g['solved_words'])}/{len(g['words'])})",
            right_fn=self._show_cross_clues,
        )
        # Header sağ buton referansını sakla
        self.cross_clue_list_btn: Optional[RoundedButton] = None
        for child in self.container.winfo_children()[0].winfo_children():
            if isinstance(child, RoundedButton) and child._text.startswith("İpuçları"):
                self.cross_clue_list_btn = child

        # Aktif ipucu çubuğu
        clue_card = self._card_frame(self.container, accent=topic["accent"], pady=(0, 6))
        top_c = tk.Frame(clue_card, bg=THEME["card"])
        top_c.pack(fill="x")
        self.cross_dir_lbl = tk.Label(
            top_c,
            text="",
            bg=THEME["card"],
            fg=topic["accent"],
            font=(FONT_FAMILY, 10, "bold"),
            anchor="w",
        )
        self.cross_dir_lbl.pack(side="left", fill="x", expand=True)

        RoundedButton(
            top_c, "◀", lambda: self._cross_step_clue(-1), width=32, height=28, radius=8, font_size=10
        ).pack(side="left", padx=2)
        RoundedButton(
            top_c, "⇄", self._cross_toggle_dir, width=34, height=28, radius=8, font_size=10
        ).pack(side="left", padx=2)
        RoundedButton(
            top_c, "▶", lambda: self._cross_step_clue(1), width=32, height=28, radius=8, font_size=10
        ).pack(side="left", padx=(2, 0))

        self.cross_clue_lbl = tk.Label(
            clue_card,
            text="",
            bg=THEME["card"],
            fg=THEME["ink"],
            font=(FONT_FAMILY, 10),
            wraplength=375,
            justify="left",
            anchor="w",
        )
        self.cross_clue_lbl.pack(fill="x", pady=(4, 0))

        # Etkileşimli çapraz bulmaca tahtası
        board_wrap = tk.Frame(self.container, bg=THEME["bg"])
        board_wrap.pack(fill="both", expand=True, pady=(0, 6))
        self.cross_board = CrosswordBoard(
            board_wrap, g, topic["accent"], on_select=self._cross_select_cell
        )
        self.cross_board.pack(fill="both", expand=True)

        # Düz 29 harfli Türkçe QWERTY klavye
        kb_wrap = tk.Frame(self.container, bg=THEME["bg"])
        kb_wrap.pack(fill="x", pady=(0, 6))
        for r_idx, row_chars in enumerate(TR_QWERTY_ROWS):
            r_frame = tk.Frame(kb_wrap, bg=THEME["bg"])
            r_frame.pack(fill="x", pady=2)
            for col_i in range(len(row_chars)):
                r_frame.columnconfigure(col_i, weight=1, uniform=f"cq{r_idx}")
            for col_i, ch in enumerate(row_chars):
                RoundedButton(
                    r_frame,
                    ch,
                    command=(lambda letter=ch: self._cross_type_char(letter)),
                    height=38,
                    radius=9,
                    font_size=11,
                ).grid(row=0, column=col_i, sticky="nsew", padx=2)

        # Alt kontrol satırı
        ctrl = tk.Frame(self.container, bg=THEME["bg"])
        ctrl.pack(fill="x")
        ctrl.columnconfigure(0, weight=1, uniform="cc")
        ctrl.columnconfigure(1, weight=2, uniform="cc")
        ctrl.columnconfigure(2, weight=1, uniform="cc")

        RoundedButton(
            ctrl, "⌫ Sil", self._cross_backspace, height=44, radius=11, font_size=10
        ).grid(row=0, column=0, sticky="ew", padx=(0, 4))

        self.cross_hint_btn = RoundedButton(
            ctrl,
            self._word_hint_label(),
            self._cross_hint,
            disabled=not self._can_use_word_hint(),
            height=44,
            radius=11,
            font_size=10,
        )
        self.cross_hint_btn.grid(row=0, column=1, sticky="ew", padx=4)

        RoundedButton(
            ctrl, "✓ Kontrol", self._cross_check, primary=True, height=44, radius=11, font_size=10
        ).grid(row=0, column=2, sticky="ew", padx=(4, 0))

        self._cross_refresh()

    def _cross_words_at(self, pos: tuple[int, int]) -> list[int]:
        assert self.game is not None
        return [idx for idx, wd in enumerate(self.game["words"]) if pos in wd["cells"]]

    def _cross_is_cell_locked(self, pos: tuple[int, int]) -> bool:
        assert self.game is not None
        if pos in self.game["locked"]:
            return True
        for w_idx in self.game["solved_words"]:
            if pos in self.game["words"][w_idx]["cells"]:
                return True
        return False

    def _cross_select_cell(self, pos: tuple[int, int]) -> None:
        if not self.game or self.game["over"] or pos not in self.game["grid"]:
            return
        g = self.game
        g["bad_cells"].discard(pos)
        w_idxs = self._cross_words_at(pos)
        if not w_idxs:
            return
        if pos == g["cursor"] and len(w_idxs) > 1:
            cur_pos = w_idxs.index(g["active_word_idx"]) if g["active_word_idx"] in w_idxs else 0
            g["active_word_idx"] = w_idxs[(cur_pos + 1) % len(w_idxs)]
        elif g["active_word_idx"] not in w_idxs:
            # Çözülmemiş kelimeyi tercih et
            unsolved = [i for i in w_idxs if i not in g["solved_words"]]
            g["active_word_idx"] = unsolved[0] if unsolved else w_idxs[0]
        g["cursor"] = pos
        self._cross_refresh()

    def _cross_toggle_dir(self) -> None:
        if not self.game or self.game["over"]:
            return
        g = self.game
        w_idxs = self._cross_words_at(g["cursor"])
        if len(w_idxs) > 1:
            cur = w_idxs.index(g["active_word_idx"]) if g["active_word_idx"] in w_idxs else 0
            g["active_word_idx"] = w_idxs[(cur + 1) % len(w_idxs)]
            self._cross_refresh()
        else:
            self._cross_step_clue(1)

    def _cross_step_clue(self, delta: int) -> None:
        if not self.game or self.game["over"]:
            return
        g = self.game
        n = len(g["words"])
        nxt = (g["active_word_idx"] + delta) % n
        g["active_word_idx"] = nxt
        wd = g["words"][nxt]
        # İlk boş hücreye odaklan
        first_open = next(
            (p for p in wd["cells"] if not g["entries"][p] and not self._cross_is_cell_locked(p)),
            wd["cells"][0],
        )
        g["cursor"] = first_open
        self._cross_refresh()

    def _cross_arrow(self, keysym: str) -> None:
        if not self.game or self.game["over"]:
            return
        dr, dc = {"Up": (-1, 0), "Down": (1, 0), "Left": (0, -1), "Right": (0, 1)}[keysym]
        r, c = self.game["cursor"]
        nxt = (r + dr, c + dc)
        if nxt in self.game["grid"]:
            self._cross_select_cell(nxt)

    def _cross_type_char(self, ch: str) -> None:
        if not self.game or self.game["over"]:
            return
        g = self.game
        wd = g["words"][g["active_word_idx"]]
        cur = g["cursor"]
        if cur not in wd["cells"]:
            cur = wd["cells"][0]

        # Kilitli hücredeysek aktif kelimedeki bir sonraki kilitsiz hücreye geç
        if self._cross_is_cell_locked(cur):
            c_idx = wd["cells"].index(cur)
            nxt = next(
                (p for p in wd["cells"][c_idx + 1 :] if not self._cross_is_cell_locked(p)),
                None,
            )
            if nxt is None:
                return
            cur = nxt

        g["entries"][cur] = ch
        g["bad_cells"].discard(cur)
        self._beep(420, 0.05)

        # Aktif kelime içinde bir sonraki boş/kilitsiz hücreye ilerle
        c_idx = wd["cells"].index(cur)
        nxt_pos = next(
            (p for p in wd["cells"][c_idx + 1 :] if not g["entries"][p] and not self._cross_is_cell_locked(p)),
            next(
                (p for p in wd["cells"][c_idx + 1 :] if not self._cross_is_cell_locked(p)),
                cur,
            ),
        )
        g["cursor"] = nxt_pos
        self._cross_evaluate_words()

    def _cross_backspace(self) -> None:
        if not self.game or self.game["over"]:
            return
        g = self.game
        wd = g["words"][g["active_word_idx"]]
        cur = g["cursor"]
        if cur in wd["cells"]:
            if g["entries"][cur] and not self._cross_is_cell_locked(cur):
                g["entries"][cur] = ""
                g["bad_cells"].discard(cur)
                self._beep(240, 0.05)
                self._cross_refresh()
                return
            c_idx = wd["cells"].index(cur)
            for k in range(c_idx - 1, -1, -1):
                p = wd["cells"][k]
                if not self._cross_is_cell_locked(p):
                    g["cursor"] = p
                    g["entries"][p] = ""
                    g["bad_cells"].discard(p)
                    self._beep(240, 0.05)
                    self._cross_refresh()
                    return

    def _cross_hint(self) -> None:
        if not self.game or self.game["over"] or not self._can_use_word_hint():
            return
        g = self.game
        wd = g["words"][g["active_word_idx"]]
        cur = g["cursor"]
        target = cur if (cur in g["grid"] and not self._cross_is_cell_locked(cur) and g["entries"][cur] != g["grid"][cur]) else None
        if target is None:
            target = next(
                (p for p in wd["cells"] if not self._cross_is_cell_locked(p) and g["entries"][p] != g["grid"][p]),
                next(
                    (p for p in g["grid"] if not self._cross_is_cell_locked(p) and g["entries"][p] != g["grid"][p]),
                    None,
                ),
            )
        if target is None or not self.state.consume_word_hint():
            return
        g["used"] += 1
        g["entries"][target] = g["grid"][target]
        g["locked"].add(target)
        g["bad_cells"].discard(target)
        g["cursor"] = target
        self._beep(760, 0.08)
        self.cross_hint_btn.set_text(self._word_hint_label())
        self.cross_hint_btn.set_disabled(not self._can_use_word_hint())
        self._cross_evaluate_words()

    def _cross_check(self) -> None:
        if not self.game or self.game["over"]:
            return
        g = self.game
        wrong: set[tuple[int, int]] = set()
        for pos, expected in g["grid"].items():
            val = g["entries"][pos]
            if val and val != expected:
                wrong.add(pos)
        g["bad_cells"] = wrong
        if wrong:
            g["miss"] += 1
            self._beep(160, 0.14)
        else:
            self._beep(620, 0.08)
        self._cross_evaluate_words()

    def _cross_evaluate_words(self) -> None:
        if not self.game:
            return
        g = self.game
        newly_solved = False
        for idx, wd in enumerate(g["words"]):
            if idx in g["solved_words"]:
                continue
            if all(g["entries"][p] == g["grid"][p] for p in wd["cells"]):
                g["solved_words"].add(idx)
                newly_solved = True

        if len(g["solved_words"]) == len(g["words"]):
            g["over"] = True
            self._cross_refresh()
            my_tok = self.token
            words_list = [wd["w"] for wd in g["words"]]
            res = self.state.record_cross_result(
                g["topic_id"], g["chapter"], g["slot"], words_list, g["miss"], g["used"]
            )
            notes = (523, 659, 784, 1047, 1319) if res["chapter_completed"] else (523, 659, 784, 1047)
            for idx, freq in enumerate(notes):
                self._beep(freq, 0.15, delay_ms=idx * 85)
            snap = {
                "topic_id": g["topic_id"],
                "chapter": g["chapter"],
                "slot": g["slot"],
                "word_count": len(g["words"]),
                "miss": g["miss"],
                "used": g["used"],
            }
            self.root.after(480, lambda: self._show_cross_result(my_tok, snap, res))
            return

        if newly_solved:
            self._beep(740, 0.1)
            # Aktif kelime çözüldüyse sıradaki çözülmemiş kelimeye geç
            if g["active_word_idx"] in g["solved_words"]:
                nxt = next(
                    (i for i in range(len(g["words"])) if i not in g["solved_words"]),
                    0,
                )
                g["active_word_idx"] = nxt
                wd = g["words"][nxt]
                g["cursor"] = next(
                    (p for p in wd["cells"] if not g["entries"][p]),
                    wd["cells"][0],
                )
        self._cross_refresh()

    def _cross_refresh(self) -> None:
        if not self.game or self.game.get("c") != 1:
            return
        g = self.game
        wd = g["words"][g["active_word_idx"]]
        dir_txt = "YATAY →" if wd["dir"] == "H" else "DİKEY ↓"
        done_mark = "  ✓" if g["active_word_idx"] in g["solved_words"] else ""
        self.cross_dir_lbl.configure(
            text=f"{wd['num']}. {dir_txt}  ({len(wd['w'])} harf){done_mark}"
        )
        self.cross_clue_lbl.configure(text=wd["c"])
        if self.cross_clue_list_btn is not None:
            self.cross_clue_list_btn.set_text(
                f"İpuçları ({len(g['solved_words'])}/{len(g['words'])})"
            )
        self.cross_board.redraw()

    def _show_cross_clues(self) -> None:
        if not self.game or self.game.get("c") != 1:
            return
        saved_game = self.game
        tid = saved_game["topic_id"]
        ch = saved_game["chapter"]
        slot = saved_game["slot"]
        topic = CROSS_TOPICS_BY_ID[tid]

        self._clear_screen(back_action=lambda: self.play_crossword(tid, ch, slot, saved_game))
        self._header("Tüm İpuçları", lambda: self.play_crossword(tid, ch, slot, saved_game))

        scroll = ScrollableFrame(self.container)
        scroll.pack(fill="both", expand=True)

        for d_code, heading in (("H", "Yatay →"), ("V", "Dikey ↓")):
            tk.Label(
                scroll.inner,
                text=heading,
                bg=THEME["bg"],
                fg=topic["accent"],
                font=(FONT_FAMILY, 13, "bold"),
                anchor="w",
            ).pack(fill="x", pady=(6, 6))
            for idx, wd in enumerate(saved_game["words"]):
                if wd["dir"] != d_code:
                    continue
                is_done = idx in saved_game["solved_words"]
                card = self._card_frame(scroll.inner, done=is_done, pady=(0, 6))

                def _jump(_e=None, w_i=idx) -> None:
                    saved_game["active_word_idx"] = w_i
                    w_obj = saved_game["words"][w_i]
                    saved_game["cursor"] = next(
                        (p for p in w_obj["cells"] if not saved_game["entries"][p]),
                        w_obj["cells"][0],
                    )
                    self.play_crossword(tid, ch, slot, saved_game)

                title_l = tk.Label(
                    card,
                    text=f"{wd['num']}. ({len(wd['w'])} harf)" + ("  ✓ " + wd["w"] if is_done else ""),
                    bg=THEME["card"],
                    fg=THEME["teal"] if is_done else THEME["lit"],
                    font=(FONT_FAMILY, 10, "bold"),
                    anchor="w",
                    cursor="hand2",
                )
                title_l.pack(fill="x")
                clue_l = tk.Label(
                    card,
                    text=wd["c"],
                    bg=THEME["card"],
                    fg=THEME["ink"],
                    font=(FONT_FAMILY, 10),
                    wraplength=360,
                    justify="left",
                    anchor="w",
                    cursor="hand2",
                )
                clue_l.pack(fill="x", pady=(2, 0))
                for w_el in (card, title_l, clue_l):
                    w_el.bind("<Button-1>", _jump)

    def _show_cross_result(self, expected_token: int, snap: dict, res: dict) -> None:
        if expected_token != self.token:
            return
        tid = snap["topic_id"]
        ch = snap["chapter"]
        slot = snap["slot"]
        topic = CROSS_TOPICS_BY_ID[tid]
        self._clear_screen(back_action=lambda: self.show_cross_chapter(tid, ch))

        tk.Frame(self.container, bg=THEME["bg"]).pack(fill="both", expand=True)

        heading = (
            f"🏆 Çapraz Bölüm {ch} Tamam!"
            if res.get("chapter_completed")
            else "Çapraz Bulmaca Tamam!"
        )
        tk.Label(
            self.container,
            text=heading,
            bg=THEME["bg"],
            fg=THEME["lit"] if res.get("chapter_completed") else THEME["ink"],
            font=(FONT_FAMILY, 22, "bold"),
        ).pack(pady=(0, 6))

        star_str = " ".join("★" if j < res["stars"] else "☆" for j in range(3))
        tk.Label(
            self.container,
            text=star_str,
            bg=THEME["bg"],
            fg=THEME["lit"],
            font=(FONT_FAMILY, 38, "bold"),
        ).pack(pady=(0, 8))

        tk.Label(
            self.container,
            text=(
                f"{snap['word_count']} kesişen kelime çözüldü\n"
                f"+{res['points']} puan  •  {snap['used']} ipucu"
            ),
            bg=THEME["bg"],
            fg=THEME["mut"],
            font=(FONT_FAMILY, 11),
            justify="center",
        ).pack(pady=(0, 12))

        if res.get("chapter_completed"):
            rew = self._card_frame(self.container, accent=THEME["lit"], pady=(0, 10))
            tk.Label(
                rew,
                text=f"✨ {topic['name']} — Bölüm {ch} Ödülü!",
                bg=THEME["card"],
                fg=THEME["lit"],
                font=(FONT_FAMILY, 12, "bold"),
                anchor="w",
            ).pack(fill="x")
            tk.Label(
                rew,
                text=f"+{res['chapter_bonus_pts']} Bonus Puan\n🔓 Bölüm {res['next_chapter']} kilidi açıldı!",
                bg=THEME["card"],
                fg=THEME["ink"],
                font=(FONT_FAMILY, 10),
                justify="left",
                anchor="w",
            ).pack(fill="x", pady=(4, 0))

        for msg in res.get("messages", []):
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

        tk.Frame(self.container, bg=THEME["bg"]).pack(fill="both", expand=True)

        if res.get("chapter_completed") and res.get("next_chapter"):
            next_ch = res["next_chapter"]
            RoundedButton(
                self.container,
                f"Yolda İlerle → (Bölüm {next_ch} Kapısı 🏆)",
                command=(lambda: self.show_cross_chapter(tid, ch, transition=(slot, PUZZLES_PER_CHAPTER))),
                primary=True,
                height=54,
                font_size=13,
            ).pack(fill="x", pady=(0, 8))
            RoundedButton(
                self.container,
                f"Bölüm {next_ch} Yoluna Geç →",
                command=(lambda: self.show_cross_chapter(tid, next_ch)),
                height=48,
                font_size=12,
            ).pack(fill="x", pady=(0, 8))
        elif slot < PUZZLES_PER_CHAPTER - 1:
            RoundedButton(
                self.container,
                f"Yolda İlerle → ({slot + 2}/10)",
                command=(lambda: self.show_cross_chapter(tid, ch, transition=(slot, slot + 1))),
                primary=True,
                height=54,
                font_size=14,
            ).pack(fill="x", pady=(0, 8))
            RoundedButton(
                self.container,
                f"Hemen Oyna ({slot + 2}/10)",
                command=(lambda: self.play_crossword(tid, ch, slot + 1)),
                height=48,
                font_size=12,
            ).pack(fill="x", pady=(0, 8))
        else:
            RoundedButton(
                self.container,
                f"Bölüm {ch + 1} Yoluna Geç →",
                command=(lambda: self.show_cross_chapter(tid, ch + 1)),
                primary=True,
                height=54,
                font_size=14,
            ).pack(fill="x", pady=(0, 8))

        RoundedButton(
            self.container,
            f"Bölüm {ch} Yol Haritası",
            command=(lambda: self.show_cross_chapter(tid, ch)),
            height=46,
        ).pack(fill="x")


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
