from util import Spider, ParticipantItem, ResultItem, ResultRankItem
import scrapy


class CompetitionSpider(Spider):
    name = __name__

    race_id = "386070"
    race_key = "57b676840dcaaa17ade096effc44a0ef"

    categories = {"Frauen": "W", "Männer": "M", "Mixed": "X"}

    def start_requests(self):
        yield scrapy.FormRequest(
            method="GET",
            url="https://my.raceresult.com/%s/RRPublish/data/list" % self.race_id,
            formdata={
                "key": self.race_key,
                "listname": "02_Teilnehmerlisten|Teilnehmer_Schanzenlauf",
                "contest": "1",
            },
            callback=self.parse_starters,
        )

        yield scrapy.FormRequest(
            method="GET",
            url="https://my.raceresult.com/%s/results/list" % self.race_id,
            formdata={
                "key": self.race_key,
                "listname": "01_Ergebnisse|MW_Liste",
                "contest": "1",
            },
        )

    def parse_starters(self, response):
        # double nested structure.
        for [[_id1, _id2, name1, name2]] in (response.json()["data"] or {}).values():
            yield ParticipantItem(
                competition_id=self.competition_id, names=sorted([name1, name2])
            )

    def parse(self, response):
        # {"#1_Mit PA": {"#1_Frauen": [...], "#2_Männer": [...], "#3_Mixed": [...]}}
        results = []
        for groups in response.json()["data"].values():
            for group, items in groups.items():
                category = self.categories[group.split("_", 1)[1]]
                for [bib, _id, rank, _club, names, raw_duration] in items:
                    results.append(
                        ResultItem(
                            date=self.race_date,
                            competition_id=self.competition_id,
                            type="MPA",
                            duration=self.fixDuration(raw_duration),
                            names=sorted(names.split(" - ")),
                            category=category,
                            bib=bib,
                            rank=ResultRankItem(category=int(rank)),
                        )
                    )

        for total, result in enumerate(
            sorted(results, key=lambda result: result["duration"]), start=1
        ):
            result["rank"]["total"] = total
            yield result
