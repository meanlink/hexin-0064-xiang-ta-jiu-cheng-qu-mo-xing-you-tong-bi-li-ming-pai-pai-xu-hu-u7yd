def seed(conn):
    # 联展两柜之一（主柜，README 演示主角）：老河埠邮路模型。
    conn.execute(
        "INSERT INTO scale_postboxes(code,street,period_year,mount_mm,round_base) "
        "VALUES ('BOX-F8','老河埠邮路模型',1930,65,true) ON CONFLICT DO NOTHING"
    )
    # 联展两柜之二（副柜）：西栅联展邮亭，底座跨度 62 mm、圆孔形。
    conn.execute(
        "INSERT INTO scale_postboxes(code,street,period_year,mount_mm,round_base) "
        "VALUES ('BOX-F9','西栅联展邮亭',1930,62,true) ON CONFLICT DO NOTHING"
    )
    # 最初四块铭牌：PLATE-A 是两柜共同的首选，PLATE-B 是副柜的次选。
    for code,title,year,width,round_pins,local in (
        ("PLATE-A","旧城北路",1932,58,True,True),("PLATE-B","河港货站",1975,62,True,False),
        ("PLATE-C","小石渡口",1930,68,True,True),("PLATE-D","陶版小巷",1929,58,False,True),
    ):
        conn.execute(
            "INSERT INTO scale_plates(code,inscription,reference_year,width_mm,round_pins,is_local,archive_notch) "
            "VALUES (%s,%s,%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING",
            (code,title,year,width,round_pins,local,"NOTCH-"+code[-1]),
        )
    # 架上其余 36 块牌，合计 40 块。这些补架牌按确定性序列铺开年代与肩宽：
    # 对主/副两柜（圆孔、底座 65/62 mm、年代约 1930）而言，它们要么孔形
    # 不合、要么肩宽超出底座，属于硬约束淘汰项；于是联展冲突的排序故事保持
    # 为：两柜首选同为 PLATE-A，副柜改取次选 PLATE-B 且掉分显著。
    suffixes = [chr(ord("E") + i) for i in range(22)] + [
        "AA", "AB", "AC", "AD", "AE", "AF", "AG", "AH",
        "AI", "AJ", "AK", "AL", "AM", "AN",
    ]
    for i, suffix in enumerate(suffixes):
        code = f"PLATE-{suffix}"
        title = f"联展旧签 {suffix}"
        year = 1880 + (i * 7) % 130
        if i % 2 == 0:
            # 孔形不同（非圆孔）：两柜均为圆孔底座，硬约束淘汰。
            width = 30 + (i * 11) % 120
            round_pins = False
        else:
            # 圆孔但肩宽普遍超过 65 mm：对 65/62 mm 底座硬约束淘汰。
            width = 70 + (i * 13) % 105
            round_pins = True
        local = (i % 4) == 0
        conn.execute(
            "INSERT INTO scale_plates(code,inscription,reference_year,width_mm,round_pins,is_local,archive_notch) "
            "VALUES (%s,%s,%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING",
            (code,title,year,width,round_pins,local,f"NOTCH-{suffix}"),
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
