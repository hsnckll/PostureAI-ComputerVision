from veritabani.database import baglanti_ac


def oturum_baslat(kullanici_id, baseline_id):
    baglanti = baglanti_ac()

    try:
        imlec = baglanti.cursor()

        sql = """
              INSERT INTO dbo.Sessions (UserId, BaselineId, StartTime)
                  OUTPUT INSERTED.Id
              VALUES (?, ?, GETDATE()) \
              """

        imlec.execute(sql, (kullanici_id, baseline_id))

        oturum_id = imlec.fetchone()[0]

        baglanti.commit()

        return oturum_id

    except Exception:
        baglanti.rollback()
        raise

    finally:
        baglanti.close()

def oturumu_bitir(oturum_id):
    baglanti = baglanti_ac()

    try:
        imlec = baglanti.cursor()

        sql = """
        UPDATE dbo.Sessions
        SET EndTime = GETDATE(),
            DurationMinutes = DATEDIFF(SECOND, StartTime, GETDATE()) / 60.0
        WHERE Id = ? AND EndTime IS NULL
        """

        imlec.execute(sql, (oturum_id,))

        baglanti.commit()

    except Exception:
        baglanti.rollback()
        raise

    finally:
        baglanti.close()