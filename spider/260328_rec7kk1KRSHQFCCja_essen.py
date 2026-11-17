from util import Spider, ResultItem, ResultRankItem
import scrapy


class CompetitionSpider(Spider):
    name = __name__
    race_id = "384802"
    race_key = "4c8710aba07e4e416a6f0a1659639721"

    def start_requests(self):
        yield scrapy.FormRequest(
            method="GET",
            url="https://my.raceresult.com/%s/results/list" % self.race_id,
            formdata={
                "key": self.race_key,
                "listname": "Ergebnislisten|EG TN keine Staffel RANG",
                "contest": "3",
            },
        )

    def parse(self, response):
        for [
            bib,
            _id1,
            rank_total,
            name,
            _team,
            rank_category,
            category,
            _rank_age_group,
            raw_duration,
        ] in response.json()["data"]:

            yield ResultItem(
                date=self.race_date,
                competition_id=self.competition_id,
                type="OPA",
                duration=self.fixDuration(raw_duration),
                names=[name],
                category=category,
                rank=ResultRankItem(total=int(rank_total), category=int(rank_category)),
                bib=bib,
            )
