"""Downloads UPSC ESE Mechanical objective/prelims papers (2000-2026) into ESE_ME_Papers/<year>/.
Run: python download_ese_me.py   (Python 3.8+, no extra packages)"""
import os, time, urllib.request

# 2000-2016: year, Drive ID of Paper 1, Drive ID of Paper 2 (ebooksfree4u)
OLD = """
2000 1N_z8SGufWfEAYLAWtrmdaWucw6hq-Qud 1fHhHrLq_LSKwabiphBUVK36hF2xuMZIi
2001 1g4Gla20Joy4fYeslpxaNfL1Tjss1thx2 12dDJknOMqPJb5pFc3GqQs9C0uGqEkx0j
2002 1_WA4xQhKsRqjYtpCOqNSh0AqSmYSrwA- 1d2HJNSoZDWBdpx4cxWjEL2b4SKR4J-24
2003 1Qr6CB8PV6jTqZV2DIMMFhPPnXY25g3vI 1rk0c6_DTbrtVgsGSBQjNvrc-m5P7m0l5
2004 1aayf5Ew48807P3tqN-s5UlW8GKMvhyzW 1uDWwmfFwTeu4oUi8CN8jCQ7Ua_18jjJu
2005 1nNgYxKRtUxEwaFLpnPBs4BrYGKWApsUv 106rcqJznDN4X7S6xXJFJETKl7KDxzspU
2006 1B0kQEU7NALyDK_obxZjdivu3E5Cyukd9 1iIsgNIvzT6f2X2u5KVyZpf2J7o5YNtSy
2007 1_lLIqmjLHDwVofzGbZBN8UaWbVeiFpDq 1_1bPQ0gZuPag1i5RvLJ6dQmz5ytuzqGR
2008 1GZe18N70H1w58OYuY3sbe17g60QnMbs2 1s-aXmEGoy-AUWtHy9zoEge2oai9hZSPW
2009 1uCxmDC2RXV2n80J6Y2rhN3qrXCzLClFe 1ZHNsh7uSVTeNqKyNfIqxz9LNjSqiaMAk
2010 1GKweyM4PeDM3gjfQnSa7YwTnyZXFYr5V 1HS7cJyhWhvL-MOTo0XmKp89ZPLy-c6l6
2011 1vaIIx27ZP8dL8S9VAd-lznNLuL9eYPgM 1L4seNrqG0YjwKnGQuRGgKqFfzQE7N08R
2012 1cUVWRiHQO6UYyl3UXB0sGusrrmHiO7HY 18cWTBasmNjW9ftoYsNnr6_6nylP5NubK
2013 13SysP61C7ZuZ1O34yd7FBWZnMQhL82Od 1vsuPoCrsvByf6Ll3laV1RHdlNOmiuuVK
2014 1iVn-Qfeao85-_RrxSZdDXaufsGhQez0N 1QhizxpT-VJ3sfwnTCbL7Wkct7CN-JmHg
2015 16D0oR7lVYvVahNXYRtQtnFF0FPnkIcZX 12bTQJW9XlXY7vLZu8N5wgzHBfUS9FZ5v
2016 1yW0Jsqt0dK_6Asiwc34fgHrZRKLgUK8w 1KzOCYuoW_SSNvyzPYDyB-tjttJxHOotD
"""
CI = "https://www.careerindia.com/upsc/"
S = "engineering-services-ies-preliminary-mechanical-engineering-question-paper-"
T = "engineering-service-ies-preliminary-mechanical-engineering-paper-ii-question-paper-"
# 2017-2026: Prelims Mechanical paper (CareerIndia)
NEW = {2017: S+"2017-1070", 2018: S+"2018-1084", 2019: S+"2019-1339",
       2020: "engineering-service-ies-preliminary-mechanical-engineering-question-paper-2020-1524",
       2021: S+"2021-1721", 2022: S+"2022-1855", 2023: S+"2023-2170",
       2024: T+"2024-2386", 2025: T+"2025-2621",
       2026: "engineering-service-ies-preliminary-mechanical-engineering-paper-ii-question-paper-2026-2866"}

def papers():
    for line in OLD.split("\n"):
        if line:
            year, p1, p2 = line.split()
            for n, i in ((1, p1), (2, p2)):
                yield int(year), f"ESE_{year}_ME_Objective_Paper{n}.pdf", f"https://drive.google.com/uc?export=download&id={i}"
    for year, slug in NEW.items():
        yield year, f"ESE_{year}_ME_Prelims.pdf", CI + slug + ".pdf"

def main():
    failed = []
    for year, name, url in papers():
        folder = os.path.join("ESE_ME_Papers", str(year))
        os.makedirs(folder, exist_ok=True)
        path = os.path.join(folder, name)
        if os.path.exists(path):
            continue
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            data = urllib.request.urlopen(req, timeout=120).read()
            if not data.startswith(b"%PDF"):
                raise ValueError("server did not return a PDF")
            with open(path, "wb") as f:
                f.write(data)
            print("saved ", name)
        except Exception as e:
            failed.append((name, url))
            print("FAILED", name, e)
        time.sleep(1)
    print(f"\n{len(failed)} failed. Open these in a browser:")
    for name, url in failed:
        print(name, url)

if __name__ == "__main__":
    main()
