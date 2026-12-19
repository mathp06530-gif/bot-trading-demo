import datetime as d
S="BTC ETH SOL XRP DOGE BNB ADA AVAX LINK LTC SUI 1000PEPE TRX DOT BCH".split()
for s in S:
    p=s+"USDT"
    for y in range(2021,2027):
        for m in range(1,13):
            if (y,m)<(2021,12) or (y,m)>(2026,11): continue
            print(f"futures/um/monthly/klines/{p}/5m/{p}-5m-{y}-{m:02d}.zip")
            print(f"futures/um/monthly/fundingRate/{p}/{p}-fundingRate-{y}-{m:02d}.zip")
    t=d.date(2021,12,1)
    while t<=d.date(2026,12,18):
        print(f"futures/um/daily/metrics/{p}/{p}-metrics-{t}.zip"); t+=d.timedelta(1)
