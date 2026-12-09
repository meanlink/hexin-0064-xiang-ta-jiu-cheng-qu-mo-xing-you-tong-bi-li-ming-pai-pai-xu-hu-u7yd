def seed(conn):
    conn.execute(
        "INSERT INTO scale_postboxes(code,street,period_year,mount_mm,round_base) "
        "VALUES ('BOX-F8','老河埠邮路模型',1930,65,true) ON CONFLICT DO NOTHING"
    )
    for code,title,year,width,round_pins,local in (
        ("PLATE-A","旧城北路",1932,58,True,True),("PLATE-B","河港货站",1975,62,True,False),
        ("PLATE-C","小石渡口",1930,68,True,True),("PLATE-D","陶版小巷",1929,58,False,True),
    ):
        conn.execute(
            "INSERT INTO scale_plates(code,inscription,reference_year,width_mm,round_pins,is_local,archive_notch) "
            "VALUES (%s,%s,%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING",
            (code,title,year,width,round_pins,local,"NOTCH-"+code[-1]),
        )
    for i in range(36):
        year=(i%12)/2
        width=(i%5)/4
        pins=(i//4)%2
        local=i%2
        accept=2.1*pins+1.1*local-0.63*year-0.17*width > 0
        conn.execute(
            "INSERT INTO plate_comparisons(code,year_gap,width_gap,pins_match,local_match,accepted) "
            "VALUES (%s,%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING",
            (f"GUIDE-{i:02}",year,width,pins,local,accept),
        )
