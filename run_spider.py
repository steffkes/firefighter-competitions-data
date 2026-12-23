"""
Runs a single spider like `scrapy runspider`, but exits with status 1 when the
run had problems. Scrapy itself exits with 0 even if every request failed.
"""

import sys
from importlib import import_module
from pathlib import Path

from scrapy.crawler import CrawlerProcess
from scrapy.utils.spider import iter_spider_classes


def run(path):
    path = Path(path).resolve()
    sys.path.insert(0, str(path.parent))
    spider_class = list(iter_spider_classes(import_module(path.stem))).pop()

    process = CrawlerProcess()
    crawler = process.create_crawler(spider_class)
    process.crawl(crawler)
    process.start()

    if process.bootstrap_failed:
        return ["spider could not be started"]

    from util import KeepLastGoodPipeline

    problems = KeepLastGoodPipeline.failures(crawler.spider)
    if not problems and crawler.stats.get_value("data/warnings"):
        problems = ["incomplete data, see the warnings above"]
    return problems


if __name__ == "__main__":
    problems = run(sys.argv[1])
    if problems:
        print(
            "::error title=%s::%s" % (Path(sys.argv[1]).stem, "; ".join(problems)),
            flush=True,
        )
        sys.exit(1)
