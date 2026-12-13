import sys,re,urllib.request,time
def lsall(prefix):
    out=[];marker=""
    while True:
        u=f"https://s3-ap-northeast-1.amazonaws.com/data.binance.vision?prefix={prefix}&marker={marker}"
        for i in range(8):
            try: t=urllib.request.urlopen(u,timeout=60).read().decode();break
            except Exception as e: time.sleep(2+3*i)
        ks=re.findall(r"<Key>([^<]+)</Key>",t); out+=ks
        if "<IsTruncated>true" in t and ks: marker=ks[-1]
        else: break
    return [k for k in out if k.endswith(".zip")]
if __name__=="__main__":
    for k in lsall(sys.argv[1]): print(k)
