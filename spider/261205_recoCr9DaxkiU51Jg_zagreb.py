from util import Spider, ParticipantItem, ResultItem, ResultRankItem
import scrapy


class CompetitionSpider(Spider):
    name = __name__

    def requestHelper(self, raceId, page=1):
        return scrapy.http.JsonRequest(
            method="POST",
            url="https://tracey-prod-6b98eac1c8fad5e7fa6493b8d82e4fc3.traceysport.com/api/public/competitors/find",
            data={
                "pages": {"pageSize": 51, "page": page},
                "filter": {"eventId": 3157, "raceId": raceId},
            },
            cb_kwargs={"raceId": raceId, "page": page},
            callback=self.parse_starters,
        )

    def start_requests(self):
        for raceId in [8975, 8976]:
            yield self.requestHelper(raceId)

            yield scrapy.FormRequest(
                method="GET",
                url="https://tracey-prod-6b98eac1c8fad5e7fa6493b8d82e4fc3.traceysport.com/api/public/live/results/all",
                formdata={"raceId": str(raceId)},
            )

    def parse_starters(self, response, raceId, page):
        records = response.json()["result"]

        if not records:
            return

        for record in records:
            yield ParticipantItem(
                competition_id=self.competition_id,
                names=[record["fullName"].strip()],
            )
        yield self.requestHelper(raceId, page + 1)

    def parse(self, response):
        for record in response.json()["result"]:
            if record["status"] != "FIN":
                continue

            # fullName drops diacritics ("Zan Turnsek"), first/last keep them
            name = " ".join(
                (record["firstName"] + " " + record["lastName"]).split()
            )
            # "00:04:29.707" -> "00:04:29.7"
            duration = record["competitorResultsDetail"]["tl_tm_pen"][:10]

            yield ResultItem(
                date=self.race_date,
                competition_id=self.competition_id,
                type="MPA",
                category={1: "M", 2: "W"}[record["sex"]],
                duration=duration,
                names=[name],
                bib=record["startNumber"].strip(),
                age_group=record["categoryLabel"].replace("Ž", "W"),
                rank=ResultRankItem(
                    total=record["absoluteRank"],
                    category=record["sexRank"],
                    age_group=record["categoryRank"],
                ),
            )
