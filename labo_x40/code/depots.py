from combo import *
if __name__ == "__main__":
    ps = [tortue_path(t, CONF["Tortue 3 cryptos, risque 10 %, empilement x3"]) * path_cb(t, 5) for t in starts]
    for dep in (200, 300, 500):
        fins = []
        for p in ps:
            eq = 100 * p[-1]
            for k in range(30, 182, 30):
                if p[k - 1] > 0: eq += dep * p[-1] / p[k - 1]
            fins.append(eq)
        fins = np.array(fins); mis = 100 + dep * 6
        print(dep, "mis", mis, "4000+ %.0f%%" % (100 * (fins >= 4000).mean()), "med %.0f" % np.median(fins), "p10 %.0f" % np.percentile(fins, 10), "perte %.0f%%" % (100 * (fins < mis).mean()))
