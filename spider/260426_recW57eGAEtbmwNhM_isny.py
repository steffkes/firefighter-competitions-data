from util import Spider, ParticipantItem, ResultItem, ResultRankItem
import scrapy


class CompetitionSpider(Spider):
    name = __name__

    def start_requests(self):
        yield scrapy.Request("data:,", dont_filter=True)

    def parse(self, response):

        rank_category = {"M": 1, "W": 1}
        for rank_total, (raw_duration, category, name) in enumerate(
            [
                ("1:43.1", "M", "Stefan Hildebrand"),
                ("1:58.5", "M", "Fabian Hildebrand"),
                ("2:00.9", "M", "Stefan Matheis"),
                ("2:17.3", "M", "Mathias Nägele"),
                ("2:24.2", "M", "Manuel Lerner"),
                ("2:27.2", "M", "Andreas Nägele"),
                ("2:27.4", "M", "Korbinian Gast"),
                ("2:35.4", "M", "Achim Keller"),
                ("2:40.9", "M", "Raphael Bernhard"),
                ("2:43.6", "M", "Steve Roidl"),
                ("2:48.5", "M", "Claudio Polzin"),
                ("3:02.4", "M", "Christian Kreit"),
                ("3:02.9", "M", "Holger Keller"),
                ("3:03.9", "M", "Robert Schmid"),
                ("3:04.0", "M", "Andreas Bentele"),
                ("3:04.5", "M", "Kai Krawczyk"),
                ("3:10.6", "M", "Peter Jakob"),
                ("3:17.1", "M", "Thomas Terstegge"),
                ("3:23.8", "M", "Nicolas Faure"),
                ("3:25.4", "M", "Raphael Fasser"),
                ("3:40.8", "M", "Manuel Leonhardt"),
                ("3:42.9", "M", "Thomas Schenk"),
                ("3:49.5", "M", "Marco Mösle"),
                ("4:06.7", "M", "Timo Püschner"),
                ("4:10.0", "W", "Jasmin Bohun"),
                ("4:13.5", "M", "Luca Herbst"),
                ("4:50.6", "M", "Christian Fleschhut"),
                ("4:54.7", "M", "Mario Boser"),
                ("5:50.2", "W", "Hannah Liebmann"),
                ("6:10.4", "M", "Ulrich Bodenmüller"),
                ("6:28.3", "M", "Berthold Graf"),
            ]
        ):
            yield ResultItem(
                date=self.race_date,
                competition_id=self.competition_id,
                type="OPA",
                duration=self.fixDuration(raw_duration),
                names=[name],
                category=category,
                rank=ResultRankItem(
                    total=rank_total + 1, category=rank_category[category]
                ),
            )
            rank_category[category] += 1
