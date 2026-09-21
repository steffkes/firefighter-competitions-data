from util import Spider, ParticipantItem, ResultItem, ResultRankItem
import scrapy


class CompetitionSpider(Spider):
    name = __name__

    def start_requests(self):
        yield scrapy.Request("data:,", dont_filter=True, callback=self.parse_starters)
        yield scrapy.Request("data:,", dont_filter=True)

    def parse_starters(self, response):
        for name in [
            "Stefan Matheis",
            "Tobias Diedrigkeit",
            "Karsten Neupert",
            "Florian Wedel",
            "Max Zschach",
            "Erik Langenhahn",
            "Lucas Kröning",
            "Colin Zeißner",
            "Jasmin Bohun",
        ]:
            yield ParticipantItem(competition_id=self.competition_id, names=[name])

    def parse(self, response):
        rank_category = {"M": 1, "W": 1}
        for rank_total, (raw_duration, category, name) in enumerate(
            [
                ("00:15:54.80", "M", "Stefan Matheis"),
                ("00:15:55.80", "M", "Tobias Diedrigkeit"),
                ("00:19:00.10", "M", "Karsten Neupert"),
                ("00:19:18.90", "M", "Florian Wedel"),
                ("00:20:18.40", "M", "Max Zschach"),
                ("00:23:07.40", "W", "Jasmin Bohun"),
                ("00:23:07.90", "M", "Erik Langenhahn"),
                ("00:25:13.70", "M", "Lucas Kröning"),
                ("00:25:16.40", "M", "Colin Zeißner"),
            ]
        ):
            yield ResultItem(
                date=self.race_date,
                competition_id=self.competition_id,
                type="MPA",
                duration=self.fixDuration(raw_duration),
                names=[name],
                category=category,
                rank=ResultRankItem(
                    total=rank_total + 1, category=rank_category[category]
                ),
            )
            rank_category[category] += 1
