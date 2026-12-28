-- 04_fonksiyonlar.sql
-- Hesaplama fonksiyonlari. 01 -> 02 -> 03 sonrasinda calistirilir.

USE tamir_dukkani;
GO

-- Urunun guncel stogu
CREATE OR ALTER FUNCTION dbo.fn_stok (@urun_id INT)
RETURNS INT
AS
BEGIN
    DECLARE @sonuc INT;

    SELECT @sonuc = SUM(h.miktar * t.yon)
    FROM stok_hareketleri h
    JOIN hareket_turleri t ON t.hareket_tur_id = h.hareket_tur_id
    WHERE h.urun_id = @urun_id;

    RETURN ISNULL(@sonuc, 0);
END;
GO

-- En guncel satis fiyati
CREATE OR ALTER FUNCTION dbo.fn_satis_fiyati (@urun_id INT)
RETURNS DECIMAL(12,2)
AS
BEGIN
    DECLARE @sonuc DECIMAL(12,2);

    SELECT TOP 1 @sonuc = maliyet_fiyati * (1 + kar_yuzdesi / 100)
    FROM urun_fiyatlari
    WHERE urun_id = @urun_id
    ORDER BY gecerlilik_baslangic DESC, fiyat_id DESC;

    RETURN ISNULL(@sonuc, 0);
END;
GO

-- Fatura satirlarinin toplami
CREATE OR ALTER FUNCTION dbo.fn_fatura_toplam (@fatura_id INT)
RETURNS DECIMAL(12,2)
AS
BEGIN
    DECLARE @sonuc DECIMAL(12,2);

    SELECT @sonuc = SUM(miktar * birim_fiyat)
    FROM fatura_satirlari
    WHERE fatura_id = @fatura_id;

    RETURN ISNULL(@sonuc, 0);
END;
GO

-- Faturanin odenmemis kismi
CREATE OR ALTER FUNCTION dbo.fn_fatura_kalan (@fatura_id INT)
RETURNS DECIMAL(12,2)
AS
BEGIN
    DECLARE @sonuc DECIMAL(12,2);

    DECLARE @odenen DECIMAL(12,2);

    SELECT @odenen = SUM(tutar)
    FROM odemeler
    WHERE fatura_id = @fatura_id;

    SET @sonuc = dbo.fn_fatura_toplam(@fatura_id) - ISNULL(@odenen, 0);

    RETURN ISNULL(@sonuc, 0);
END;
GO

-- Musterinin toplam borcu
CREATE OR ALTER FUNCTION dbo.fn_musteri_borc (@musteri_id INT)
RETURNS DECIMAL(12,2)
AS
BEGIN
    DECLARE @sonuc DECIMAL(12,2);

    SELECT @sonuc = SUM(dbo.fn_fatura_kalan(fatura_id))
    FROM faturalar
    WHERE musteri_id = @musteri_id;

    RETURN ISNULL(@sonuc, 0);
END;
GO

