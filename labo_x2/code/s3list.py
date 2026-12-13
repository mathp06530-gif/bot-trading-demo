import sys,re,urllib.request
def ls(prefix):
    out=[];marker=""
    while True:
        u=f"https://s3-ap-northeast-1.amazonaws.com/data.binance.vision?delimiter=/&prefix={prefix}&marker={marker}"
        import time
        for i in range(6):
            try:
                t=urllib.request.urlopen(u,timeout=60).read().decode();break
            except Exception: time.sleep(1+2*i)
        p=re.findall(r"<Prefix>([^<]+)</Prefix></CommonPrefixes>",t)+re.findall(r"<Key>([^<]+)</Key>",t)
        out+=p
        m=re.search(r"<NextMarker>([^<]+)</NextMarker>",t)
        if "<IsTruncated>true" in t and m: marker=m.group(1)
        else: break
    return out
if __name__=="__main__":
    for x in ls(sys.argv[1]): print(x)
